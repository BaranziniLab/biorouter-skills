#!/usr/bin/env python3
# Copyright 2026 Baranzini Lab, University of California, San Francisco
# SPDX-License-Identifier: Apache-2.0
#
# Part of the pdf-pii-redaction skill for Biorouter.
"""
Builds the invented PDFs the tests run on. Every name, number, date and address
in them is made up for this test. Run with the runtime's Python (the scanned page
is drawn with PDFium):

    python -I make_fixtures.py OUTPUT_FOLDER
"""

from __future__ import annotations

import sys
import zlib
from pathlib import Path

sys.dont_write_bytecode = True

# The invented identity and the values the tests look for in every output.
IDENTITY = {
    "name": "Jane Roe",
    "surname": "Roe",
    "mrn": "4527832",
    "dob": "03/14/1952",
    "phone": "(415) 555-0134",
    "street": "1200 Ocean View Street",
    "ssn": "123-45-6789",
    "email": "jane.roe@example.org",
    "doctor": "Ann Lee",
    "hidden": "Wilhelmina Zork",
}
# Words that are not identifiers and must survive redaction.
KEEP_WORDS = ["Discharge", "summary", "cholesterol", "Hemoglobin"]


def pdf_string(s: str) -> bytes:
    return b"(" + s.encode("latin-1").replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)") + b")"


