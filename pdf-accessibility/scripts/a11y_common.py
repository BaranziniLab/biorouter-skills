#!/usr/bin/env python3
"""Shared code of the pdf-accessibility scripts: limits, safe file opening,
and the accessibility analysis that the audit prints and the fix script
re-runs on its own output. Needs pypdf 7.2.0 or later; nothing else.

Every string read from a PDF is untrusted data. It is cleaned and capped here
before any script prints it, and nothing here follows a URI or runs anything.
"""

import os
import re
import signal
import stat
import sys
import unicodedata
import xml.etree.ElementTree as ET

try:
    import pypdf
    from pypdf import PdfReader
    from pypdf.generic import IndirectObject
except ImportError:  # pragma: no cover - reported as a refusal by the callers
    pypdf = None
    PdfReader = None
    IndirectObject = None

MIN_PYPDF = (7, 2, 0)
STRING_CAP = 200
LIST_CAP = 200
MAX_STRUCT_NODES = 200000
MAX_STRUCT_DEPTH = 60
MAX_XMP_BYTES = 1_000_000
DEFAULT_MAX_MB = 100
DEFAULT_MAX_PAGES = 300
DEFAULT_SECONDS = 120

HEADING_TAGS = {"H1": 1, "H2": 2, "H3": 3, "H4": 4, "H5": 5, "H6": 6}
VAGUE_LINK_TEXT = re.compile(
    r"^\W*(click here|here|link|this link|read more|more|learn more|see more|website|url)\W*$",
    re.IGNORECASE,
)
RAW_URL = re.compile(r"^\s*(https?://|www\.)\S+\s*$", re.IGNORECASE)
LANG_TAG = re.compile(r"^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8}){0,4}$")
FILENAME_TITLE = re.compile(r"(\.(pdf|docx?|pptx?|tex|indd)\s*$)|(^[\w\- ]+_\d{2,}$)|(^untitled\b)|(^microsoft (word|powerpoint))", re.IGNORECASE)
NS = {
    "dc": "http://purl.org/dc/elements/1.1/",
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "pdfuaid": "http://www.aiim.org/pdfua/ns/id/",
    "x": "adobe:ns:meta/",
}


class Refusal(Exception):
    """A stop: the message says why, `code` is the exit status."""

    def __init__(self, message, code=3):
        super().__init__(message)
        self.code = code


def require_pypdf():
    if pypdf is None:
        raise Refusal(
            "pypdf is not available in this Python. Set up the skill's own runtime first "
            "(see references/runtime.md); never install it into the system Python.",
            2,
        )
    parts = tuple(int(p) for p in re.findall(r"\d+", pypdf.__version__)[:3])
    if parts < MIN_PYPDF:
        raise Refusal(f"pypdf {pypdf.__version__} is older than 7.2.0, which fixes two published advisories; use the skill's pinned runtime.", 2)


def clean(value, cap=STRING_CAP):
    """A printable, single-line, length-capped copy of untrusted text."""
    if value is None:
        return None
    text = str(value)
    out = []
    for ch in text:
        cat = unicodedata.category(ch)
        if ch in "\n\r\t" or cat.startswith("Z"):
            out.append(" ")
        elif cat in ("Cc", "Cf", "Cs", "Co", "Cn"):
            continue  # control, format (bidi, zero width), surrogate, private, unassigned
        else:
            out.append(ch)
    text = re.sub(r" {2,}", " ", "".join(out)).strip()
    if len(text) > cap:
        text = text[: cap - 3] + "..."
    return text


def apply_limits(seconds=DEFAULT_SECONDS, memory_mb=2048):
    """A wall clock limit (SIGALRM) and, where the system honours it, a memory limit."""
    def on_alarm(signum, frame):
        raise Refusal(f"stopped after {seconds} seconds; the file is too slow to read safely", 3)

    if hasattr(signal, "SIGALRM"):
        signal.signal(signal.SIGALRM, on_alarm)
        signal.alarm(seconds)
    try:
        import resource

        limit = memory_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
    except (ImportError, ValueError, OSError):
        pass  # macOS does not enforce RLIMIT_AS; the time and size limits still hold


