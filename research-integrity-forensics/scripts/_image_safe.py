"""Bounded image loading shared by the image scripts. Pillow reads the header first, so a
decompression bomb is refused before any pixel is decoded."""

from __future__ import annotations

import os
import sys

MAX_PIXELS = 50_000_000
MAX_FILE_BYTES = 80 * 1024 * 1024
ALLOWED = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".gif", ".webp"}


class ImageLimit(Exception):
    pass


def need_pillow():
    try:
        from PIL import Image  # type: ignore
        Image.MAX_IMAGE_PIXELS = MAX_PIXELS
        return Image
    except ImportError:
        sys.stderr.write("Pillow and NumPy are required. Run the script with:\n"
                         "  uv run --with pillow --with numpy python3 -I <script> ...\n")
        raise SystemExit(2)


def need_numpy():
    try:
        import numpy as np  # type: ignore
        return np
    except ImportError:
        sys.stderr.write("NumPy is required. Run with: uv run --with pillow --with numpy python3 -I <script> ...\n")
        raise SystemExit(2)


def open_checked(path: str):
    Image = need_pillow()
    ext = os.path.splitext(path)[1].lower()
    if ext not in ALLOWED:
        raise ImageLimit(f"{path}: {ext or 'no extension'} is not an image type this script reads")
    if os.path.getsize(path) > MAX_FILE_BYTES:
        raise ImageLimit(f"{path}: larger than {MAX_FILE_BYTES} bytes")
    img = Image.open(path)
    w, h = img.size
    if w * h > MAX_PIXELS:
        raise ImageLimit(f"{path}: {w}x{h} is more than {MAX_PIXELS} pixels")
    if getattr(img, "n_frames", 1) > 1:
        img.seek(0)
    return img


def load_gray(path: str, max_dim: int = 1024):
    Image = need_pillow()
    np = need_numpy()
    img = open_checked(path).convert("L")
    w, h = img.size
    if max(w, h) > max_dim:
        s = max_dim / max(w, h)
        img = img.resize((max(1, int(w * s)), max(1, int(h * s))), Image.Resampling.LANCZOS)
    return np.asarray(img, dtype=np.uint8)
