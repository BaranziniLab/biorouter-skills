#!/usr/bin/env python3
"""Read and check a .pptx deck with the standard library only.

Written for Biorouter. The checks follow ideas in three sources: the
thesis-defense-pptx skill (zouchenzhen, Apache-2.0: dump before replacing,
stale-text scan, never edit the original, guarded replacement that keeps run
formatting), the ib-check-deck skill (anthropics/financial-services,
Apache-2.0: numbers must agree across slides) and the ARIS slides skills (MIT:
notes must survive a polish byte for byte). The code is new. It needs no
python-pptx and no PyMuPDF, so it runs anywhere Python runs.

Every command reads the deck, never edits it, except `replace`, which writes a
NEW file and refuses to overwrite or to write over the input.

  python3 -I deck_tools.py dump DECK
  python3 -I deck_tools.py titles DECK
  python3 -I deck_tools.py scan DECK --bad "TODO,old project name"
  python3 -I deck_tools.py notes-hash DECK
  python3 -I deck_tools.py notes-compare BEFORE AFTER
  python3 -I deck_tools.py numbers DECK
  python3 -I deck_tools.py replace DECK NEW_DECK --map map.json
  python3 -I deck_tools.py --self-test

Exit codes: 0 clean; 1 findings; 2 the deck could not be read or the command was
refused. A deck that cannot be read is never reported as clean.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import posixpath
import re
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

A = "http://schemas.openxmlformats.org/drawingml/2006/main"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
MAX_ENTRY, MAX_ENTRIES = 32 * 1024 * 1024, 5000


class DeckError(Exception):
    pass


class Deck:
    def __init__(self, path):
        self.path = Path(path)
        try:
            self.z = zipfile.ZipFile(self.path)
        except (OSError, zipfile.BadZipFile) as e:
            raise DeckError(f"cannot open {path}: {e}")
        infos = self.z.infolist()
        if len(infos) > MAX_ENTRIES or any(i.file_size > MAX_ENTRY for i in infos):
            raise DeckError("archive too large or has too many parts")
        self.names = {i.filename for i in infos}
        self.slides = self._slide_order()

    def raw(self, name) -> str:
        try:
            data = self.z.read(name).decode("utf-8")
        except (KeyError, UnicodeDecodeError) as e:
            raise DeckError(f"cannot read part {name}: {e}")
        if "<!DOCTYPE" in data or "<!ENTITY" in data:
            raise DeckError(f"part {name} declares a DOCTYPE or entity; refusing to parse")
        return data

    def xml(self, name):
        try:
            return ET.fromstring(self.raw(name))
        except ET.ParseError as e:
            raise DeckError(f"part {name} is not valid XML: {e}")

    def _rels(self, part):
        d, b = posixpath.split(part)
        rels = posixpath.join(d, "_rels", b + ".rels")
        if rels not in self.names:
            return {}
        out = {}
        for r in self.xml(rels).findall(f"{{{PKG}}}Relationship"):
            if r.get("TargetMode") == "External":
                continue
            out[r.get("Id")] = (r.get("Type", ""), posixpath.normpath(posixpath.join(d, r.get("Target"))))
        return out

    def _slide_order(self):
        if "ppt/presentation.xml" not in self.names:
            raise DeckError("not a PowerPoint deck: ppt/presentation.xml is missing")
        rels, order = self._rels("ppt/presentation.xml"), []
        for s in self.xml("ppt/presentation.xml").iter(f"{{{P}}}sldId"):
            rid = s.get(f"{{{R}}}id")
            if rid not in rels:
                raise DeckError(f"slide list names relationship {rid} that does not exist")
            order.append(rels[rid][1])
        return order

    def related(self, part, kind):
        return [t for ty, t in self._rels(part).values() if ty.endswith("/" + kind) and t in self.names]


def paragraphs(root):
    """Yield (shape_name, is_title, paragraph_text) for every paragraph in a part."""
    for sp in root.iter():
        tag = sp.tag.rsplit("}", 1)[-1]
        if tag not in ("sp", "graphicFrame", "pic"):
            continue
        nv = next((e for e in sp.iter() if e.tag.endswith("}cNvPr")), None)
        name = nv.get("name", "") if nv is not None else ""
        ph = next((e for e in sp.iter() if e.tag == f"{{{P}}}ph"), None)
        title = ph is not None and ph.get("type") in ("title", "ctrTitle")
        for p in sp.iter(f"{{{A}}}p"):
            text = "".join(t.text or "" for t in p.iter(f"{{{A}}}t")).strip()
            if text:
                yield name, title, text


def slide_info(deck, i, part):
    root = deck.xml(part)
    texts = list(paragraphs(root))
    title = next((t for _, is_t, t in texts if is_t), "")
    notes = ""
    for n in deck.related(part, "notesSlide"):
        notes = "\n".join(t for _, _, t in paragraphs(deck.xml(n)))
    return {"slide": i, "part": part, "title": title, "texts": [{"shape": n, "text": t} for n, _, t in texts], "notes": notes}


def all_text_parts(deck):
    """Every XML and relationship part of the package that can carry text.

    That is slides, notes, layouts, masters, comments, charts, SmartArt data,
    presentation.xml (section names), custom properties, hyperlink targets in
    every .rels file, and the document properties. Picture alt text and shape
    names live in attributes, which the scan reads too.
    """
    return [n for n in sorted(deck.names) if n.endswith((".xml", ".rels")) and n != "[Content_Types].xml"]


def unscanned_parts(deck):
    """Parts the scan cannot read as text (pictures, embedded workbooks, fonts): listed, never silently skipped."""
    scanned = set(all_text_parts(deck))
    return [n for n in sorted(deck.names) if not n.endswith("/") and n not in scanned and n != "[Content_Types].xml"]


def cmd_dump(deck, a):
    info = [slide_info(deck, i, p) for i, p in enumerate(deck.slides, 1)]
    print(json.dumps({"slides": len(info), "deck": info}, indent=1, ensure_ascii=False))
    return 0


def cmd_titles(deck, a):
    rows, seen, bad = [], {}, 0
    for i, p in enumerate(deck.slides, 1):
        t = slide_info(deck, i, p)["title"]
        flags = []
        if not t:
            flags.append("no title")
        elif len(t.split()) < 4:
            flags.append("under 4 words: a topic label, not a claim")
        elif len(t.split()) > 20:
            flags.append("over 20 words")
        if t and t.lower() in seen:
            flags.append(f"same as slide {seen[t.lower()]}")
        seen.setdefault(t.lower(), i)
        bad += bool(flags)
        rows.append(f"{i:3d}  {t or '(none)'}" + (f"   <-- {'; '.join(flags)}" if flags else ""))
    print("\n".join(rows))
    print(f"{bad} slide(s) need a look. Read the titles alone as the argument of the talk; the flags are heuristics.")
    return 1 if bad else 0


def cmd_scan(deck, a):
    terms = [t.strip() for t in (a.bad or "").split(",") if t.strip()]
    if a.bad_file:
        terms += [l.strip() for l in Path(a.bad_file).read_text(encoding="utf-8").splitlines() if l.strip()]
    if not terms:
        raise DeckError("give --bad or --bad-file: a scan with no terms checks nothing")
    hits = []
    norm = lambda x: re.sub(r"\s+", " ", x).strip().lower()
    wanted = [(t, norm(t)) for t in terms]
    for part in all_text_parts(deck):
        root = deck.xml(part)
        # A phrase is often split across runs ("Old " + "Project Name"), so join the
        # runs of each paragraph with no separator before matching.
        chunks = ["".join(t.text or "" for t in p.iter(f"{{{A}}}t")) for p in root.iter(f"{{{A}}}p")]
        # Everything else: any text node, and every attribute value (alt text, names,
        # titles, hyperlink targets, section names).
        chunks.append(" ".join(t.text for t in root.iter() if t.text and t.text.strip()))
        for el in root.iter():
            chunks.extend(v for v in el.attrib.values() if v.strip())
        text = "\n".join(norm(c) for c in chunks)
        for term, nterm in wanted:
            if nterm and nterm in text:
                hits.append(f"{part}: {term!r}")
    skipped = unscanned_parts(deck)
    print(f"scanned {len(all_text_parts(deck))} XML and relationship parts (slides, notes, layouts, masters, charts, diagrams, alt text, hyperlinks, sections, properties) for {len(terms)} term(s)")
    print("\n".join(hits) if hits else "no stale terms found in the scanned parts")
    if skipped:
        print(f"NOT scanned ({len(skipped)} binary parts: pictures, embedded workbooks, fonts). Text inside them (a chart's workbook, text baked into an image) needs a look by eye: " + ", ".join(skipped[:12]) + (" ..." if len(skipped) > 12 else ""))
    return 1 if hits else 0


def notes_hashes(deck):
    out = {}
    for i, p in enumerate(deck.slides, 1):
        out[i] = hashlib.sha256(slide_info(deck, i, p)["notes"].encode("utf-8")).hexdigest()
    return out


def cmd_notes_hash(deck, a):
    for i, h in notes_hashes(deck).items():
        print(f"{i:3d}  {h}")
    return 0


def cmd_notes_compare(deck, a):
    other = Deck(a.other)
    x, y = notes_hashes(deck), notes_hashes(other)
    problems = []
    if len(x) != len(y):
        problems.append(f"slide count changed: {len(x)} -> {len(y)}")
    for i in sorted(set(x) & set(y)):
        if x[i] != y[i]:
            problems.append(f"slide {i}: notes differ")
    print("\n".join(problems) if problems else f"notes identical on all {len(x)} slides")
    return 1 if problems else 0


NUM = re.compile(r"(?<![\w.])([-+−]?)(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?\s?(%|bps|bp|x|k|m|mm|bn|b|million|billion|thousand)?(?![\w])", re.I)
SCALE = {"k": 1e3, "thousand": 1e3, "m": 1e6, "mm": 1e6, "million": 1e6, "b": 1e9, "bn": 1e9, "billion": 1e9}
STOP = {"the", "a", "an", "of", "in", "on", "for", "to", "and", "or", "is", "was", "are", "were", "by", "at", "with", "from", "as"}


def cmd_numbers(deck, a):
    """Group numbers by the words just before them and report labels whose values disagree."""
    seen = {}
    for i, p in enumerate(deck.slides, 1):
        for _, _, text in paragraphs(deck.xml(p)):
            for m in NUM.finditer(text):
                sign, whole, frac, unit = m.group(1), m.group(2), m.group(3) or "", (m.group(4) or "").lower()
                raw = float(whole.replace(",", "") + frac) * (-1 if sign in ("-", "−") else 1)
                if not unit and not frac and 1900 <= raw <= 2100:
                    continue  # a year
                val = raw * SCALE.get(unit, 1)
                words = [w for w in re.findall(r"[A-Za-z][A-Za-z\-]+", text[:m.start()])[-3:] if w.lower() not in STOP]
                if not words:
                    continue
                kind = "%" if unit == "%" else ("x" if unit == "x" else ("bps" if unit in ("bps", "bp") else "n"))
                seen.setdefault((" ".join(words).lower(), kind), []).append((i, m.group(0).strip(), val))
    conflicts = []
    for (label, kind), occ in sorted(seen.items()):
        vals = {round(v, 9) for _, _, v in occ}
        if len(vals) > 1:
            conflicts.append(f"'{label}' ({kind}): " + "; ".join(f"slide {s}: {t}" for s, t, _ in occ))
    print(f"{len(seen)} labelled number groups")
    print("\n".join(conflicts) if conflicts else "no label shows two different values")
    print("These are candidates. A match needs a person to read both slides; no match does not prove the numbers are right.")
    return 1 if conflicts else 0


def paragraph_blocks(xml):
    return list(re.finditer(r"<a:p>.*?</a:p>|<a:p\s[^>]*>.*?</a:p>", xml, re.S))


def para_text(block):
    return unesc("".join(re.findall(r"<a:t>(.*?)</a:t>", block, re.S))).strip()


def unesc(s):
    return s.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&apos;", "'").replace("&amp;", "&")


def cmd_replace(deck, a):
    src, dst = Path(a.deck).resolve(), Path(a.out).resolve()
    if dst == src or dst.exists():
        raise DeckError("refusing: the output must be a new file; the original is never edited or overwritten")
    mp = json.loads(Path(a.map).read_text(encoding="utf-8"))
    edits = {}
    for n, item in enumerate(mp, 1):
        try:
            slide, old, new = int(item["slide"]), str(item["old"]), str(item["new"])
        except (KeyError, TypeError, ValueError):
            raise DeckError(f"map entry {n} needs slide, old and new")
        if not 1 <= slide <= len(deck.slides):
            raise DeckError(f"map entry {n}: slide {slide} does not exist")
        part = deck.slides[slide - 1]
        xml = edits.get(part) or deck.raw(part)
        hits = [b for b in paragraph_blocks(xml) if para_text(b.group(0)) == old.strip()]
        if len(hits) != 1:
            raise DeckError(f"map entry {n}: expected exactly 1 paragraph equal to {old!r} on slide {slide}, found {len(hits)}")
        blk = hits[0].group(0)
        if "<a:fld" in blk or "<a:br" in blk:
            raise DeckError(f"map entry {n}: that paragraph holds a field or a line break; edit it by hand")
        runs = list(re.finditer(r"<a:r>.*?</a:r>", blk, re.S))
        if not runs:
            raise DeckError(f"map entry {n}: no text runs in that paragraph")
        first = re.sub(r"<a:t>.*?</a:t>|<a:t/>", lambda m: f"<a:t>{escape(new)}</a:t>", runs[0].group(0), count=1, flags=re.S)
        newblk = blk[:runs[0].start()] + first + blk[runs[-1].end():]
        edits[part] = xml[:hits[0].start()] + newblk + xml[hits[0].end():]
    with tempfile.NamedTemporaryFile(dir=dst.parent, suffix=".tmp", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        with zipfile.ZipFile(tmp_path, "w") as out:
            for info in deck.z.infolist():
                data = edits[info.filename].encode("utf-8") if info.filename in edits else deck.z.read(info.filename)
                zi = zipfile.ZipInfo(info.filename, info.date_time)
                zi.compress_type, zi.external_attr = info.compress_type, info.external_attr
                out.writestr(zi, data)
        Deck(tmp_path)  # the copy must open
        tmp_path.rename(dst)
    finally:
        tmp_path.unlink(missing_ok=True)
    before, after = notes_hashes(deck), notes_hashes(Deck(dst))
    if before != after:
        dst.unlink()
        raise DeckError("notes changed during replacement; the new file was removed")
    print(f"wrote {dst} ({len(mp)} replacement(s), notes unchanged on all {len(before)} slides). Dump it and render it before you trust it.")
    return 0


CMDS = {"dump": cmd_dump, "titles": cmd_titles, "scan": cmd_scan, "notes-hash": cmd_notes_hash,
        "notes-compare": cmd_notes_compare, "numbers": cmd_numbers, "replace": cmd_replace}


def self_test():
    """Build a tiny invented deck and run every command on it."""
    def part(n, body):
        return (f'<?xml version="1.0"?><p:sld xmlns:a="{A}" xmlns:p="{P}"><p:cSld><p:spTree>{body}</p:spTree></p:cSld></p:sld>')
    def sp(name, ph, paras):
        phx = f'<p:ph type="{ph}"/>' if ph else ""
        def run(r):
            return '<a:r><a:rPr b="1"/><a:t>' + escape(r) + '</a:t></a:r>'
        ps = "".join("<a:p>" + "".join(run(r) for r in p) + "</a:p>" for p in paras)
        return f'<p:sp><p:nvSpPr><p:cNvPr id="2" name="{name}"/><p:cNvSpPr/><p:nvPr>{phx}</p:nvPr></p:nvSpPr><p:txBody>{ps}</p:txBody></p:sp>'
    def notes(text):
        return f'<?xml version="1.0"?><p:notes xmlns:a="{A}" xmlns:p="{P}"><p:cSld><p:spTree>{sp("n", None, [[text]])}</p:spTree></p:cSld></p:notes>'
    rel = lambda items: '<?xml version="1.0"?><Relationships xmlns="%s">%s</Relationships>' % (PKG, "".join(items))
    files = {
        "ppt/presentation.xml": f'<p:presentation xmlns:p="{P}" xmlns:r="{R}"><p:sldIdLst><p:sldId id="256" r:id="rId1"/><p:sldId id="257" r:id="rId2"/></p:sldIdLst></p:presentation>',
        "ppt/_rels/presentation.xml.rels": rel(['<Relationship Id="rId1" Type="x/slide" Target="slides/slide1.xml"/>', '<Relationship Id="rId2" Type="x/slide" Target="slides/slide2.xml"/>']),
        "ppt/slides/slide1.xml": part(1, sp("Title 1", "title", [["Drug X cut relapse by 40%"]]) + sp("Body", None, [["Relapse rate fell ", "to 12%"], ["Sample size 240"]])),
        "ppt/slides/slide2.xml": part(2, sp("Title 1", "title", [["Results"]]) + sp("Body", None, [["Relapse rate fell to 14%"], ["TODO add CI"]])),
        "ppt/slides/_rels/slide1.xml.rels": rel(['<Relationship Id="rId1" Type="x/notesSlide" Target="../notesSlides/notesSlide1.xml"/>']),
        "ppt/notesSlides/notesSlide1.xml": notes("Say the 12 percent figure comes from the invented cohort."),
        "ppt/slideMasters/slideMaster1.xml": part(0, sp("Footer", None, [["Old Project Name"]])),
        "ppt/slideLayouts/slideLayout1.xml": part(0, sp("Footer", None, [["Legacy ", "Lab  Name"]])),
        "ppt/charts/chart1.xml": '<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:v>Series Chartterm</c:v></c:chartSpace>',
        "ppt/diagrams/data1.xml": f'<dgm:dataModel xmlns:dgm="d" xmlns:a="{A}"><a:p><a:r><a:t>Smartterm node</a:t></a:r></a:p></dgm:dataModel>',
        "ppt/slides/slide3.xml": part(3, '<p:pic><p:nvPicPr><p:cNvPr id="9" name="Picture 9" descr="Alttextterm photo"/></p:nvPicPr></p:pic>'),
        "ppt/slides/_rels/slide3.xml.rels": rel(['<Relationship Id="rId5" Type="x/hyperlink" Target="https://old.example/linkterm" TargetMode="External"/>']),
        "ppt/presentation.xml.sections": "",
        "docProps/custom.xml": '<Properties><property name="Project"><vt:lpwstr xmlns:vt="v">Customterm</vt:lpwstr></property></Properties>',
        "ppt/media/image1.png": "binary",
    }
    files["ppt/presentation.xml"] = files["ppt/presentation.xml"].replace("</p:presentation>", '<p:extLst><p14:section xmlns:p14="p" name="Sectionterm"/></p:extLst></p:presentation>')
    files.pop("ppt/presentation.xml.sections")
    ok = True
    def expect(label, got, want):
        nonlocal ok
        ok &= got == want
        print(f"self-test {label:34s} want {want} got {got}")
    with tempfile.TemporaryDirectory() as d:
        deck_path = Path(d) / "deck.pptx"
        with zipfile.ZipFile(deck_path, "w", zipfile.ZIP_DEFLATED) as z:
            for k, v in files.items():
                z.writestr(k, v)
        deck = Deck(deck_path)
        import io, contextlib
        def run(cmd, **kw):
            ns = argparse.Namespace(deck=str(deck_path), bad=None, bad_file=None, other=None, out=None, map=None, **kw)
            with contextlib.redirect_stdout(io.StringIO()):
                try:
                    return CMDS[cmd](deck, ns)
                except DeckError:
                    return 2
        expect("titles flags the label 'Results'", run("titles"), 1)
        expect("scan finds TODO and master text", CMDS["scan"](deck, argparse.Namespace(bad="old project name,TODO", bad_file=None)), 1)
        expect("scan finds a term split across runs", CMDS["scan"](deck, argparse.Namespace(bad="legacy lab name", bad_file=None)), 1)
        expect("scan with a clean term is 0", CMDS["scan"](deck, argparse.Namespace(bad="zzz-not-there", bad_file=None)), 0)
        for t in ("chartterm", "smartterm", "alttextterm", "linkterm", "sectionterm", "customterm"):
            expect(f"scan reaches {t}", CMDS["scan"](deck, argparse.Namespace(bad=t, bad_file=None)), 1)
        expect("binary parts are listed as unscanned", unscanned_parts(deck), ["ppt/media/image1.png"])
        expect("scan with no terms is refused", run("scan"), 2)
        expect("numbers finds 12% vs 14%", run("numbers"), 1)
        mp = Path(d) / "map.json"
        mp.write_text(json.dumps([{"slide": 1, "old": "Relapse rate fell to 12%", "new": "Relapse rate fell to 12.0% (n=240)"}]))
        out = Path(d) / "deck_v2.pptx"
        expect("replace writes a new copy", CMDS["replace"](deck, argparse.Namespace(deck=str(deck_path), out=str(out), map=str(mp))), 0)
        text = Deck(out).raw("ppt/slides/slide1.xml")
        expect("run formatting kept", 'rPr b="1"' in text and "12.0% (n=240)" in text, True)
        try:
            CMDS["replace"](deck, argparse.Namespace(deck=str(deck_path), out=str(deck_path), map=str(mp)))
            refused = False
        except DeckError:
            refused = True
        expect("replace refuses to overwrite original", refused, True)
        mp.write_text(json.dumps([{"slide": 1, "old": "no such text", "new": "x"}]))
        try:
            CMDS["replace"](deck, argparse.Namespace(deck=str(deck_path), out=str(Path(d) / "v3.pptx"), map=str(mp)))
            refused = False
        except DeckError:
            refused = True
        expect("replace refuses a missing match", refused, True)
        expect("notes unchanged after replace", CMDS["notes-compare"](deck, argparse.Namespace(other=str(out))), 0)
        bad = Path(d) / "bad.pptx"
        bad.write_bytes(b"not a zip")
        try:
            Deck(bad)
            unreadable = False
        except DeckError:
            unreadable = True
        expect("an unreadable deck is an error", unreadable, True)
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--self-test", action="store_true")
    sub = p.add_subparsers(dest="cmd")
    for c in CMDS:
        s = sub.add_parser(c)
        s.add_argument("deck")
        if c == "scan":
            s.add_argument("--bad"); s.add_argument("--bad-file")
        if c == "notes-compare":
            s.add_argument("other")
        if c == "replace":
            s.add_argument("out"); s.add_argument("--map", required=True)
    a = p.parse_args(argv)
    if a.self_test:
        return self_test()
    if not a.cmd:
        p.error("a command is required")
    try:
        return CMDS[a.cmd](Deck(a.deck), a)
    except (DeckError, OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
