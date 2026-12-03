#!/usr/bin/env python3
"""Apply a small set of confirmed accessibility fixes to a COPY of one PDF.

    python3 -I apply_fixes.py [--max-mb N] [--max-pages N] [--seconds N] INPUT.pdf FIXES.json OUTPUT.pdf

FIXES.json keys (all optional, unknown keys are refused):
  title                  document title, also written to XMP dc:title
  language               a language tag such as en-US
  display_doc_title      true: the viewer shows the title, not the file name
  author, subject        only what the person gave; never inferred
  alt_texts              {"p3-f1": "description"}: figure ids from audit_pdf.py
  replace_existing_alt   true to overwrite alt text already present (default false)

What it will not do: write the PDF/UA identifier or the tagged flag, build or
change a structure tree, touch bookmarks or link text, open a file that needs a
password, or touch an encrypted file at all (a file with only owner
restrictions is refused too, so no restriction is silently dropped). It writes
a new file with exclusive create, never over an existing one or a symbolic link,
and then reads the output back: the report lists only what the read-back
confirmed. Exit 0 every step confirmed, 4 some step failed (output kept, see
the report), 3 refused (nothing written), 2 setup problem.
"""

import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a11y_common as c  # noqa: E402

ALLOWED = {"title", "language", "display_doc_title", "author", "subject", "alt_texts", "replace_existing_alt"}
MAX_FIXES_BYTES = 1_000_000
ALT_CAP = 500
FIELD_CAP = 300
# Text that looks like a personal identifier is refused in alt text and in
# metadata the model wrote: a description of a figure never needs one.
IDENTIFIER_SHAPES = [
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "a Social Security number shape"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "an email address"),
    (re.compile(r"\b(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b"), "a telephone number"),
    (re.compile(r"\b(mrn|medical record|record number|patient id|dob|date of birth|accession)\b\W{0,3}[:#]?\s*\w*\d", re.IGNORECASE), "a record number or birth date"),
    (re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b|\b\d{4}-\d{2}-\d{2}\b"), "a full date"),
    (re.compile(r"\b\d{9,}\b"), "a long number"),
]


def load_fixes(path):
    c.check_input_file(path, 1)
    with open(path, "rb") as fh:
        data = fh.read(MAX_FIXES_BYTES + 1)
    if len(data) > MAX_FIXES_BYTES:
        raise c.Refusal("the fixes file is over 1 MB", 3)
    try:
        fixes = json.loads(data.decode("utf-8"))
    except Exception:  # noqa: BLE001
        raise c.Refusal("the fixes file is not valid JSON", 3)
    if not isinstance(fixes, dict):
        raise c.Refusal("the fixes file must be a JSON object", 3)
    extra = sorted(set(fixes) - ALLOWED)
    if extra:
        raise c.Refusal(f"the fixes file has keys this script does not apply: {', '.join(c.clean(k, 40) for k in extra)}", 3)
    for key in ("title", "author", "subject"):
        if key in fixes and not (isinstance(fixes[key], str) and 0 < len(fixes[key]) <= FIELD_CAP):
            raise c.Refusal(f"{key} must be a non-empty string of at most {FIELD_CAP} characters", 3)
    if "language" in fixes and not c.valid_language(fixes["language"]):
        raise c.Refusal("language is not a language tag such as en-US", 3)
    for key in ("display_doc_title", "replace_existing_alt"):
        if key in fixes and not isinstance(fixes[key], bool):
            raise c.Refusal(f"{key} must be true or false", 3)
    alts = fixes.get("alt_texts", {})
    if not isinstance(alts, dict) or len(alts) > 500:
        raise c.Refusal("alt_texts must be an object of figure id to text, at most 500 entries", 3)
    for k, v in alts.items():
        if not re.fullmatch(r"p\d{1,5}-f\d{1,4}", str(k)):
            raise c.Refusal(f"{c.clean(k, 30)!r} is not a figure id such as p3-f1", 3)
        if not isinstance(v, str) or not v.strip() or len(v) > ALT_CAP:
            raise c.Refusal(f"alt text for {k} must be a non-empty string of at most {ALT_CAP} characters", 3)
    return fixes