def build(objects: dict[int, bytes], root: int, info: int | None = None) -> bytes:
    """A PDF from numbered object bodies."""
    out = bytearray(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n")
    offsets = {}
    for num in sorted(objects):
        offsets[num] = len(out)
        out += b"%d 0 obj\n" % num + objects[num] + b"\nendobj\n"
    size = max(objects) + 1
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % size
    for num in range(1, size):
        out += b"%010d 00000 n \n" % offsets[num] if num in offsets else b"0000000000 65535 f \n"
    trailer = b"/Size %d /Root %d 0 R" % (size, root)
    if info:
        trailer += b" /Info %d 0 R" % info
    out += b"trailer\n<< " + trailer + b" >>\nstartxref\n%d\n%%%%EOF\n" % xref
    return bytes(out)


def stream(data: bytes, extra: bytes = b"") -> bytes:
    return b"<< /Length %d " % len(data) + extra + b">>\nstream\n" + data + b"\nendstream"


def text_ops(lines: list[tuple[float, float, str]], size: int = 12, extra: bytes = b"") -> bytes:
    ops = bytearray(extra)
    for x, y, s in lines:
        ops += b"BT /F1 %d Tf %.1f %.1f Td " % (size, x, y) + pdf_string(s) + b" Tj ET\n"
    return bytes(ops)


FONT = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"

PAGE1_LINES = [
    (72, 730, "Discharge summary"),
    (72, 700, f"Patient: {IDENTITY['name']}"),
    (72, 680, f"MRN: {IDENTITY['mrn']}"),
    (72, 660, f"DOB: {IDENTITY['dob']}"),
    (72, 640, f"Phone: {IDENTITY['phone']}"),
    (72, 620, f"Address: {IDENTITY['street']}, San Francisco, CA 94143"),
    (72, 600, f"SSN {IDENTITY['ssn']}"),
    (72, 580, f"Email: {IDENTITY['email']}"),
    (72, 560, "Age: 92"),
    (72, 530, "Total cholesterol 5.6 mmol/L. Hemoglobin 13.2 g/dL."),
    (72, 500, f"Signed: Dr. {IDENTITY['doctor']}"),
]
SCAN_LINES = [
    (72, 700, "Follow-up visit"),
    (72, 670, f"Patient: {IDENTITY['name']}   MRN: {IDENTITY['mrn']}"),
    (72, 640, "Seen on 2021-03-14 for review."),
    (72, 610, f"Ms. {IDENTITY['surname']} agreed to the plan."),
    (72, 580, "Hemoglobin stable."),
]


def scanned_page_image(lines) -> tuple[bytes, int, int]:
    """A page of text drawn by PDFium into pixels: an image with no text layer, as a scan is."""
    import pypdfium2 as pdfium

    src = build({1: b"<< /Type /Catalog /Pages 2 0 R >>",
                 2: b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
                 3: b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
                 4: FONT, 5: stream(text_ops(lines, 14))}, root=1)
    pdf = pdfium.PdfDocument(src)
    bm = pdf[0].render(scale=200 / 72, grayscale=True)
    w, h, st = bm.width, bm.height, bm.stride
    raw = b"".join(bytes(bm.buffer[r * st: r * st + w]) for r in range(h))
    pdf.close()
    return raw, w, h


def letter_pdf() -> bytes:
    """Two pages. Page 1 has a text layer, hidden white text, invisible text, text outside
    the page, a note annotation, a mailto link; the file has bookmarks, document
    metadata, XMP metadata and an opening script. Page 2 is a scanned image."""
    page1 = text_ops(PAGE1_LINES)
    page1 += b"1 g\n" + text_ops([(72, 450, f"Hidden {IDENTITY['hidden']}")]) + b"0 g\n"
    page1 += b"BT 3 Tr /F1 12 Tf 72 430 Td " + pdf_string("Invisible 7654321") + b" Tj ET\n"
    page1 += text_ops([(72, 900, f"Outside {IDENTITY['hidden']}")])
    raw, w, h = scanned_page_image(SCAN_LINES)
    img = zlib.compress(raw)
    xmp = (b'<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?><x:xmpmeta xmlns:x="adobe:ns:meta/">'
           b'<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description '
           b'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:creator>Jane Roe</dc:creator></rdf:Description>'
           b'</rdf:RDF></x:xmpmeta><?xpacket end="w"?>')
    objects = {
        1: b"<< /Type /Catalog /Pages 2 0 R /Outlines 10 0 R /Metadata 13 0 R /OpenAction 14 0 R "
           b"/Names << /JavaScript 17 0 R >> >>",
        2: b"<< /Type /Pages /Kids [3 0 R 6 0 R] /Count 2 >>",
        3: b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> "
           b"/Contents 5 0 R /Annots [15 0 R 16 0 R] >>",
        4: FONT,
        5: stream(page1),
        6: b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /XObject << /Im0 7 0 R >> >> /Contents 8 0 R >>",
        7: b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceGray /BitsPerComponent 8 "
           b"/Filter /FlateDecode /Length %d >>\nstream\n" % (w, h, len(img)) + img + b"\nendstream",
        8: stream(b"q 612 0 0 792 0 0 cm /Im0 Do Q"),
        9: b"<< /Title " + pdf_string(f"Chart of {IDENTITY['name']}") + b" /Author " + pdf_string(IDENTITY["doctor"]) + b" >>",
        10: b"<< /Type /Outlines /First 11 0 R /Last 11 0 R /Count 1 >>",
        11: b"<< /Title " + pdf_string(f"{IDENTITY['name']} admission") + b" /Parent 10 0 R /Dest [3 0 R /Fit] >>",
        13: stream(xmp, b"/Type /Metadata /Subtype /XML "),
        14: b"<< /S /JavaScript /JS (app.alert\\('hello'\\);) >>",
        15: b"<< /Type /Annot /Subtype /Text /Rect [500 700 520 720] /Contents " + pdf_string(f"Call {IDENTITY['name']}") + b" >>",
        16: b"<< /Type /Annot /Subtype /Link /Rect [72 575 300 595] /Border [0 0 0] /A << /S /URI /URI "
            + pdf_string(f"mailto:{IDENTITY['email']}") + b" >> >>",
        17: b"<< /Names [(init) 14 0 R] >>",
    }
    return build(objects, root=1, info=9)


def attachment_pdf() -> bytes:
    """A document-level attachment (an EmbeddedFiles entry)."""
    data = b"invented attachment for a test\n"
    return build({
        1: b"<< /Type /Catalog /Pages 2 0 R /Names << /EmbeddedFiles 6 0 R >> >>",
        2: b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        3: b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        4: FONT, 5: stream(text_ops([(72, 700, "Cover page")])),
        6: b"<< /Names [(notes.txt) 7 0 R] >>",
        7: b"<< /Type /Filespec /F (notes.txt) /EF << /F 8 0 R >> >>",
        8: stream(data, b"/Type /EmbeddedFile "),
    }, root=1)


def file_attachment_annotation_pdf() -> bytes:
    """A FileAttachment annotation carrying its own embedded file."""
    data = b"invented attachment for a test\n"
    return build({
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        3: b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> "
           b"/Contents 5 0 R /Annots [6 0 R] >>",
        4: FONT, 5: stream(text_ops([(72, 700, "Cover page")])),
        6: b"<< /Type /Annot /Subtype /FileAttachment /Rect [72 600 92 620] /FS 7 0 R /Contents (attached) >>",
        7: b"<< /Type /Filespec /F (scan.txt) /EF << /F 8 0 R >> >>",
        8: stream(data, b"/Type /EmbeddedFile "),
    }, root=1)


def clean_pdf() -> bytes:
    """No identifiers and no images."""
    return build({
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        3: b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        4: FONT,
        5: stream(text_ops([(72, 700, "Quarterly reagent inventory"), (72, 680, "Pipette tips: twelve boxes."),
                            (72, 660, "Buffer stock is low; order more.")])),
    }, root=1)


def unlabelled_pdf() -> bytes:
    """A name with no label, title or salutation: found only when the person lists it."""
    return build({
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        3: b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        4: FONT,
        5: stream(text_ops([(72, 700, "Reading group minutes"),
                            (72, 680, f"{IDENTITY['hidden']} joined the reading group."),
                            (72, 660, "Hemoglobin values were stable.")])),
    }, root=1)


# A 5 by 7 dot font for the characters of an invented Social Security number.
DOT_FONT = {
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    " ": ["00000"] * 7,
}


def dot_text_ops(text: str, x: float, y: float, cell: float = 3.0, dot: float = 2.0) -> bytes:
    """Text drawn as separate filled squares, a dot a cell: no text layer, no image, and
    the pinned OCR reads none of it."""
    ops = bytearray(b"0 g\n")
    for ch in text:
        for r, bits in enumerate(DOT_FONT[ch]):
            for c, bit in enumerate(bits):
                if bit == "1":
                    ops += b"%.2f %.2f %.2f %.2f re f\n" % (x + c * cell, y + (6 - r) * cell, dot, dot)
        x += 6 * cell
    return bytes(ops)


def vector_text_pdf(hidden_layer: bool = False) -> bytes:
    """An invented SSN drawn only as filled vector squares: the visible page shows it, but
    neither the text layer nor the OCR reads it. With `hidden_layer`, invisible text that
    says something else lies over it, as an OCR program's hidden layer would."""
    ops = dot_text_ops(f"SSN {IDENTITY['ssn']}", 72, 650)
    if hidden_layer:
        ops += b"BT 3 Tr /F1 24 Tf 130 Tz 70 648 Td " + pdf_string("Reference copy only") + b" Tj ET\n"
    return build({
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        3: b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> "
           b"/Contents 5 0 R >>",
        4: FONT, 5: stream(ops),
    }, root=1)


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "letter.pdf").write_bytes(letter_pdf())
    (out / "attachment.pdf").write_bytes(attachment_pdf())
    (out / "file-attachment-annotation.pdf").write_bytes(file_attachment_annotation_pdf())
    (out / "clean.pdf").write_bytes(clean_pdf())
    (out / "not-really.pdf").write_bytes(b"this is not a PDF\n")
    (out / "unlabelled.pdf").write_bytes(unlabelled_pdf())
    (out / "vector-text.pdf").write_bytes(vector_text_pdf())
    (out / "vector-text-hidden-layer.pdf").write_bytes(vector_text_pdf(hidden_layer=True))
    named = out / "folder"
    named.mkdir(exist_ok=True)
    # A file name that is itself an identifier: the script must never print it.
    (named / f"{IDENTITY['name'].replace(' ', '_')}_referral.pdf").write_bytes(letter_pdf())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