def check_input_file(path, max_mb=DEFAULT_MAX_MB):
    """Refuse anything but a plain, reasonably sized file; return its size."""
    if any(ord(c) < 32 for c in path):
        raise Refusal("the file name holds a control character; rename the file and try again", 3)
    try:
        st = os.lstat(path)
    except OSError as e:
        raise Refusal(f"cannot read the file: {e.strerror}", 2)
    if stat.S_ISLNK(st.st_mode):
        raise Refusal("the path is a symbolic link; give the real file", 3)
    if not stat.S_ISREG(st.st_mode):
        raise Refusal("the path is not a regular file", 3)
    if st.st_size > max_mb * 1024 * 1024:
        raise Refusal(f"the file is {st.st_size // (1024 * 1024)} MB, over the {max_mb} MB limit; raise --max-mb only if the person agrees", 3)
    return st.st_size


def open_reader(path, max_mb=DEFAULT_MAX_MB, max_pages=DEFAULT_MAX_PAGES):
    """Open a PDF read-only. Encrypted files are opened only when they need no
    password; a file that asks for one is refused."""
    require_pypdf()
    size = check_input_file(path, max_mb)
    try:
        reader = PdfReader(path, strict=False)
    except Exception as e:  # noqa: BLE001 - any parser failure is a refusal
        raise Refusal(f"the file could not be parsed as a PDF ({type(e).__name__})", 3)
    encryption = {"encrypted": False}
    if reader.is_encrypted:
        try:
            result = reader.decrypt("")
        except Exception as e:  # noqa: BLE001 - e.g. missing crypto provider
            raise Refusal(f"the file is encrypted and cannot be opened here ({type(e).__name__})", 3)
        if not result:
            raise Refusal("the file needs a password to open; remediation is refused", 3)
        try:
            perms = reader.user_access_permissions
            names = [f.name for f in type(perms) if f and (perms & f) == f] if perms is not None else []
        except Exception:  # noqa: BLE001
            names = []
        encryption = {"encrypted": True, "owner_restrictions_only": True, "permissions_granted": sorted(n for n in names if n)}
    try:
        page_count = len(reader.pages)
    except Exception as e:  # noqa: BLE001
        raise Refusal(f"the page tree could not be read ({type(e).__name__})", 3)
    if page_count > max_pages:
        raise Refusal(f"the file has {page_count} pages, over the {max_pages} page limit", 3)
    return reader, {"size_bytes": size, "pages": page_count, **encryption}


def deref(obj):
    return obj.get_object() if hasattr(obj, "get_object") else obj


def name(value):
    return str(value).lstrip("/") if value is not None else ""


def page_index_map(pages):
    """Object number of each page -> its page number (1-based)."""
    out = {}
    for i, page in enumerate(pages, start=1):
        ref = getattr(page, "indirect_reference", None)
        if ref is not None:
            out[ref.idnum] = i
    return out


def valid_language(tag):
    return isinstance(tag, str) and bool(LANG_TAG.match(tag))


def looks_like_filename(title):
    return bool(FILENAME_TITLE.search(title.strip()))


def read_xmp(root):
    """Return (parsed Element or None, problem or None). Refuses DTDs and
    entity declarations and caps the size, so a hostile packet cannot expand."""
    meta = root.get("/Metadata")
    if meta is None:
        return None, None
    try:
        data = deref(meta).get_data()
    except Exception as e:  # noqa: BLE001
        return None, f"the XMP stream could not be read ({type(e).__name__})"
    if len(data) > MAX_XMP_BYTES:
        return None, "the XMP stream is over 1 MB and was not parsed"
    low = data.lower()
    if b"<!doctype" in low or b"<!entity" in low:
        return None, "the XMP stream declares a DTD or entity and was not parsed"
    try:
        text = data.decode("utf-8")
        text = re.sub(r"<\?xpacket[^>]*\?>", "", text)
        return ET.fromstring(text), None
    except Exception as e:  # noqa: BLE001
        return None, f"the XMP stream is not well-formed ({type(e).__name__})"


