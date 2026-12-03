"""A small unit table for the biomedical units that appear in source data and in text.

Each unit maps to (family, factor to the family's base unit). 'nt' belongs to the
nucleotide family and never to mass. Units outside the table are not parsed.
"""

from __future__ import annotations

import re

UNITS: dict[str, tuple[str, float]] = {}


def _add(family: str, table: dict[str, float]):
    for name, f in table.items():
        UNITS[name] = (family, f)


_add("mass", {"kg": 1e3, "g": 1.0, "mg": 1e-3, "ug": 1e-6, "µg": 1e-6, "mcg": 1e-6, "ng": 1e-9, "pg": 1e-12})
_add("mass_per_volume", {"g/L": 1.0, "mg/L": 1e-3, "ug/L": 1e-6, "µg/L": 1e-6, "ng/L": 1e-9,
                         "g/dL": 10.0, "mg/dL": 1e-2, "ug/dL": 1e-5,
                         "mg/mL": 1.0, "ug/mL": 1e-3, "µg/mL": 1e-3, "ng/mL": 1e-6, "pg/mL": 1e-9})
_add("molar", {"M": 1.0, "mM": 1e-3, "uM": 1e-6, "µM": 1e-6, "nM": 1e-9, "pM": 1e-12})
_add("mass_per_body_mass", {"g/kg": 1.0, "mg/kg": 1e-3, "ug/kg": 1e-6, "µg/kg": 1e-6, "ng/kg": 1e-9})
_add("cells_per_volume", {"cells/L": 1.0, "cells/mL": 1e3, "cells/uL": 1e6, "cells/µL": 1e6})
_add("activity", {"IU": 1.0, "mIU": 1e-3, "kIU": 1e3})
_add("activity_per_volume", {"U/L": 1.0, "IU/L": 1.0, "mU/L": 1e-3, "mIU/L": 1e-3, "kU/L": 1e3})
_add("bases", {"nt": 1.0, "bp": 1.0, "kb": 1e3, "kbp": 1e3, "Mb": 1e6, "Mbp": 1e6, "Gb": 1e9})
_add("percent", {"%": 1.0, "percent": 1.0})
_add("fold", {"fold": 1.0, "-fold": 1.0})
_add("volume", {"L": 1.0, "mL": 1e-3, "uL": 1e-6, "µL": 1e-6})
_add("time", {"day": 86400.0, "days": 86400.0, "h": 3600.0, "min": 60.0, "s": 1.0, "ms": 1e-3})

_ORDERED = sorted(UNITS, key=len, reverse=True)
_UNIT_ALT = "|".join(re.escape(u) for u in _ORDERED)
MENTION_RE = re.compile(r"(?<![\w.])(-?\d[\d,]*\.?\d*)\s?(" + _UNIT_ALT + r")(?![\w/])")


def parse_unit(token: str):
    t = token.strip()
    if t in UNITS:
        return UNITS[t]
    return None


def header_unit(header: str):
    """Unit named in a column header: '(mg/dL)', '[mg/dL]', ', mg/dL' or a trailing token."""
    for pat in (r"\(([^()]+)\)", r"\[([^\[\]]+)\]", r",\s*([^,]+)$", r"\s(\S+)$"):
        m = re.search(pat, header.strip())
        if m:
            u = parse_unit(m.group(1))
            if u:
                return m.group(1).strip(), u
    return None