def has_control(text):
    return c.clean(text, 10**6) != text


def identifier_problem(text):
    for rx, what in IDENTIFIER_SHAPES:
        if rx.search(text):
            return what
    return None


def open_output(path, input_path):
    if any(ord(ch) < 32 for ch in path):
        raise c.Refusal("the output name holds a control character", 3)
    parent = os.path.dirname(os.path.abspath(path)) or "."
    if not os.path.isdir(parent):
        raise c.Refusal("the output folder does not exist", 3)
    if os.path.lexists(path):
        raise c.Refusal("the output file already exists; this script never replaces a file, so give a new name", 3)
    if os.path.realpath(path) == os.path.realpath(input_path):
        raise c.Refusal("the output is the input file", 3)
    if not path.lower().endswith(".pdf"):
        raise c.Refusal("the output name must end in .pdf", 3)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags, 0o644)
    except OSError as e:
        raise c.Refusal(f"cannot create the output: {e.strerror}", 3)
    return os.fdopen(fd, "wb")


def set_xmp_title(writer, title):
    """Set dc:title in the XMP packet, creating a small packet if there is none.
    Returns a problem text, or None on success."""
    from pypdf.generic import DecodedStreamObject, NameObject

    root = writer._root_object
    ET.register_namespace("dc", c.NS["dc"])
    ET.register_namespace("rdf", c.NS["rdf"])
    ET.register_namespace("x", c.NS["x"])
    existing, problem = c.read_xmp(root)
    if problem:
        return problem + "; XMP dc:title was not changed"
    rdf = "{%s}" % c.NS["rdf"]
    if existing is None:
        existing = ET.Element("{%s}xmpmeta" % c.NS["x"])
        ET.SubElement(ET.SubElement(existing, rdf + "RDF"), rdf + "Description", {rdf + "about": ""})
    desc = next(existing.iter(rdf + "Description"), None)
    if desc is None:
        rdf_el = next(existing.iter(rdf + "RDF"), None)
        if rdf_el is None:
            return "the XMP has no rdf:RDF element; dc:title was not changed"
        desc = ET.SubElement(rdf_el, rdf + "Description", {rdf + "about": ""})
    for old in list(desc.findall("{%s}title" % c.NS["dc"])):
        desc.remove(old)
    t = ET.SubElement(desc, "{%s}title" % c.NS["dc"])
    li = ET.SubElement(ET.SubElement(t, rdf + "Alt"), rdf + "li", {"{http://www.w3.org/XML/1998/namespace}lang": "x-default"})
    li.text = title
    body = ET.tostring(existing, encoding="unicode")
    packet = '<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>' + body + '<?xpacket end="w"?>'
    stream = DecodedStreamObject()
    stream.set_data(packet.encode("utf-8"))
    stream.update({NameObject("/Type"): NameObject("/Metadata"), NameObject("/Subtype"): NameObject("/XML")})
    root[NameObject("/Metadata")] = writer._add_object(stream)
    return None