def xmp_summary(root):
    element, problem = read_xmp(root)
    out = {"present": root.get("/Metadata") is not None, "problem": problem, "dc_title": None, "pdfua_part": None}
    if element is None:
        return out
    for t in element.iter("{%s}title" % NS["dc"]):
        li = t.find(".//{http://www.w3.org/1999/02/22-rdf-syntax-ns#}li")
        out["dc_title"] = clean(li.text if li is not None else "".join(t.itertext()))
        break
    for p in element.iter("{%s}part" % NS["pdfuaid"]):
        out["pdfua_part"] = clean(p.text, 8)
    for el in element.iter():
        if el.get("{%s}part" % NS["pdfuaid"]):
            out["pdfua_part"] = clean(el.get("{%s}part" % NS["pdfuaid"]), 8)
    return out


def role_map(struct_root):
    rm = struct_root.get("/RoleMap")
    out = {}
    if rm is not None:
        rm = deref(rm)
        if hasattr(rm, "items"):
            for k, v in list(rm.items())[:500]:
                out[name(k)] = name(v)
    return out


def walk_structure(root, pages):
    """Walk the structure tree once. Returns a dict with the elements the
    checks need. Figures get an id of the form p<page>-f<n>: the page the
    element sits on and its order among figures there, which a person can find
    in a viewer. Cycles, depth and node count are bounded."""
    struct_root = root.get("/StructTreeRoot")
    result = {
        "has_tree": struct_root is not None,
        "tag_counts": {},
        "headings": [],
        "figures": [],
        "tables": [],
        "lists": [],
        "links_in_tree": 0,
        "order_by_page": {},
        "truncated": False,
        "role_mapped": 0,
    }
    if struct_root is None:
        return result
    struct_root = deref(struct_root)
    page_numbers = page_index_map(pages)
    roles = role_map(struct_root)
    seen = set()
    per_page_fig = {}
    nodes = 0

    def standard(tag):
        mapped = roles.get(tag)
        if mapped is not None and mapped != tag:
            result["role_mapped"] += 1
            return mapped
        return tag

    def children_of(kids):
        if kids is None:
            return []
        items = deref(kids)
        return items if isinstance(items, list) else [kids]

    # depth-first, in document order: children are pushed in reverse
    stack = [(c, 0, 0) for c in reversed(children_of(struct_root.get("/K")))]
    while stack:
        child, depth, page_hint = stack.pop()
        ref_id = (child.idnum, child.generation) if IndirectObject is not None and isinstance(child, IndirectObject) else None
        node = deref(child)
        if not hasattr(node, "get") or isinstance(node, (int, float, str, bytes)):
            continue
        if ref_id is not None:
            if ref_id in seen:
                continue
            seen.add(ref_id)
        nodes += 1
        if nodes > MAX_STRUCT_NODES or depth > MAX_STRUCT_DEPTH:
            result["truncated"] = True
            continue
        page = page_hint
        pg = node.raw_get("/Pg") if "/Pg" in node else None
        if isinstance(pg, IndirectObject):
            page = page_numbers.get(pg.idnum, page_hint)
        tag = node.get("/S")
        if tag is not None:
            raw = name(tag)
            std = standard(raw)
            result["tag_counts"][std] = result["tag_counts"].get(std, 0) + 1
            order = result["order_by_page"].setdefault(page or 0, [])
            if len(order) < 60:
                order.append(clean(std, 24))
            if std in HEADING_TAGS or std == "H":
                result["headings"].append({"tag": std, "level": HEADING_TAGS.get(std), "page": page or 0})
            elif std == "Figure":
                n = per_page_fig.get(page or 0, 0) + 1
                per_page_fig[page or 0] = n
                alt = node.get("/Alt")
                result["figures"].append(
                    {
                        "id": f"p{page or 0}-f{n}",
                        "page": page or 0,
                        "has_alt": bool(alt is not None and str(alt).strip()),
                        "alt_empty_marked": alt is not None and not str(alt).strip(),
                        "alt": clean(alt) if alt else None,
                    }
                )
            elif std == "Table":
                result["tables"].append({"page": page or 0, "has_th": _has_descendant(node, "TH", roles, pages)})
            elif std == "L":
                result["lists"].append({"page": page or 0, "ok": _list_ok(node, roles)})
            elif std == "Link":
                result["links_in_tree"] += 1
        for c in reversed(children_of(node.get("/K"))):
            stack.append((c, depth + 1, page))
    return result


