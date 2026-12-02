"""Shared reading helpers for the submission scripts. Standard library only, no network."""

import re
import sys
import zipfile
from xml.etree import ElementTree

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
TEXT_SUFFIXES = {".txt", ".md", ".markdown", ".tex", ".qmd", ".rmd", ".rst", ""}


class UnreadableFile(Exception):
    """The file cannot be read as manuscript text."""


def _docx_paragraphs(root):
    paragraphs = []
    for para in root.iter(W_NS + "p"):
        parts = []
        for node in para.iter():
            if node.tag == W_NS + "t" and node.text:
                parts.append(node.text)
            elif node.tag in (W_NS + "tab", W_NS + "br"):
                parts.append(" ")
        paragraphs.append("".join(parts))
    return paragraphs


def read_manuscript(path):
    """Return (text, properties). properties maps docx core properties to their values."""
    lower = str(path).lower()
    if lower.endswith(".pdf"):
        raise UnreadableFile("PDF files are not read; give the source, a .docx or a text export")
    if lower.endswith(".docx"):
        try:
            with zipfile.ZipFile(path) as archive:
                names = archive.namelist()
                if "word/document.xml" not in names:
                    raise UnreadableFile("not a Word document: word/document.xml is missing")
                total = sum(info.file_size for info in archive.infolist())
                if total > 200 * 1024 * 1024:
                    raise UnreadableFile("the archive expands to more than 200 MB")
                paragraphs = _docx_paragraphs(ElementTree.fromstring(archive.read("word/document.xml")))
                for extra in ("word/footnotes.xml", "word/endnotes.xml"):
                    if extra in names:
                        paragraphs += _docx_paragraphs(ElementTree.fromstring(archive.read(extra)))
                props = {}
                if "docProps/core.xml" in names:
                    core = ElementTree.fromstring(archive.read("docProps/core.xml"))
                    for node in core.iter():
                        tag = node.tag.rsplit("}", 1)[-1]
                        if tag in ("creator", "lastModifiedBy") and node.text and node.text.strip():
                            props[tag] = node.text.strip()
        except (zipfile.BadZipFile, ElementTree.ParseError) as err:
            raise UnreadableFile(f"cannot read the Word document: {err}") from err
        return "\n".join(paragraphs), props
    try:
        with open(path, "rb") as handle:
            raw = handle.read()
    except OSError as err:
        raise UnreadableFile(f"cannot open the file: {err}") from err
    if b"\x00" in raw[:4096]:
        raise UnreadableFile("the file looks binary; give the source, a .docx or a text export")
    return raw.decode("utf-8", errors="replace"), {}


def snippet(line, limit=100):
    line = re.sub(r"\s+", " ", line).strip()
    return line if len(line) <= limit else line[: limit - 3] + "..."


def die(message):
    print(f"error: {message}", file=sys.stderr)
    return 2
