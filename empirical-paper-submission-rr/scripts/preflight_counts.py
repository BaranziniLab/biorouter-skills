#!/usr/bin/env python3
"""Count words and list loose ends in a manuscript before submission.

Reports the abstract and body word counts against limits you give, leftover placeholders and
revision markers, and figure and table callouts that have no caption (and captions nothing cites).
It reads one file, makes no network calls and changes nothing.

How words are counted: runs of letters, digits, apostrophes and hyphens, after removing LaTeX commands
(their text arguments stay), code fences, front matter and URLs, plus comments in .tex files and
$...$ math in .tex and .qmd files only (a % or $ elsewhere is a unit or a currency sign and is counted). The body
excludes the abstract and the references section; headings and captions are counted. A callout
like "Figures 2 and 3" or "Figure 2-3" is checked by its first number only. Venues count differently, so confirm against the
venue's rules.

Usage: python3 -I preflight_counts.py MANUSCRIPT [--abstract-limit N] [--word-limit N] [--json]
Exit status: 0 nothing to report, 1 a limit is exceeded or a loose end was found, 2 unreadable.
"""

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _textio import UnreadableFile, die, read_manuscript, snippet  # noqa: E402

WORD = re.compile(r"[A-Za-z0-9]+(?:['\u2019-][A-Za-z0-9]+)*")
PLACEHOLDER = re.compile(
    r"\b(?:TODO|FIXME|TBD|XXX)\b|\[(?:FILL|INSERT|CITE|REF)[^\]]*\]|\[\?\]|(?<![\w?])\?\?(?![\w?])"
    r"|\\(?:todo|revise|fix|new|hl)\b|\\textcolor\{red\}",
)
REF_HEAD = re.compile(
    r"^\s*(?:#+\s*|\\(?:sub)*section\*?\{|\*\*)?\s*(?:references?|bibliography|literature cited|works cited)\b",
    re.IGNORECASE,
)
APPENDIX_HEAD = re.compile(r"^\s*(?:#+\s*|\\(?:sub)*section\*?\{|\*\*)?\s*(?:appendix|appendices|supplement\w*)\b", re.I)
ABSTRACT_HEAD = re.compile(r"^\s*(?:#+\s*|\\(?:sub)*section\*?\{|\*\*)?\s*abstract\b\W*$", re.IGNORECASE)
ANY_HEAD = re.compile(r"^\s*(?:#+\s|\\(?:sub)*section\b|\*\*[^*]+\*\*\s*$)")
STRUCTURED_LABEL = re.compile(
    r"^\s*(?:background|objectives?|aims?|purpose|context|design|setting|settings|participants|patients|"
    r"methods?|measurements?|interventions?|main outcomes?|outcomes?|results?|findings|conclusions?|"
    r"interpretation|significance|funding|importance)\s*:?\s*$",
    re.IGNORECASE,
)


def plain_heading(line):
    """True for a line that is a heading by shape (Word and plain text have no markup).

    A heading is short, starts with a capital letter or a number, and does not end like a sentence.
    The labels of a structured abstract (Background, Methods, ...) are not headings.
    """
    text = line.strip()
    if not text or STRUCTURED_LABEL.match(text):
        return False
    if len(text.split()) > 10 or text[-1] in ".?!;,":
        return False
    if text.endswith(":") and not re.match(r"(?i)^\s*keywords?\b", text):
        return False
    return text[0].isupper() or text[0].isdigit()


CAPTION = re.compile(r"^\s*(?:\*\*|_|\|)?\s*(Figure|Fig\.|Table|Tab\.)\s+(S?\d+)\s*(?:[.:|]|\*\*)", re.IGNORECASE)
CALLOUT = re.compile(r"\b(Figure|Fig\.|Figs?\.|Table|Tab\.)\s*(S?\d+)", re.IGNORECASE)
LABEL = re.compile(r"\\label\{((?:fig|tab|table|figure)[^}]*)\}")
REFCMD = re.compile(r"\\(?:auto|c|C|eq|page)?ref\{([^}]*)\}")


def kind_of(word):
    return "Table" if word.lower().startswith("tab") else "Figure"


TEX_SUFFIXES = (".tex",)
MATH_SUFFIXES = (".tex", ".qmd")


def strip_markup(text, source=""):
    """Remove what venues do not count. `source` is the file name or suffix of the manuscript.

    A percent sign starts a comment only in .tex; in Markdown, Word and plain text it is a unit
    ("5% of patients"). Dollar signs delimit math only in .tex and .qmd; elsewhere they are currency.
    """
    source = str(source).lower()
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    if source.endswith(TEX_SUFFIXES):
        text = re.sub(r"(?m)(?<!\\)%.*$", " ", text)
    if source.endswith(MATH_SUFFIXES):
        text = re.sub(r"\$\$.*?\$\$|\$[^$\n]*\$", " ", text, flags=re.DOTALL)
    text = re.sub(r"\\\[.*?\\\]|\\\(.*?\\\)", " ", text, flags=re.DOTALL)
    text = re.sub(r"\\begin\{(?:equation|align|eqnarray)\*?\}.*?\\end\{(?:equation|align|eqnarray)\*?\}", " ", text, flags=re.DOTALL)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"\\(?:cite|citep|citet|ref|autoref|cref|label|bibliography|bibliographystyle|input|include|usepackage)\*?(?:\[[^\]]*\])*\{[^}]*\}", " ", text)
    text = re.sub(r"\\[A-Za-z]+\*?", " ", text)
    return re.sub(r"[{}\\]", " ", text)


def count_words(text, source=""):
    return len(WORD.findall(strip_markup(text, source)))


def drop_front_matter(lines):
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() in ("---", "..."):
                return lines[1 : i], lines[i + 1 :]
    return [], lines


