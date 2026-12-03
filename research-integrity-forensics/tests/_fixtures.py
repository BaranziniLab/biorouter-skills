"""Build small spreadsheets and images for the tests. Everything here is invented."""
import os
import random
import zipfile
from xml.sax.saxutils import escape


def col_letter(c):
    s = ""
    while c:
        c, r = divmod(c - 1, 26)
        s = chr(65 + r) + s
    return s


def make_xlsx(path, sheets):
    """sheets: {name: [[cell, ...], ...]}; a str starting with '=' is not used. Numbers given as str are stored as numbers."""
    ct = ['<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>']
    wb = ['<?xml version="1.0"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>']
    rels = ['<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for i, (name, rows) in enumerate(sheets.items(), start=1):
            ct.append(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
            wb.append(f'<sheet name="{escape(name)}" sheetId="{i}" r:id="rId{i}"/>')
            rels.append(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>')
            body = ['<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>']
            for r, row in enumerate(rows, start=1):
                body.append(f'<row r="{r}">')
                for c, v in enumerate(row, start=1):
                    ref = f"{col_letter(c)}{r}"
                    if v is None:
                        continue
                    if isinstance(v, tuple):  # ("num", "1.10")
                        body.append(f'<c r="{ref}"><v>{v[1]}</v></c>')
                    else:
                        body.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(str(v))}</t></is></c>')
                body.append("</row>")
            body.append("</sheetData></worksheet>")
            z.writestr(f"xl/worksheets/sheet{i}.xml", "".join(body))
        ct.append("</Types>")
        wb.append("</sheets></workbook>")
        rels.append("</Relationships>")
        z.writestr("[Content_Types].xml", "".join(ct))
        z.writestr("xl/workbook.xml", "".join(wb))
        z.writestr("xl/_rels/workbook.xml.rels", "".join(rels))


def n(text):
    return ("num", text)


def random_sheet(seed, count=200, decimals=2, width=4):
    rng = random.Random(seed)
    rows = []
    vals = [f"{rng.uniform(0, 100):.{decimals}f}" for _ in range(count)]
    for i in range(0, count, width):
        rows.append([n(v) for v in vals[i:i + width]])
    return rows


def texture(seed, size=400):
    """A random textured grey image with plenty of corners. Returns a numpy uint8 array."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    for scale, w in ((8, 1.0), (16, 0.7), (50, 0.5), (100, 0.4)):
        small = rng.random((size // scale + 2, size // scale + 2)).astype(np.float32)
        big = np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((size, size), Image.Resampling.BICUBIC), dtype=np.float32)
        acc += w * big
    acc = (acc - acc.min()) / (acc.max() - acc.min()) * 255
    img = Image.fromarray(acc.astype(np.uint8))
    d = ImageDraw.Draw(img)
    for _ in range(60):
        x, y = rng.integers(0, size, 2)
        r = int(rng.integers(4, 18))
        v = int(rng.integers(0, 255))
        d.ellipse([x, y, x + r, y + int(rng.integers(3, 18))], fill=v)
    img = img.filter(ImageFilter.GaussianBlur(0.8))
    return np.asarray(img, dtype=np.uint8)


def labelled(tex, text="A   Scale bar 20 um", band=80):
    """Texture with a flat white caption band under it holding large text."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    h, w = tex.shape
    canvas = Image.new("L", (w, h + band), 255)
    canvas.paste(Image.fromarray(tex), (0, 0))
    d = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=44)
    d.text((10, h + 14), text, fill=0, font=font)
    return np.asarray(canvas, dtype=np.uint8)


def save_png(arr, path):
    from PIL import Image
    Image.fromarray(arr).save(path)