def _children(node):
    k = node.get("/K")
    if k is None:
        return []
    k = deref(k)
    items = k if isinstance(k, list) else [k]
    out = []
    for c in items:
        c = deref(c)
        if hasattr(c, "get") and not isinstance(c, (int, float, str, bytes)):
            out.append(c)
    return out


def _tag_of(node, roles):
    tag = node.get("/S")
    if tag is None:
        return None
    raw = name(tag)
    return roles.get(raw, raw)


def _has_descendant(node, wanted, roles, pages, limit=5000):
    stack, count = [node], 0
    while stack and count < limit:
        n = stack.pop()
        count += 1
        for c in _children(n):
            if _tag_of(c, roles) == wanted:
                return True
            stack.append(c)
    return False


def _list_ok(node, roles):
    kids = [_tag_of(c, roles) for c in _children(node)]
    kids = [k for k in kids if k]
    return bool(kids) and all(k in ("LI", "Caption", "L") for k in kids)


def figures_by_id(figures):
    return {f["id"]: f for f in figures}


def heading_analysis(headings):
    issues = []
    levels = [h["level"] for h in headings if h["level"]]
    h1 = sum(1 for lv in levels if lv == 1)
    if headings and not levels:
        issues.append("only the generic H tag is used, so levels cannot be checked")
    if levels and levels[0] != 1:
        issues.append(f"the first heading is H{levels[0]}, not H1")
    prev = None
    for h in headings:
        lv = h["level"]
        if lv and prev and lv > prev + 1:
            issues.append(f"H{prev} is followed by H{lv} on page {h['page']} (a level is skipped)")
        if lv:
            prev = lv
    if h1 > 1:
        issues.append(f"{h1} H1 headings; a document normally has one")
    return {"count": len(headings), "h1_count": h1, "issues": issues[:20]}


def collect_fonts(pages, max_pages, limit=400):
    """Fonts used by page resources and nested form XObjects (bounded)."""
    seen, fonts, unembedded = set(), 0, []
    stack = []
    for page in list(pages)[:max_pages]:
        res = page.get("/Resources")
        if res is not None:
            stack.append((deref(res), 0))
    visited_forms = set()
    while stack and fonts < limit:
        res, depth = stack.pop()
        if not hasattr(res, "get"):
            continue
        fdict = res.get("/Font")
        if fdict is not None:
            fdict = deref(fdict)
            for key, ref in list(fdict.items())[:200]:
                rid = (ref.idnum, ref.generation) if isinstance(ref, IndirectObject) else ("direct", id(ref))
                if rid in seen:
                    continue
                seen.add(rid)
                fonts += 1
                f = deref(ref)
                if not hasattr(f, "get"):
                    continue
                if not _font_embedded(f):
                    unembedded.append(clean(name(f.get("/BaseFont", key)), 60))
        xo = res.get("/XObject")
        if xo is not None and depth < 3:
            xo = deref(xo)
            for ref in list(xo.values())[:200]:
                rid = (ref.idnum, ref.generation) if isinstance(ref, IndirectObject) else None
                if rid is not None:
                    if rid in visited_forms:
                        continue
                    visited_forms.add(rid)
                form = deref(ref)
                if hasattr(form, "get") and form.get("/Subtype") == "/Form" and form.get("/Resources") is not None:
                    stack.append((deref(form["/Resources"]), depth + 1))
    return {"checked": fonts, "unembedded": sorted(set(unembedded))[:50]}