def yaml_abstract(front):
    for i, line in enumerate(front):
        match = re.match(r"^abstract\s*:\s*(.*)$", line)
        if not match:
            continue
        value = match.group(1).strip()
        if value[:1] in (">", "|"):
            block = []
            for follow in front[i + 1 :]:
                if follow.startswith((" ", "\t")) or not follow.strip():
                    block.append(follow)
                else:
                    break
            return "\n".join(block)
        return value.strip("'\"")
    return None


def split_sections(text):
    """Return (abstract_text or None, body_text, had_references)."""
    lines = text.splitlines()
    front, lines = drop_front_matter(lines)
    abstract = yaml_abstract(front)
    joined = "\n".join(lines)
    env = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", joined, flags=re.DOTALL)
    if env and abstract is None:
        abstract = env.group(1)
        joined = joined.replace(env.group(0), " ")
        lines = joined.splitlines()
    body, in_abs, in_refs, refs_seen = [], False, False, False
    abs_lines = []
    for line in lines:
        if abstract is None and ABSTRACT_HEAD.match(line) and not in_refs:
            in_abs = True
            continue
        if in_abs:
            if ANY_HEAD.match(line) or REF_HEAD.match(line) or plain_heading(line):
                in_abs = False
            else:
                abs_lines.append(line)
                continue
        if "\\begin{thebibliography}" in line or re.match(r"^\s*\\bibliography\{", line) or REF_HEAD.match(line):
            in_refs = True
            refs_seen = True
        elif in_refs and APPENDIX_HEAD.match(line):
            in_refs = False
        if not in_refs:
            body.append(line)
    if abstract is None and abs_lines:
        abstract = "\n".join(abs_lines)
    return abstract, "\n".join(body), refs_seen


def placeholders(text):
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith("%") and "TODO" not in line:
            continue
        for match in PLACEHOLDER.finditer(line):
            found.append({"line": number, "marker": match.group(0), "text": snippet(line)})
    return found


def callouts(text):
    """Return a dict of problems, or None when no caption or label convention is found."""
    captions, cited = {}, {}
    for number, line in enumerate(text.splitlines(), start=1):
        match = CAPTION.match(line)
        if match:
            captions.setdefault((kind_of(match.group(1)), match.group(2).upper()), number)
            continue
        if line.lstrip().startswith("%"):
            continue
        for found in CALLOUT.finditer(line):
            cited.setdefault((kind_of(found.group(1)), found.group(2).upper()), number)
    labels = {m.group(1) for m in LABEL.finditer(text)}
    refs = set()
    for m in REFCMD.finditer(text):
        refs.update(part.strip() for part in m.group(1).split(","))
    out = {"checked": [], "cited_without_caption": [], "caption_never_cited": [],
           "ref_without_label": [], "label_never_referenced": []}
    if captions:
        out["checked"].append("numbered captions")
        out["cited_without_caption"] = sorted(f"{k} {n} (line {ln})" for (k, n), ln in cited.items() if (k, n) not in captions)
        out["caption_never_cited"] = sorted(f"{k} {n} (line {ln})" for (k, n), ln in captions.items() if (k, n) not in cited)
    if labels or refs:
        fig_refs = {r for r in refs if re.match(r"(?:fig|tab|table|figure)", r)}
        out["checked"].append("LaTeX labels")
        out["ref_without_label"] = sorted(fig_refs - labels)
        out["label_never_referenced"] = sorted(labels - refs)
    return out if out["checked"] else None


def build_report(text, abstract_limit=None, word_limit=None, source=""):
    abstract, body, refs_seen = split_sections(text)
    report = {
        "abstract_words": count_words(abstract, source) if abstract is not None else None,
        "body_words": count_words(body, source),
        "references_found": refs_seen,
        "abstract_limit": abstract_limit,
        "word_limit": word_limit,
        "placeholders": placeholders(text),
        "callouts": callouts(text),
        "problems": [],
    }
    if abstract is None:
        report["problems"].append("no abstract found; the abstract count was not made")
    elif abstract_limit is not None and report["abstract_words"] > abstract_limit:
        report["problems"].append(f"abstract has {report['abstract_words']} words, limit {abstract_limit}")
    if word_limit is not None and report["body_words"] > word_limit:
        report["problems"].append(f"body has {report['body_words']} words, limit {word_limit}")
    if not refs_seen:
        report["problems"].append("no references section found; body count may include references")
    if report["placeholders"]:
        report["problems"].append(f"{len(report['placeholders'])} placeholder or revision marker(s)")
    c = report["callouts"]
    if c:
        for key in ("cited_without_caption", "caption_never_cited", "ref_without_label", "label_never_referenced"):
            if c[key]:
                report["problems"].append(f"{key.replace('_', ' ')}: {', '.join(c[key])}")
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("manuscript")
    parser.add_argument("--abstract-limit", type=int)
    parser.add_argument("--word-limit", type=int)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        text, _ = read_manuscript(args.manuscript)
    except (UnreadableFile, OSError) as err:
        return die(str(err))
    report = build_report(text, args.abstract_limit, args.word_limit, args.manuscript)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"abstract words: {report['abstract_words'] if report['abstract_words'] is not None else 'not found'}")
        print(f"body words (without abstract and references): {report['body_words']}")
        for item in report["placeholders"]:
            print(f"placeholder line {item['line']}: {item['marker']}  {item['text']}")
        if report["callouts"] is None:
            print("figure and table callouts: no numbered captions or LaTeX labels found, not checked")
        for problem in report["problems"]:
            print(f"FINDING: {problem}")
        if not report["problems"]:
            print("nothing to report")
    return 1 if report["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