def find_figure_nodes(writer):
    """Figure id -> structure element in the writer, by the same walk the audit uses."""
    root = writer._root_object
    struct = root.get("/StructTreeRoot")
    if struct is None:
        return {}
    page_numbers = c.page_index_map(writer.pages)
    roles = c.role_map(c.deref(struct))
    out, per_page, seen, nodes = {}, {}, set(), 0

    def kids_of(n):
        k = n.get("/K")
        if k is None:
            return []
        k = c.deref(k)
        return k if isinstance(k, list) else [n.get("/K")]

    stack = [(ch, 0) for ch in reversed(kids_of(c.deref(struct)))]
    while stack:
        child, page_hint = stack.pop()
        rid = (child.idnum, child.generation) if isinstance(child, c.IndirectObject) else None
        node = c.deref(child)
        if not hasattr(node, "get") or isinstance(node, (int, float, str, bytes)):
            continue
        if rid is not None:
            if rid in seen:
                continue
            seen.add(rid)
        nodes += 1
        if nodes > c.MAX_STRUCT_NODES:
            break
        page = page_hint
        pg = node.raw_get("/Pg") if "/Pg" in node else None
        if isinstance(pg, c.IndirectObject):
            page = page_numbers.get(pg.idnum, page_hint)
        tag = node.get("/S")
        if tag is not None:
            raw = c.name(tag)
            if roles.get(raw, raw) == "Figure":
                n = per_page.get(page or 0, 0) + 1
                per_page[page or 0] = n
                out[f"p{page or 0}-f{n}"] = node
        for ch in reversed(kids_of(node)):
            stack.append((ch, page))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Apply confirmed accessibility fixes to a copy of a PDF")
    ap.add_argument("input")
    ap.add_argument("fixes")
    ap.add_argument("output")
    ap.add_argument("--max-mb", type=int, default=c.DEFAULT_MAX_MB)
    ap.add_argument("--max-pages", type=int, default=c.DEFAULT_MAX_PAGES)
    ap.add_argument("--seconds", type=int, default=c.DEFAULT_SECONDS)
    args = ap.parse_args(argv)
    steps = []

    def step(name, status, detail):
        steps.append({"step": name, "status": status, "detail": detail})

    out_file = None
    try:
        c.apply_limits(args.seconds)
        c.require_pypdf()
        fixes = load_fixes(args.fixes)
        reader, info = c.open_reader(args.input, args.max_mb, args.max_pages)
        if info["encrypted"]:
            raise c.Refusal(
                "the file is encrypted (owner restrictions only). Writing a copy could drop its restrictions, "
                "so this script refuses it. The person decides whether to remove the restrictions and supply an unrestricted file.", 3)
        from pypdf import PdfWriter
        from pypdf.generic import BooleanObject, DictionaryObject, NameObject, TextStringObject

        before = c.analyze(reader, args.max_pages)
        writer = PdfWriter(clone_from=reader)
        root = writer._root_object
        planned = {}

        meta = {}
        for key, field in (("title", "/Title"), ("author", "/Author"), ("subject", "/Subject")):
            if key in fixes:
                if has_control(fixes[key]):
                    step(key, "failed", "the text holds a control character or odd spacing")
                    continue
                bad = identifier_problem(fixes[key])
                if bad:
                    step(key, "failed", f"the text looks like it holds {bad}; not written")
                    continue
                meta[field] = fixes[key]
                planned[key] = fixes[key]
        if meta:
            writer.add_metadata(meta)
        if "title" in planned:
            problem = set_xmp_title(writer, planned["title"])
            if problem:
                step("xmp_title", "failed", problem)
            else:
                planned["xmp_title"] = planned["title"]
        if "language" in fixes:
            root[NameObject("/Lang")] = TextStringObject(fixes["language"])
            planned["language"] = fixes["language"]
        if fixes.get("display_doc_title"):
            vp = root.get("/ViewerPreferences")
            vp = c.deref(vp) if vp is not None else DictionaryObject()
            vp[NameObject("/DisplayDocTitle")] = BooleanObject(True)
            root[NameObject("/ViewerPreferences")] = vp
            planned["display_doc_title"] = True

        alts = fixes.get("alt_texts", {})
        figure_plan = {}
        if alts:
            nodes = find_figure_nodes(writer)
            known = {f["id"]: f for f in before["figures"]}
            if not nodes:
                for fid in alts:
                    step(f"alt:{fid}", "failed", "the file has no Figure elements in a structure tree; alt text is not added to an untagged file")
            else:
                for fid, text in alts.items():
                    if fid not in nodes:
                        step(f"alt:{fid}", "failed", "no figure with that id in the file; run the audit again")
                    elif has_control(text):
                        step(f"alt:{fid}", "failed", "the text holds a control character or odd spacing")
                    elif identifier_problem(text):
                        step(f"alt:{fid}", "failed", f"the text looks like it holds {identifier_problem(text)}; describe the figure without identifiers")
                    elif known.get(fid, {}).get("has_alt") and not fixes.get("replace_existing_alt"):
                        step(f"alt:{fid}", "skipped", "the figure already has alt text; set replace_existing_alt to overwrite")
                    else:
                        nodes[fid][NameObject("/Alt")] = TextStringObject(text.strip())
                        figure_plan[fid] = text.strip()
        planned["alt_texts"] = figure_plan

        applied_any = bool(meta) or "language" in planned or "display_doc_title" in planned or figure_plan or "xmp_title" in planned
        if not applied_any:
            raise c.Refusal("no fix could be applied, so no file was written; see the steps", 3)

        out_file = open_output(args.output, args.input)
        writer.write(out_file)
        out_file.close()
        out_file = None

        # Read the output back; only what it confirms is reported as applied.
        check_reader, _ = c.open_reader(args.output, args.max_mb * 2, args.max_pages)
        after = c.analyze(check_reader, args.max_pages)
        croot = c.deref(check_reader.trailer["/Root"])
        cinfo = check_reader.metadata or {}
        for key, field in (("title", "/Title"), ("author", "/Author"), ("subject", "/Subject")):
            if key in planned:
                ok = str(cinfo.get(field) or "") == planned[key]
                step(key, "confirmed" if ok else "failed", "read back from the output" if ok else "the output does not hold the value")
        if "xmp_title" in planned:
            ok = after["xmp"]["dc_title"] == c.clean(planned["title"])
            step("xmp_title", "confirmed" if ok else "failed", "XMP dc:title read back" if ok else "XMP dc:title not found in the output")
        if "language" in planned:
            ok = str(croot.get("/Lang") or "") == planned["language"]
            step("language", "confirmed" if ok else "failed", "read back from the output" if ok else "the output does not hold the value")
        if "display_doc_title" in planned:
            ok = after["checks"]["display_doc_title"]["status"] == "pass"
            step("display_doc_title", "confirmed" if ok else "failed", "read back from the output" if ok else "the output does not show it")
        out_figs = {f["id"]: f for f in after["figures"]}
        for fid, text in figure_plan.items():
            ok = fid in out_figs and out_figs[fid]["alt"] == c.clean(text)
            step(f"alt:{fid}", "confirmed" if ok else "failed", "alt text read back on the figure with that id" if ok else "the output's figure with that id does not hold the text")
        # Nothing else may have changed on the figures the person did not name.
        unchanged_ok = all(
            out_figs.get(f["id"], {}).get("alt") == f["alt"]
            for f in before["figures"]
            if f["id"] not in figure_plan
        ) and len(out_figs) == len(before["figures"])
        step("untouched_figures", "confirmed" if unchanged_ok else "failed", "figures not named kept their alt text and the figure count is the same" if unchanged_ok else "a figure outside the plan changed or the figure count moved")
        report = {
            "written": os.path.basename(args.output),
            "steps": steps,
            "audit_after": {"summary": {k: sum(1 for v in after["checks"].values() if v["status"] == k) for k in ("fail", "warn", "pass")}, "checks": {k: v["status"] for k, v in after["checks"].items()}},
            "not_done": [
                "The tagged flag and the PDF/UA identifier are not written: set them only after a validator (veraPDF or PAC) passes.",
                "The structure tree, reading order, tables, lists, bookmarks and link text are not changed here.",
                "Every alt text is a draft for a person to check against the figure.",
            ],
        }
        print(json.dumps(report, indent=2, ensure_ascii=True))
        return 0 if all(s["status"] in ("confirmed", "skipped") for s in steps) else 4
    except c.Refusal as r:
        if out_file is not None:
            out_file.close()
            try:
                os.unlink(args.output)
            except OSError:
                pass
        print(json.dumps({"refused": True, "reason": str(r), "steps": steps}))
        return r.code
    except Exception as e:  # noqa: BLE001 - never leave a half-written output behind
        if out_file is not None:
            out_file.close()
            try:
                os.unlink(args.output)
            except OSError:
                pass
        print(json.dumps({"refused": True, "reason": f"unexpected {type(e).__name__}; no file was kept", "steps": steps}))
        return 3


if __name__ == "__main__":
    sys.exit(main())