def _font_embedded(f):
    sub = f.get("/Subtype")
    if sub == "/Type3":
        return True
    if sub == "/Type0":
        desc = f.get("/DescendantFonts")
        if desc is not None:
            d = deref(desc)
            d = deref(d[0]) if isinstance(d, list) and d else d
            if hasattr(d, "get"):
                f = d
    fd = f.get("/FontDescriptor")
    if fd is None:
        return False
    fd = deref(fd)
    return any(k in fd for k in ("/FontFile", "/FontFile2", "/FontFile3"))


def collect_pages(pages, max_pages):
    """Per page: link annotations, images and whether any text is extractable."""
    links, vague, untagged_links, image_only, total_images = [], [], 0, [], 0
    for number, page in enumerate(list(pages)[:max_pages], start=1):
        annots = page.get("/Annots")
        link_index = 0
        if annots is not None:
            for ref in list(deref(annots))[:2000]:
                a = deref(ref)
                if not hasattr(a, "get") or a.get("/Subtype") != "/Link":
                    continue
                link_index += 1
                contents = a.get("/Contents")
                text = clean(contents) if contents else None
                if "/StructParent" not in a:
                    untagged_links += 1
                entry = {"page": number, "index": link_index, "contents": text}
                if text is None or VAGUE_LINK_TEXT.match(text) or RAW_URL.match(text):
                    vague.append(entry)
                links.append(entry)
        images = 0
        res = page.get("/Resources")
        if res is not None:
            xo = deref(res).get("/XObject")
            if xo is not None:
                for ref in list(deref(xo).values())[:500]:
                    x = deref(ref)
                    if hasattr(x, "get") and x.get("/Subtype") == "/Image":
                        images += 1
        total_images += images
        try:
            text = page.extract_text() or ""
        except Exception:  # noqa: BLE001
            text = ""
        if images and not text.strip():
            image_only.append(number)
    return {
        "links": len(links),
        "non_descriptive_links": vague[:LIST_CAP],
        "untagged_links": untagged_links,
        "images": total_images,
        "image_only_pages": image_only[:LIST_CAP],
    }


def outline_present(root):
    out = root.get("/Outlines")
    if out is None:
        return False
    out = deref(out)
    return hasattr(out, "get") and out.get("/First") is not None


