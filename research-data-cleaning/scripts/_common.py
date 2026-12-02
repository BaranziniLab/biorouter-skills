"""Shared safe-I/O and profiling helpers for the research-data-cleaning scripts.

Standard library only. The input contract matches the one exploratory-data-analysis
uses: a regular file inside an explicit root, no URLs, no symlinks, no extra hard
links, a size cap and a row cap. Nothing here makes a network call, evaluates a
formula or runs code found in a file.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import sys
from datetime import datetime

DEFAULT_MAX_BYTES = 64 * 1024 * 1024
HARD_MAX_BYTES = 512 * 1024 * 1024
DEFAULT_MAX_ROWS = 500_000
HARD_MAX_ROWS = 5_000_000
MAX_COLUMNS = 2_000
DISTINCT_CAP = 5_000
MISSING_TOKENS = frozenset({"", "na", "n/a", "null", "nan", ".", "none"})
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?)?$")


class CliError(Exception):
    """A usage or safety refusal. The message is safe to print."""


def clean_label(text, limit=60):
    """Make a header or file name safe to print: no control characters, bounded."""
    s = _CONTROL.sub("?", str(text))
    return s if len(s) <= limit else s[: limit - 1] + "~"


def checked_input_file(path, root, max_bytes=DEFAULT_MAX_BYTES, suffixes=None):
    if "://" in path or path.startswith("~"):
        raise CliError("Refused: URLs and ~ paths are not read. Give a local path inside --root.")
    if ".." in path.replace("\\", "/").split("/"):
        raise CliError("Refused: '..' is not allowed in a path.")
    if max_bytes > HARD_MAX_BYTES:
        raise CliError("Refused: --max-bytes is above the %d byte ceiling." % HARD_MAX_BYTES)
    root_real = os.path.realpath(root)
    if not os.path.isdir(root_real):
        raise CliError("Refused: --root is not an existing directory.")
    full = os.path.join(root_real, path) if not os.path.isabs(path) else path
    try:
        info = os.lstat(full)
    except OSError:
        raise CliError("Refused: the input file does not exist or cannot be read.")
    if stat.S_ISLNK(info.st_mode):
        raise CliError("Refused: symbolic links are not read.")
    if not stat.S_ISREG(info.st_mode):
        raise CliError("Refused: the input is not a regular file.")
    if info.st_nlink > 1:
        raise CliError("Refused: the input has more than one hard link.")
    real = os.path.realpath(full)
    if os.path.commonpath([real, root_real]) != root_real:
        raise CliError("Refused: the input is outside --root.")
    if info.st_size > max_bytes:
        raise CliError("Refused: the input is larger than --max-bytes (%d)." % max_bytes)
    if suffixes and os.path.splitext(real)[1].lower() not in suffixes:
        raise CliError("Refused: unsupported extension. Supported: %s." % ", ".join(sorted(suffixes)))
    return real


def bounded_rows(value):
    if value < 1 or value > HARD_MAX_ROWS:
        raise CliError("Refused: --max-rows must be between 1 and %d." % HARD_MAX_ROWS)
    return value


def checked_output_path(path, root):
    """An output path inside --root, with no symlink at the target and no '..' or URL in it."""
    if "://" in path or path.startswith("~") or ".." in path.replace("\\", "/").split("/"):
        raise CliError("Refused: outputs may not be URLs, ~ paths or contain '..'.")
    root_real = os.path.realpath(root)
    if not os.path.isdir(root_real):
        raise CliError("Refused: --root is not an existing directory.")
    full = path if os.path.isabs(path) else os.path.join(root_real, path)
    if os.path.islink(full):
        raise CliError("Refused: the output path is a symbolic link.")
    parent = os.path.realpath(os.path.dirname(full) or ".")
    if os.path.commonpath([parent, root_real]) != root_real:
        raise CliError("Refused: the output path is outside --root.")
    return os.path.join(parent, os.path.basename(full))


def refuse_output_over_raw(out_path, raw_paths):
    """Raw data is never modified: an output may not equal, replace or sit inside a raw input."""
    out_real = os.path.realpath(out_path)
    for raw in raw_paths:
        raw_real = os.path.realpath(raw)
        if out_real == raw_real:
            raise CliError("Refused: the output path is the raw input. Write to a derived path.")
        if os.path.isdir(raw_real) and os.path.commonpath([out_real, raw_real]) == raw_real:
            raise CliError("Refused: the output path is inside the raw data folder.")


def write_new_file(path, text, force=False):
    """Write atomically with private permissions. Refuses to overwrite unless force."""
    if os.path.lexists(path) and not force:
        raise CliError("Refused: %s already exists. Use --force to replace a derived file." % clean_label(os.path.basename(path)))
    directory = os.path.dirname(os.path.abspath(path))
    tmp = os.path.join(directory, ".tmp-%d-%s" % (os.getpid(), hashlib.blake2b(path.encode(), digest_size=4).hexdigest()))
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def emit_json(obj):
    sys.stdout.write(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=True) + "\n")


def parse_number(text):
    """Return int or float for a plain decimal string, else None. No eval, no hex, no inf/nan."""
    s = text.strip()
    if not s or len(s) > 40:
        return None
    if re.fullmatch(r"[+-]?\d+", s):
        return int(s)
    if re.fullmatch(r"[+-]?(\d+\.\d*|\.\d+|\d+)([eE][+-]?\d+)?", s):
        try:
            return float(s)
        except ValueError:
            return None
    return None


def parse_date(text):
    s = text.strip()
    if not _DATE.match(s):
        return None
    try:
        return datetime.fromisoformat(s.replace(" ", "T"))
    except ValueError:
        return None


def is_missing(text, extra_missing=()):
    s = text.strip()
    return s.lower() in MISSING_TOKENS or s in extra_missing


def same_code(text, code):
    """A sentinel code matches as text, or as the same number (-99 equals -99.0)."""
    s = text.strip()
    if s == code:
        return True
    a, b = parse_number(s), parse_number(code)
    return a is not None and b is not None and a == b


UNDECLARED_SENTINEL_NUMBERS = {-9, -99, -999, -9999, 9, 99, 999, 9999, 99999}


class ColumnAcc:
    """Aggregate-only column profile. Holds counts and numeric extremes, never row values."""

    def __init__(self, name, sentinels=()):
        self.name = name
        self.sentinels = tuple(sentinels)
        self.n = 0
        self.missing = 0
        self.sentinel_counts = {c: 0 for c in self.sentinels}
        self.ints = self.floats = self.dates = self.texts = 0
        self.min = self.max = None
        self.total = 0.0
        self.distinct = set()
        self.distinct_capped = False
        self.leading_zero = 0
        self.edge_space = 0
        self.min_len = self.max_len = None

    def add(self, raw):
        self.n += 1
        if raw != raw.strip():
            self.edge_space += 1
        if is_missing(raw):
            self.missing += 1
            return
        for code in self.sentinels:
            if same_code(raw, code):
                self.sentinel_counts[code] += 1
                return
        s = raw.strip()
        length = len(s)
        self.min_len = length if self.min_len is None else min(self.min_len, length)
        self.max_len = length if self.max_len is None else max(self.max_len, length)
        if not self.distinct_capped:
            self.distinct.add(s)
            if len(self.distinct) > DISTINCT_CAP:
                self.distinct_capped = True
                self.distinct = set()
        num = parse_number(s)
        if num is not None:
            if len(s) > 1 and s.isdigit() and s.startswith("0"):
                self.leading_zero += 1
            if isinstance(num, int):
                self.ints += 1
            else:
                self.floats += 1
            self.min = num if self.min is None else min(self.min, num)
            self.max = num if self.max is None else max(self.max, num)
            self.total += num
        elif parse_date(s) is not None:
            self.dates += 1
        else:
            self.texts += 1

    @property
    def usable(self):
        return self.ints + self.floats + self.dates + self.texts

    def inferred_type(self):
        kinds = [k for k, v in (("number", self.ints + self.floats), ("date", self.dates), ("text", self.texts)) if v]
        if not kinds:
            return "empty"
        if len(kinds) > 1:
            return "mixed"
        if kinds[0] == "number":
            return "integer" if self.floats == 0 else "float"
        return kinds[0]

    def report(self):
        out = {
            "name": clean_label(self.name),
            "type": self.inferred_type(),
            "rows": self.n,
            "missing": self.missing,
            "sentinel_counts": {c: v for c, v in self.sentinel_counts.items() if v},
            "usable": self.usable,
            "distinct": None if self.distinct_capped else len(self.distinct),
        }
        if self.ints + self.floats:
            out["numeric_min"] = self.min
            out["numeric_max"] = self.max
            out["numeric_mean"] = round(self.total / (self.ints + self.floats), 6)
        if self.leading_zero:
            out["values_with_leading_zero"] = self.leading_zero
        if self.edge_space:
            out["values_with_edge_whitespace"] = self.edge_space
        if self.min_len is not None and self.min_len != self.max_len:
            out["text_length_range"] = [self.min_len, self.max_len]
        return out

    def issues(self):
        found = []
        name = clean_label(self.name)
        if self.inferred_type() == "mixed":
            found.append(("high", "%s mixes numbers, dates and text (%d number, %d date, %d text values). Check for sentinel or note text in a numeric column." % (name, self.ints + self.floats, self.dates, self.texts)))
        if self.leading_zero:
            found.append(("medium", "%s holds %d numeric-looking values with a leading zero. If it is an identifier, keep it as text so the zeros survive." % (name, self.leading_zero)))
        if self.edge_space:
            found.append(("low", "%s has %d values with leading or trailing spaces." % (name, self.edge_space)))
        declared = {parse_number(c) for c in self.sentinels}
        for label, value in (("minimum", self.min), ("maximum", self.max)):
            if value is not None and value in UNDECLARED_SENTINEL_NUMBERS and value not in declared and self.ints + self.floats > 1:
                found.append(("medium", "%s has a numeric %s of %s, which is a common missing-value code. Confirm it is data, or declare it as a sentinel for this column." % (name, label, value)))
        if self.n and self.missing / self.n > 0.5:
            found.append(("high", "%s is missing in %.0f%% of rows." % (name, 100 * self.missing / self.n)))
        elif self.n and self.missing / self.n > 0.2:
            found.append(("medium", "%s is missing in %.0f%% of rows." % (name, 100 * self.missing / self.n)))
        return found


def parse_sentinel_arg(text):
    """--sentinels 'age=-99|999;sex=9' -> {'age': ['-99','999'], 'sex': ['9']}.

    Every code names its column. A bare list for all columns is refused: -99 can be
    a missing code in one column and a real value in another.
    """
    if not text:
        return {}
    out = {}
    for part in text.split(";"):
        part = part.strip()
        if not part:
            continue
        if "=" not in part:
            raise CliError("Refused: sentinel codes are recoded per column. Write column=code|code, not a global list.")
        col, codes = part.split("=", 1)
        out[col.strip()] = [c.strip() for c in codes.split("|") if c.strip()]
    return out