def analyze(reader, max_pages=DEFAULT_MAX_PAGES):
    root = deref(reader.trailer["/Root"])
    info = reader.metadata or {}
    pages = reader.pages
    page_count = len(pages)
    checks = {}

    def check(key, status, detail, **extra):
        checks[key] = {"status": status, "detail": detail, **extra}

    title = str(info.get("/Title") or "").strip()
    if not title:
        check("document_title", "fail", "no document title")
    elif looks_like_filename(title):
        check("document_title", "warn", "the title looks like a file name", value=clean(title))
    else:
        check("document_title", "pass", "a title is set", value=clean(title))
    xmp = xmp_summary(root)
    if xmp["problem"]:
        check("xmp_title", "warn", xmp["problem"])
    elif not xmp["present"]:
        check("xmp_title", "warn", "no XMP metadata, so no dc:title there")
    elif not xmp["dc_title"]:
        check("xmp_title", "warn", "the XMP metadata has no dc:title")
    else:
        check("xmp_title", "pass", "XMP dc:title is set", value=xmp["dc_title"])

    lang = root.get("/Lang")
    if not lang or not str(lang).strip():
        check("language", "fail", "no document language")
    elif not valid_language(str(lang).strip()):
        check("language", "warn", "the language value is not a language tag", value=clean(lang, 40))
    else:
        check("language", "pass", "a language is set", value=clean(lang, 40))

    vp = root.get("/ViewerPreferences")
    shown = bool(vp is not None and deref(vp).get("/DisplayDocTitle", False))
    check("display_doc_title", "pass" if shown else "fail", "the window shows the document title" if shown else "the window shows the file name, not the title")

    mark = root.get("/MarkInfo")
    marked = bool(mark is not None and deref(mark).get("/Marked", False))
    walked = walk_structure(root, pages)
    check("tagged_pdf", "pass" if marked else "fail", "marked as tagged" if marked else "not marked as tagged", marked=marked)
    if not walked["has_tree"]:
        check("structure_tree", "fail", "no structure tree: a screen reader gets untagged text")
    else:
        note = "structure tree present" + ("; the walk was cut at its size limit" if walked["truncated"] else "")
        check("structure_tree", "warn" if walked["truncated"] else "pass", note, tag_counts=dict(sorted(walked["tag_counts"].items())[:60]))
        if marked is False:
            checks["tagged_pdf"]["detail"] = "a structure tree exists but the file is not marked as tagged"

    ha = heading_analysis(walked["headings"])
    if not walked["has_tree"]:
        check("headings", "info", "not checked without a structure tree")
    elif ha["count"] == 0 and page_count > 2:
        check("headings", "warn", "no headings in the structure tree")
    else:
        check("headings", "warn" if ha["issues"] else "pass", "; ".join(ha["issues"]) or "heading levels are in order", count=ha["count"])

    figs = walked["figures"]
    missing = [f["id"] for f in figs if not f["has_alt"] and not f["alt_empty_marked"]]
    if not walked["has_tree"]:
        check("figure_alt_text", "info", "figures cannot be listed without a structure tree")
    elif not figs:
        check("figure_alt_text", "pass", "no Figure elements in the structure tree")
    else:
        check("figure_alt_text", "fail" if missing else "pass", f"{len(missing)} of {len(figs)} figures have no alt text", missing=missing[:LIST_CAP])

    tbl = walked["tables"]
    no_th = [t["page"] for t in tbl if not t["has_th"]]
    check("tables", "warn" if no_th else ("pass" if walked["has_tree"] else "info"), f"{len(no_th)} of {len(tbl)} tables have no header cells (TH)" if tbl else "no tables found", pages_without_headers=no_th[:LIST_CAP])
    bad_lists = [x["page"] for x in walked["lists"] if not x["ok"]]
    check("lists", "warn" if bad_lists else ("pass" if walked["has_tree"] else "info"), f"{len(bad_lists)} of {len(walked['lists'])} lists are not built from list items" if walked["lists"] else "no lists found", pages=bad_lists[:LIST_CAP])

    pg = collect_pages(pages, max_pages)
    vague = pg["non_descriptive_links"]
    check("links", "warn" if vague or pg["untagged_links"] else "pass", f"{len(vague)} links have no description or a vague one; {pg['untagged_links']} link annotations are not in the structure tree", total=pg["links"], flagged=vague[:50])
    check("scanned_pages", "fail" if pg["image_only_pages"] else "pass", f"{len(pg['image_only_pages'])} pages hold images but no text, so they need OCR before they can be tagged" if pg["image_only_pages"] else "every page with images also has text", pages=pg["image_only_pages"])

    fonts = collect_fonts(pages, max_pages)
    check("fonts_embedded", "warn" if fonts["unembedded"] else "pass", f"{len(fonts['unembedded'])} fonts are not embedded" if fonts["unembedded"] else "no unembedded fonts found", checked=fonts["checked"], unembedded=fonts["unembedded"])

    if page_count > 20:
        check("bookmarks", "pass" if outline_present(root) else "warn", "bookmarks present" if outline_present(root) else "over 20 pages and no bookmarks")
    else:
        check("bookmarks", "info", "bookmarks are expected over 20 pages")

    part = xmp["pdfua_part"]
    check("pdfua_claim", "info", f"the file claims PDF/UA-{part}; that claim is not validated here" if part else "the file makes no PDF/UA claim")

    for key in ("author", "subject"):
        v = str(info.get("/" + key.capitalize()) or "").strip()
        check(key, "pass" if v else "info", f"{key} is set" if v else f"no {key} (optional; a value is embedded in the file and shown in file properties)")
    return {
        "checks": checks,
        "figures": figs[:LIST_CAP],
        "figures_truncated": len(figs) > LIST_CAP,
        "tag_order_by_page": {str(k): v for k, v in sorted(walked["order_by_page"].items())[:50]},
        "role_mapped_elements": walked["role_mapped"],
        "document": {"pages": page_count},
        "xmp": xmp,
    }
