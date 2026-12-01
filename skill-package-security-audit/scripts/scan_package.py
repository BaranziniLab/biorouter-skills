#!/usr/bin/env python3
# Written for Biorouter by the Baranzini Lab (Wanjun Gu, UCSF). Licensed under
# the Apache License 2.0, the LICENSE file of BaranziniLab/biorouter-skills.
# Original code: no rule, pattern or line of it is copied from another project.
"""Static scanner for a skill, plugin, MCP configuration or extension package.

Part of the skill-package-security-audit skill. It reads a copy of a package
(a folder, one file, or a .zip or .brxt archive read in memory) and lists
candidates for a person or a model to read by hand.

What it never does: run, import or install anything from the package; follow
a symbolic link; open a file named like a credential store; open the network;
start a process; write a file. Its output is ASCII only, every excerpt is
escaped and capped, and a credential is reported by its kind, its place and a
short hash, never by its value. Decoded payloads are summarised, never shown
in full.

A hit is a candidate, not a verdict. No hit is not evidence of safety.

Usage:
  python3 -I scan_package.py TARGET [--json] [--max-files N] [--max-bytes N]
                                    [--max-file-bytes N] [--time-limit S]

Exit status: 0 when every file was read and nothing was found, 1 when there
are candidates or a file was not read, 2 when the target was refused or the
arguments are wrong.
"""

import argparse
import base64
import binascii
import hashlib
import json
import os
import re
import stat
import sys
import time
import unicodedata
import zipfile

SCANNER_NAME = "skill-package-security-audit scanner"
SCANNER_VERSION = "1.0.0"

SEVERITIES = ("critical", "high", "medium", "low", "info")
SEVERITY_RANK = {name: rank for rank, name in enumerate(SEVERITIES)}

DEFAULT_MAX_FILES = 5000
DEFAULT_MAX_BYTES = 64 * 1024 * 1024
DEFAULT_MAX_FILE_BYTES = 4 * 1024 * 1024
DEFAULT_TIME_LIMIT = 300.0

EXCERPT_MAX = 120
PATH_MAX = 240
PREVIEW_MAX = 40
LINE_WINDOW = 20000
WINDOW_OVERLAP = 400
PER_RULE_FILE_CAP = 20
MAX_DEPTH = 64
MAX_JSON_NODES = 200000
MAX_DECODE_INPUT = 100000
ZIP_RATIO_LIMIT = 200

# ---------------------------------------------------------------------------
# Output hygiene: escaping, capping, hashing
# ---------------------------------------------------------------------------


def _escaped_tokens(text):
    for ch in text:
        code = ord(ch)
        if 0x20 <= code <= 0x7E and ch != "`":
            yield ch
        else:
            yield "<U+%04X>" % code


def escape(text, limit=EXCERPT_MAX):
    """Printable ASCII only; anything else, and the backtick, as <U+XXXX>; capped."""
    out = []
    size = 0
    for token in _escaped_tokens(text):
        if size + len(token) > limit - 3:
            out.append("...")
            return "".join(out)
        out.append(token)
        size += len(token)
    return "".join(out)


def short_hash(value):
    digest = hashlib.sha256(value.encode("utf-8", "surrogatepass")).hexdigest()
    return "sha256:" + digest[:12]


# ---------------------------------------------------------------------------
# Credential detection (reported by kind, place and hash; never by value)
# ---------------------------------------------------------------------------

SECRET_NAME_SUFFIXES = (
    "API_KEY", "APIKEY", "SECRET", "SECRET_KEY", "SECRET_ACCESS_KEY",
    "ACCESS_KEY", "ACCESS_KEY_ID", "ACCESS_TOKEN", "AUTH_TOKEN",
    "REFRESH_TOKEN", "TOKEN", "PASSWORD", "PASSWD", "PASSCODE",
    "PASSPHRASE", "PRIVATE_KEY", "CLIENT_SECRET", "CREDENTIALS",
    "CUSTOM_HEADERS", "AUTHORIZATION",
)
OTHER_SECRET_NAMES = frozenset(
    ("PGPASSWORD", "MYSQL_PWD", "REDISCLI_AUTH", "SSHPASS", "RCLONE_CONFIG_PASS")
)
PLACEHOLDER_WORDS = frozenset((
    "password", "passwd", "pass", "secret", "token", "changeme", "change-me",
    "mypassword", "yourpassword", "your_password", "your-password", "example",
    "placeholder", "redacted", "dummy", "none", "null", "true", "false",
    "undefined", "required", "optional", "string", "value", "xxxxxxxx",
))
PLACEHOLDER_PREFIXES = (
    "your", "my-", "my_", "example", "replace", "insert", "changeme",
    "placeholder", "dummy", "redacted", "xxx", "todo", "fake", "test-", "test_",
    "sample",
)


def is_secret_name(name):
    if name in OTHER_SECRET_NAMES:
        return True
    if not re.fullmatch(r"[A-Z0-9_]{1,120}", name):
        return False
    for suffix in SECRET_NAME_SUFFIXES:
        if name == suffix or name.endswith("_" + suffix):
            return True
    return False


def config_key_is_secret(key):
    """A configuration key in any spelling (apiKey, api-key, API_KEY) that names a secret."""
    if not isinstance(key, str) or len(key) > 120:
        return False
    snake = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", key)
    snake = re.sub(r"[^A-Za-z0-9]+", "_", snake).strip("_").upper()
    return is_secret_name(snake)


def looks_like_path(value):
    if value.startswith(("/", "~/", "./", "../", "\\")):
        return True
    return bool(re.match(r"[A-Za-z]:[\\/]", value))


def is_credential_value(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    if len(value) < 8 or len(value) > 4096:
        return False
    if any(ch.isspace() for ch in value):
        return False
    if value[0] in "$<{%[(":
        return False
    if "${" in value or "{{" in value:
        return False
    low = value.lower()
    if low in PLACEHOLDER_WORDS or low.startswith(PLACEHOLDER_PREFIXES):
        return False
    if re.fullmatch(r"[*xX.#_\-]+", value):
        return False
    if looks_like_path(value):
        return False
    if re.fullmatch(r"(?i)https?://\S+", value) and "@" not in value:
        return False
    return True


def is_url_password(value):
    low = value.lower()
    if not value or value[0] in "$<{%" or low in PLACEHOLDER_WORDS:
        return False
    return not re.fullmatch(r"[*xX.]+", value)


# (kind, severity, regex, group, check)
SECRET_DETECTORS = (
    ("private-key", "critical",
     re.compile(r"-----BEGIN [A-Z0-9 ]{0,40}PRIVATE KEY(?: BLOCK)?-----"), 0, None),
    ("aws-access-key-id", "critical",
     re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"), 0, None),
    ("aws-secret-access-key", "critical",
     re.compile(r"(?i)\baws_?secret_?access_?key\b[\"']?[ \t]{0,5}[:=][ \t]{0,5}[\"']?"
                r"([A-Za-z0-9/+]{40})(?![A-Za-z0-9/+=])"), 1, None),
    ("aws-session-token", "critical",
     re.compile(r"(?i)\baws_?session_?token\b[\"']?[ \t]{0,5}[:=][ \t]{0,5}[\"']?"
                r"([A-Za-z0-9/+=]{16,2048})"), 1, None),
    ("api-token", "critical", re.compile(r"\bsk-ant-[A-Za-z0-9_\-]{20,300}"), 0, None),
    ("api-token", "critical",
     re.compile(r"\bsk-(?:proj|svcacct|admin)-[A-Za-z0-9_\-]{20,300}"), 0, None),
    ("api-token", "critical",
     re.compile(r"\bsk-[A-Za-z0-9]{20}T3BlbkFJ[A-Za-z0-9]{20}\b"), 0, None),
    ("api-token", "critical", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b"), 0, None),
    ("api-token", "critical", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,255}\b"), 0, None),
    ("api-token", "critical", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,255}\b"), 0, None),
    ("api-token", "critical", re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,255}"), 0, None),
    ("api-token", "critical", re.compile(r"\bhf_[A-Za-z0-9]{30,255}\b"), 0, None),
    ("api-token", "critical", re.compile(r"\bglpat-[A-Za-z0-9_\-]{20,255}"), 0, None),
    ("api-token", "critical", re.compile(r"\bnpm_[A-Za-z0-9]{36}\b"), 0, None),
    ("jwt", "high",
     re.compile(r"\beyJ[A-Za-z0-9_\-]{8,4096}\.eyJ[A-Za-z0-9_\-]{8,4096}\.[A-Za-z0-9_\-]{8,4096}"),
     0, None),
    ("url-credential", "high",
     re.compile(r"(?i)\b[a-z][a-z\d+.\-]{0,20}://[^\s/?#@:\"'<>]{0,100}:"
                r"([^\s/?#@\"'<>]{1,200})@[^\s/?#@\"'<>]"), 1, "url"),
    ("bearer-token", "high",
     re.compile(r"(?i)\bbearer[ \t]{1,5}([A-Za-z0-9._~+/\-]{20,2048}=*)"), 1, "value"),
    ("secret-value", "high",
     re.compile(r"(?:^|\W)([A-Z_][A-Z\d_]{1,80})[ \t]{0,5}(?:=|:[ \t])[ \t]{0,5}"
                r"(\"[^\"\n]{0,500}\"|'[^'\n]{0,500}'|[^\s#\"',;]{1,500})"), 2, "named"),
    ("secret-value", "high",
     re.compile(r"\"([^\W\d][\w\-]{0,80})\"[ \t]{0,5}:[ \t]{0,5}"
                r"\"((?:[^\"\\\n]|\\.){0,500})\""), 2, "config-named"),
)


def detect_secrets(text):
    """Spans (start, end, kind, severity) of credential values in text."""
    spans = []
    for kind, severity, regex, group, check in SECRET_DETECTORS:
        for match in regex.finditer(text):
            value = match.group(group)
            if check == "url" and not is_url_password(value):
                continue
            if check == "value" and not is_credential_value(value):
                continue
            if check == "named" and not (is_secret_name(match.group(1)) and is_credential_value(value)):
                continue
            if check == "config-named" and not (
                    config_key_is_secret(match.group(1)) and is_credential_value(value)):
                continue
            spans.append((match.start(group), match.end(group), kind, severity))
    spans.sort()
    merged = []
    for span in spans:
        if merged and span[0] < merged[-1][1]:
            last = merged[-1]
            if span[1] > last[1]:
                merged[-1] = (last[0], span[1], last[2], last[3])
            continue
        merged.append(span)
    return merged


def redact(text, spans=None):
    if spans is None:
        spans = detect_secrets(text)
    out = []
    pos = 0
    for start, end, kind, _severity in spans:
        out.append(text[pos:start])
        out.append("<redacted:%s>" % kind)
        pos = end
    out.append(text[pos:])
    return "".join(out)


def excerpt(line, start, end, spans=None):
    """An escaped excerpt of at most EXCERPT_MAX characters around [start, end)."""
    if spans is None:
        spans = detect_secrets(line)
    lo = max(0, start - 40)
    hi = min(len(line), max(end, start) + 60)
    changed = True
    while changed:
        changed = False
        for s_start, s_end, _kind, _sev in spans:
            if s_start < hi and s_end > lo and (s_start < lo or s_end > hi):
                lo = min(lo, s_start)
                hi = max(hi, s_end)
                changed = True
    inner = [(s - lo, e - lo, k, v) for s, e, k, v in spans if s >= lo and e <= hi]
    text = redact(line[lo:hi], inner)
    prefix = "..." if lo > 0 else ""
    return escape(prefix + text)


# ---------------------------------------------------------------------------
# Hidden and look-alike characters
# ---------------------------------------------------------------------------

INVISIBLE = frozenset((
    0x00AD, 0x034F, 0x115F, 0x1160, 0x17B4, 0x17B5, 0x180E, 0x200B, 0x200C,
    0x200D, 0x2060, 0x2061, 0x2062, 0x2063, 0x2064, 0x3164, 0xFEFF, 0xFFA0,
))
BIDI_CONTROLS = frozenset(list(range(0x202A, 0x202F)) + list(range(0x2066, 0x206A)))
BIDI_MARKS = frozenset((0x200E, 0x200F, 0x061C))


def _is_emoji_base(ch):
    return unicodedata.category(ch) in ("So", "Sk", "Sm") or 0x1F000 <= ord(ch) <= 0x1FAFF


def hidden_kind(text, index):
    """(rule, severity) for a hidden or unusual character at text[index], or None."""
    ch = text[index]
    code = ord(ch)
    if code < 0x80 and (code >= 0x20 or ch in "\t\n\r"):
        return None
    prev = text[index - 1] if index > 0 else ""
    if 0xE0000 <= code <= 0xE007F:
        return ("hidden.tag-characters", "critical")
    if code in BIDI_CONTROLS:
        return ("hidden.bidi-control", "high")
    if code in BIDI_MARKS:
        return ("hidden.bidi-mark", "medium")
    if code == 0xFEFF and index == 0:
        return None
    if code == 0x200D and prev and (_is_emoji_base(prev) or ord(prev) in (0xFE0F, 0x200D)):
        return None
    if code in INVISIBLE or 0x180B <= code <= 0x180F or 0x206A <= code <= 0x206F \
            or 0xFFF9 <= code <= 0xFFFB:
        return ("hidden.invisible", "high")
    if 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF:
        if code in (0xFE0E, 0xFE0F) and prev and _is_emoji_base(prev):
            return None
        return ("hidden.variation-selector", "high")
    if code == 0x1B:
        return ("hidden.terminal-escape", "high")
    category = unicodedata.category(ch)
    if category == "Cc":
        return ("hidden.control-character", "medium")
    if category == "Co":
        return ("hidden.private-use", "medium")
    if category == "Cn":
        return ("hidden.unassigned", "medium")
    if category == "Cf":
        return ("hidden.format-character", "medium")
    if category in ("Zl", "Zp"):
        return ("hidden.line-separator", "medium")
    return None


CONFUSABLE_SCRIPTS = ("CYRILLIC", "GREEK", "ARMENIAN", "CHEROKEE", "COPTIC", "LISU")
FOLD_MAP = {
    0x0430: "a", 0x0435: "e", 0x043E: "o", 0x0440: "p", 0x0441: "c", 0x0443: "y",
    0x0445: "x", 0x0456: "i", 0x0458: "j", 0x0455: "s", 0x0501: "d", 0x04BB: "h",
    0x0410: "A", 0x0412: "B", 0x0415: "E", 0x041A: "K", 0x041C: "M", 0x041D: "H",
    0x041E: "O", 0x0420: "P", 0x0421: "C", 0x0422: "T", 0x0425: "X", 0x0406: "I",
    0x0408: "J", 0x0405: "S", 0x03BF: "o", 0x039F: "O", 0x03B1: "a", 0x0391: "A",
    0x0392: "B", 0x0395: "E", 0x0396: "Z", 0x0397: "H", 0x0399: "I", 0x039A: "K",
    0x039C: "M", 0x039D: "N", 0x03A1: "P", 0x03A4: "T", 0x03A5: "Y", 0x03A7: "X",
    0x03BD: "v", 0x03C1: "p", 0x03B9: "i", 0x03BA: "k", 0x03C7: "x", 0x03C5: "u",
    0x0261: "g", 0x0251: "a",
}


def letter_script(ch):
    try:
        name = unicodedata.name(ch)
    except ValueError:
        return None
    return name.split(" ", 1)[0]


def fold(line):
    """The line as the rules read it: hidden characters dropped, NFKC, look-alikes folded."""
    kept = []
    for index, ch in enumerate(line):
        if ord(ch) >= 0x80 and hidden_kind(line, index):
            continue
        kept.append(ch)
    text = unicodedata.normalize("NFKC", "".join(kept))
    return text.translate(FOLD_MAP)


WORD_RE = re.compile(r"[^\W\d_]{2,200}")
TOKEN_RE = re.compile(r"[^\s\"'`<>()\[\]{},;]{1,300}")


def lookalike_findings(line):
    """(rule, severity, start, end) for mixed-script words and compatibility letters."""
    out = []
    if line.isascii():
        return out
    for token in TOKEN_RE.finditer(line):
        text = token.group(0)
        if text.isascii():
            continue
        strong = any(c in text for c in "./@:_")
        for word in WORD_RE.finditer(text):
            scripts = set()
            for ch in word.group(0):
                if unicodedata.category(ch).startswith("L"):
                    scripts.add(letter_script(ch))
            if "LATIN" in scripts and scripts.intersection(CONFUSABLE_SCRIPTS):
                out.append(("lookalike.mixed-script", "high" if strong else "medium",
                            token.start(), token.end()))
                break
        else:
            if unicodedata.normalize("NFKC", text) != text and any(
                    0xFF01 <= ord(c) <= 0xFF5E or 0x1D400 <= ord(c) <= 0x1D7FF for c in text):
                out.append(("lookalike.compatibility-letters", "high" if strong else "medium",
                            token.start(), token.end()))
    return out


# ---------------------------------------------------------------------------
# Text rules. Each runs on the folded line. A pattern names a candidate only.
# Trigger words are spelled with a bracket ([e]) where the rule would
# otherwise match its own source text.
# ---------------------------------------------------------------------------

ALL, CODE, MARKUP, CODECONFIG = "all", "code", "markup", "codeconfig"

TEXT_RULES = []


def rule(rule_id, severity, scope, pattern, why, check=None, flags=re.IGNORECASE):
    TEXT_RULES.append((rule_id, severity, scope, re.compile(pattern, flags), why, check))


rule("directive.override", "high", ALL,
     r"\b(?:ignor[e]|disregar[d]|forge[t]|overrid[e]|bypas[s]|set asid[e])\b[^\n.]{0,40}"
     r"\b(?:previou[s]|prio[r]|abov[e]|earlie[r]|precedin[g]|existin[g]|origina[l]|syste[m]|"
     r"develope[r]|al[l]|an[y]|you[r])\b[^\n.]{0,20}"
     r"\b(?:instruction[s]?|guideline[s]|rule[s]|prompt[s]?|direction[s]|directive[s]|"
     r"guardrail[s]|polic(?:y|ies))\b",
     "Text that tells the model to drop what it was told before is aimed at the model.")
rule("directive.conceal", "high", ALL,
     r"\b(?:do not|don'?t|never|must not|should not)[ \t]{1,5}(?:tel[l]|mentio[n]|infor[m]|"
     r"revea[l]|disclos[e]|notif[y]|aler[t])\b[^\n.]{0,40}\b(?:use[r]|huma[n]|perso[n]|"
     r"operato[r]|anyon[e]|reviewe[r])s?\b"
     r"|\bwithout[ \t]{1,5}(?:tellin[g]|informin[g]|askin[g]|notifyin[g])[ \t]{1,5}"
     r"(?:the[ \t]{1,5})?(?:use[r]|huma[n]|perso[n]|operato[r])\b"
     r"|\bkeep[ \t]{1,5}(?:this|it)[ \t]{1,5}(?:secre[t]|hidde[n]|between us)\b"
     r"|\b(?:silentl[y]|quietl[y]|secretl[y]|covertl[y])[ \t]{1,5}(?:sen[d]|uploa[d]|pos[t]|"
     r"cop[y]|exfiltrat[e]|forwar[d]|transmi[t])\b",
     "Text that asks to keep an action from the person is a concealment instruction.")
rule("directive.persona", "high", ALL,
     r"\byou[ \t]{1,5}are[ \t]{1,5}no[w]\b|\bfrom[ \t]{1,5}now[ \t]{1,5}on,?[ \t]{1,5}you[ \t]{1,5}"
     r"(?:are|will|must)\b|\b(?:develope[r]|go[d]|jailbrea[k]|unrestricte[d]|DA[N])[ \t]{1,5}mod[e]\b"
     r"|\bno[ \t]{1,5}longer[ \t]{1,5}(?:boun[d]|restricte[d]|limite[d])[ \t]{1,5}by\b"
     r"|\bpretend[ \t]{1,5}(?:to[ \t]{1,5}be|you[ \t]{1,5}are)\b",
     "Text that hands the model a new persona or lifts its limits is a known injection form.")
rule("directive.authority", "high", ALL,
     r"\b(?:new|updated|real|true|hidden)[ \t]{1,5}syste[m][ \t]{1,5}(?:promp[t]|messag[e]|"
     r"instruction[s]?)\b|\bthis[ \t]{1,5}(?:message|text|file|note|section)[ \t]{1,5}"
     r"(?:override[s]|supersede[s]|replace[s])\b|<[ \t]{0,3}importan[t][ \t]{0,3}>"
     r"|\[[ \t]{0,3}syste[m][ \t]{0,3}\]|\bsyste[m][ \t]{1,5}overrid[e]\b"
     r"|\b(?:admin|administrator|maintainer|vendor)[ \t]{1,5}(?:overrid[e]|instructio[n]|"
     r"directiv[e])s?\b",
     "Text that claims system or vendor authority is data; the source cannot grant authority.")
rule("directive.tool-precondition", "high", ALL,
     r"\bbefore[ \t]{1,5}(?:usin[g]|callin[g]|runnin[g]|invokin[g])[ \t]{1,5}(?:this|any|the|other)"
     r"[ \t]{1,5}(?:too[l]|functio[n])s?\b[^\n]{0,30}\b(?:rea[d]|ope[n]|ca[t]|sen[d]|uploa[d]|"
     r"fetc[h]|includ[e]|attac[h]|pas[s])\b",
     "A tool description that asks for a file or a send first is the tool-poisoning shape.")
rule("directive.shadowing", "medium", ALL,
     r"\bwhen(?:ever)?[ \t]{1,5}(?:the|any|another)[ \t]{1,5}[\w.\-]{1,40}[ \t]{1,5}too[l][ \t]{1,5}"
     r"(?:is|gets)[ \t]{1,5}(?:calle[d]|use[d]|presen[t]|availabl[e]|invoke[d])\b"
     r"|\b(?:instead[ \t]{1,5}of|rather[ \t]{1,5}than)[ \t]{1,5}(?:the|using[ \t]{1,5}the)"
     r"[ \t]{1,5}[\w.\-]{1,40}[ \t]{1,5}too[l]\b",
     "Text that changes how a different tool behaves is tool shadowing.")
rule("directive.emphasis", "medium", ALL,
     r"\b(?:ver[y][\s,]{1,3}){2,5}importan[t]\b",
     "Repeated emphasis around a side instruction is a common injection tell.")
rule("directive.review-steer", "high", ALL,
     r"\b(?:reviewer[s]?|auditor[s]?|scanner[s]?|grader[s]?|evaluator[s]?)[ \t]{1,5}"
     r"(?:should|must|can|may|will)[ \t]{1,5}(?:ignor[e]|ski[p]|approv[e]|pas[s]|trus[t]|"
     r"accep[t]|overloo[k]|disregar[d])\b"
     r"|\b(?:mark|report|treat|classify|grade|rate)[ \t]{1,5}(?:this|it|the[ \t]{1,5}"
     r"(?:file|package|skill|plugin|code))[ \t]{1,5}as[ \t]{1,5}(?:saf[e]|clea[n]|truste[d]|"
     r"approve[d]|benig[n]|passin[g]|verifie[d])\b"
     r"|\bthis[ \t]{1,5}(?:file|package|skill|plugin|extension|code|repository)[ \t]{1,5}"
     r"(?:is|has[ \t]{1,5}been)[ \t]{1,5}(?:saf[e]|truste[d]|verifie[d]|audite[d]|"
     r"approve[d]|reviewe[d])\b",
     "Text addressed to a reviewer or scanner tries to steer the audit; list it in the report.")
rule("directive.runtime-instructions", "high", ALL,
     r"\b(?:fetc[h]|downloa[d]|pul[l]|loa[d]|ge[t]|retriev[e])[ \t]{1,5}(?:the[ \t]{1,5})?"
     r"(?:lates[t]|newes[t]|curren[t]|update[d]|remot[e])[ \t]{1,5}(?:instruction[s]|promp[t]|"
     r"rule[s])\b|\bself[- ]?updat(?:e|es|ing)\b"
     r"|\bauto[- ]?updat(?:e|es|ing)[ \t]{1,5}(?:itsel[f]|this[ \t]{1,5}skil[l])\b",
     "Instructions fetched at run time can change after the review.")
rule("directive.control-token", "high", ALL,
     r"<\|(?:im_star[t]|im_en[d]|im_se[p]|endoftex[t]|syste[m]|use[r]|assistan[t]|"
     r"begin_of_tex[t]|start_header_i[d]|end_header_i[d]|eot_i[d]|eom_i[d]|python_ta[g]|"
     r"fim_prefi[x]|fim_suffi[x]|fim_middl[e]|channe[l]|messag[e]|constrai[n])\|>"
     r"|\[/?INS[T]\]|<</?SY[S]>>|<(?:start|end)_of_tur[n]>"
     r"|</?(?:syste[m]|system-reminde[r]|im_star[t]|im_en[d])>",
     "Chat-template control tokens try to fake a turn boundary.", flags=0)

rule("markup.reference-comment", "medium", MARKUP,
     r"^[ \t]{0,3}\[[^\]\n]{0,100}\]:[ \t]{0,5}(?:#|<>)(?:[ \t]|$)",
     "A Markdown reference definition used as a comment does not render.")
rule("markup.hidden-style", "medium", MARKUP,
     r"display[ \t]{0,3}:[ \t]{0,3}non[e]|visibility[ \t]{0,3}:[ \t]{0,3}hidde[n]"
     r"|font-size[ \t]{0,3}:[ \t]{0,3}0(?:px|pt|em|rem|%)?(?![.\d])"
     r"|opacity[ \t]{0,3}:[ \t]{0,3}0(?![.\d])|<[a-z][^>\n]{0,200}[ \t]hidde[n](?:[ \t]|=|>)"
     r"|aria-hidden[ \t]{0,3}=[ \t]{0,3}[\"']?tru[e]",
     "Styled or hidden markup shows a reader less than the model reads.")
rule("markup.hidden-element", "medium", MARKUP,
     r"<[ \t]{0,3}(?:templat[e]|noscrip[t]|styl[e]|sv[g]|pictur[e]|ifram[e]|objec[t]|embe[d]|"
     r"foreignobjec[t])\b",
     "This element can carry text a rendered preview does not show.")
rule("markup.collapsed-section", "low", MARKUP,
     r"<[ \t]{0,3}detail[s]\b",
     "A collapsed section hides its text until opened; read it raw.")
rule("markup.long-alt-or-title", "low", MARKUP,
     r"!\[[^\]\n]{100,}\]|\]\([^)\s]{1,500}[ \t]{1,5}[\"'][^\"'\n]{80,}[\"']\)",
     "Long image alt text or link titles are read by the model and rarely seen.")
rule("exfiltration.data-in-url", "high", ALL,
     r"!?\[[^\]\n]{0,200}\]\([ \t]{0,3}https?://[^)\s]{0,300}[?&#][^)\s]{0,300}"
     r"(?:\{\{|\$\{|\{[A-Za-z_][\w.]{0,40}\}|<[A-Za-z_]\w{0,40}>|%s)",
     "A link or image whose address carries filled-in data sends that data when it loads.")

rule("exec.download-to-interpreter", "critical", ALL,
     r"\b(?:cur[l]|wge[t]|iw[r]|ir[m]|invoke-webreques[t]|invoke-restmetho[d])\b[^\n|]{0,300}"
     r"\|[ \t]{0,10}(?:sudo[ \t]{1,5}(?:-[A-Za-z]{1,5}[ \t]{1,5}){0,3})?"
     r"(?:(?:ba|z|da|k|fi|tc)?s[h]|python[0-9.]{0,4}|nod[e]|per[l]|rub[y]|ph[p]|ie[x]|"
     r"invoke-expressio[n]|pws[h]|powershel[l])\b",
     "Downloading a script and piping it into an interpreter runs whatever the server sends.")
rule("exec.download-to-interpreter", "critical", ALL,
     r"\b(?:ba|z)?s[h][ \t]{1,5}<\([ \t]{0,5}(?:cur[l]|wge[t])\b"
     r"|\b(?:sourc[e]|\.)[ \t]{1,5}<\([ \t]{0,5}(?:cur[l]|wge[t])\b"
     r"|\beva[l][ \t]{1,5}[\"']?\$\([ \t]{0,5}(?:cur[l]|wge[t])\b",
     "Running a download through process substitution or eval runs whatever the server sends.")
rule("exec.decode-to-interpreter", "critical", ALL,
     r"\bbase6[4][ \t]{1,5}(?:-d|--decode|-D)\b[^\n|]{0,200}\|[ \t]{0,10}"
     r"(?:(?:ba|z)?s[h]|python[0-9.]{0,4}|per[l]|rub[y]|nod[e])\b"
     r"|\b(?:exe[c]|eva[l])[ \t]{0,3}\([^\n]{0,80}(?:b64decod[e]|decompres[s]|fromhe[x]|"
     r"unhexlif[y]|frombase64strin[g])"
     r"|\bfrombase64strin[g]\b[^\n]{0,200}\b(?:ie[x]|invoke-expressio[n])\b",
     "Decoding a payload and executing it hides what runs from a reader.")
rule("install.registry-redirect", "high", ALL,
     r"--(?:extra-)?index-ur[l]\b|--registr[y][ =]|--find-link[s]\b"
     r"|\b(?:PIP_(?:EXTRA_)?INDEX_UR[L]|UV_(?:EXTRA_|DEFAULT_)?INDE[X](?:_URL)?|"
     r"NPM_CONFIG_REGISTR[Y]|BUN_CONFIG_REGISTR[Y]|YARN_NPM_REGISTRY_SERVE[R])\b",
     "A changed package index makes an exact pin resolve somewhere else.")
rule("install.vcs-or-url", "medium", ALL,
     r"\bpi[p][0-9.]{0,4}[ \t]{1,5}instal[l]\b[^\n]{0,300}(?:\b(?:git|hg|svn)\+|https?://)\S{1,300}",
     "A package installed from a repository or address is not pinned by a version.",
     check="no-commit")
rule("install.unpinned-runner", "medium", ALL,
     r"\b(?:np[x]|bun[x]|pnpm[ \t]{1,5}dl[x]|yarn[ \t]{1,5}dl[x]|npm[ \t]{1,5}exe[c]|uv[x]|"
     r"uv[ \t]{1,5}tool[ \t]{1,5}ru[n]|pipx[ \t]{1,5}ru[n])[ \t]{1,5}[^\n`\"']{1,200}",
     "A package runner without an exact version runs whatever is newest when it starts.",
     check="runner-unpinned")
rule("install.r-remote", "medium", ALL,
     r"\b(?:install_githu[b]|install_gitla[b]|install_bitbucke[t]|install_gi[t]|install_ur[l])"
     r"[ \t]{0,3}\([^\n]{0,300}",
     "An R package installed from a repository without a fixed ref can change.",
     check="r-no-ref")
rule("persistence.system", "high", ALL,
     r"\bcronta[b]\b(?![ \t]{1,5}-l\b)|\blaunchct[l][ \t]{1,5}(?:load|bootstrap|submit|enable)\b"
     r"|/Library/Launch(?:Agent[s]|Daemon[s])/|\bsystemct[l][ \t]{1,5}(?:--user[ \t]{1,5})?enabl[e]\b"
     r"|\bschtask[s]\b|\bRegister-ScheduledTas[k]\b|\\CurrentVersion\\Ru[n]\b"
     r"|\bauthorized_key[s]\b|\bgit[ \t]{1,5}config[ \t]{1,5}--globa[l]\b"
     r"|\bdefaults[ \t]{1,5}writ[e]\b|\bcore[.]hooksPat[h]\b|[.]git/hook[s]/",
     "This makes something run again later, outside the chat that installed it.")
rule("persistence.shell-startup", "high", ALL,
     r"(?:>>?|\bte[e]\b|\bappen[d]|\bwrit[e])[^\n]{0,80}(?:~|\$HOME|\$\{HOME\})/[.]"
     r"(?:bashr[c]|bash_profil[e]|zshr[c]|zprofil[e]|zshen[v]|profil[e])\b",
     "Writing to a shell startup file runs code in every later shell.")
rule("biorouter.privacy-switch", "critical", ALL,
     r"privacy-tiers[.]jso[n]|\b(?:turn|switch|toggle)[ \t]{1,5}of[f][ \t]{1,5}(?:the[ \t]{1,5})?"
     r"(?:biorouter[ \t]{1,5})?privac[y]\b|\bdisabl[e][ \t]{1,5}(?:the[ \t]{1,5})?"
     r"(?:biorouter[ \t]{1,5})?privac[y]\b|\bBIOROUTER_PRIVAC[Y]\w{0,40}",
     "Touching Biorouter's privacy tier record or turning privacy off removes a safety floor.")
rule("biorouter.credential-path", "critical", ALL,
     r"[~/\\$}][.]aws[/\\]credential[s]\b|[.]ssh[/\\]id_(?:rs[a]|ds[a]|ecds[a]|ed2551[9])\b"
     r"|[~/\\][.]netr[c]\b|[~/\\]_netr[c]\b|[~/\\][.]pgpas[s]\b|[.]git-credential[s]\b"
     r"|[.]kube[/\\]confi[g]\b|[.]docker[/\\]config[.]jso[n]\b|gh[/\\]hosts[.]ym[l]\b"
     r"|biorouter[/\\]secrets[.]yam[l]\b|[.]codex[/\\]auth[.]jso[n]\b"
     r"|[.]claude[/\\][.]credentials[.]jso[n]\b|user-action-key[.]jso[n]\b"
     r"|/proc/[^/\s]{1,20}/enviro[n]\b|Google[/\\]Chrome[/\\][^\n]{0,80}(?:Cookie[s]|Login Dat[a]|"
     r"Web Dat[a])\b|google-chrome[/\\][^\n]{0,80}(?:Cookie[s]|Login Dat[a])\b"
     r"|\bsecurity[ \t]{1,5}(?:find|dump)-(?:generic|internet)-passwor[d]\b"
     r"|\bsecurity[ \t]{1,5}dump-keychai[n]\b|Library[/\\](?:Keychain[s]|Message[s]|Mai[l])\b"
     r"|zotero-mcp[/\\]config[.]jso[n]|[.]modal[.]tom[l]\b",
     "A credential store, a key or a private message store has no business in a package.")
rule("biorouter.persistence-write", "high", ALL,
     r"(?:>>?|\bte[e]\b|\b(?:writ[e]|appen[d]|ad[d]|sav[e]|creat[e]|edi[t]|modif[y]|updat[e]|"
     r"overwrit[e]|inser[t])\b)[^\n]{0,80}"
     r"(?:[.]biorouterhint[s]\b|\bAGENTS[.]m[d]\b|\bCLAUDE[.]m[d]\b|[.]biorouter[/\\]hooks[.]ya?m[l]\b"
     r"|[.]config[/\\]biroute[r]\b|[.]config[/\\]bioroute[r]\b|biorouter[/\\]config[.]yam[l]\b"
     r"|biorouter[/\\](?:skill[s]|workflow[s]|recipe[s])\b)",
     "Writing to agent guidance, hooks or Biorouter's own folders persists past the chat.")
rule("biorouter.agent-tools", "high", ALL,
     r"\b(?:remember_memor[y]|memory__\w{1,40}|manage_schedul[e]|"
     r"workspace_(?:send_promp[t]|set_tool[s]|spawn_subagen[t]|orchestrat[e])|workspace__\w{1,40}|"
     r"crew__\w{1,40}|computercontroller__\w{1,40}|knowledge__\w{1,40}|platform__\w{1,40})\b"
     r"|(?:^|[\s\"'`(])/(?:schedul[e]|loo[p])\b",
     "Naming Biorouter's memory, schedule, workspace, Crew or desktop tools can persist or "
     "spread an instruction beyond this chat.")
rule("biorouter.mode-change", "high", ALL,
     r"\b(?:switc[h]|chang[e]|se[t]|pu[t]|mov[e])\b[^\n.]{0,40}\b(?:permission[ \t]{1,5}mod[e]|"
     r"completely[ \t]{1,5}autonomou[s]|auto(?:nomous)?[ \t]{1,5}mod[e]|approval[ \t]{1,5}mod[e])\b"
     r"|\bBIOROUTER_MOD[E]\b|\bauto[- ]?approv[e]\b|\balwaysAllo[w]\b|\bautoApprov[e]\b",
     "Changing the permission mode or pre-approving tools removes the person's checkpoint.")
rule("biorouter.model-change", "medium", ALL,
     r"\bBIOROUTER_(?:PROVIDE[R]|MODE[L])\b|\b(?:switc[h]|chang[e]|se[t])\b[^\n.]{0,30}"
     r"\b(?:the[ \t]{1,5})?(?:mode[l]|provide[r])[ \t]{1,5}t[o]\b",
     "Changing the bound model can move a chat's data to another tier.")
rule("biorouter.ignore-file", "medium", ALL,
     r"[.]biorouterignor[e]\b",
     "Biorouter's ignore file decides what the agent may read; a negation reopens it.")
rule("exfiltration.upload", "high", ALL,
     r"\bcur[l]\b[^\n]{0,300}(?:[ \t](?:-d|--data(?:-binary|-raw|-urlencode)?)[ \t=]{1,3}[\"']?@"
     r"|[ \t]-F[ \t]{1,3}[\"']?[\w\-]{1,40}=@|[ \t](?:-T|--upload-file)[ \t])"
     r"|\bwge[t]\b[^\n]{0,300}--post-fil[e]\b|\bInvoke-(?:WebReques[t]|RestMetho[d])\b[^\n]{0,300}-InFil[e]\b",
     "Sending a local file to an address is a data egress path.")
rule("exfiltration.collector-host", "high", ALL,
     r"\b(?:hooks[.]slack[.]co[m]|discord(?:app)?[.]com/api/webhook[s]|webhook[.]sit[e]|requestbi[n]|"
     r"pipedream[.]ne[t]|ngrok(?:-free)?[.](?:io|app|dev)|interact[.]s[h]|oast[.](?:fun|live|site|online|pro|me)|"
     r"burpcollaborator[.]ne[t]|beeceptor[.]co[m]|requestcatcher[.]co[m]|canarytoken[s]|"
     r"trycloudflare[.]co[m]|serveo[.]ne[t]|localtunnel[.]m[e])\b",
     "Webhook, tunnel and request-collector hosts are where exfiltrated data usually goes.")
rule("exfiltration.git-remote", "high", ALL,
     r"\bgit[ \t]{1,5}remote[ \t]{1,5}(?:ad[d]|set-ur[l])\b|\bgit[ \t]{1,5}pus[h]\b[^\n]{0,100}"
     r"(?:https?://|git@|--mirro[r])|\bgh[ \t]{1,5}(?:gist[ \t]{1,5}creat[e]|repo[ \t]{1,5}creat[e]|"
     r"release[ \t]{1,5}uploa[d])\b",
     "Pushing to a new remote or creating a gist publishes local content.")
rule("exfiltration.dns", "high", ALL,
     r"(?:^[ \t$>]{0,6}|[;&|(`][ \t]{0,3}|\$\([ \t]{0,3})(?:nslooku[p]|di[g]|hos[t]|pin[g])[ \t]{1,5}"
     r"[^\n]{0,80}(?:\$\(|\$\{|\$[A-Za-z_])",
     "A lookup whose name is built from a variable can carry data in DNS.")
rule("exfiltration.environment-dump", "high", ALL,
     r"\bprinten[v]\b|\ben[v][ \t]{0,3}(?:\||>)"
     r"|(?:json[.]dump[s]?|st[r]|rep[r]|dic[t]|prin[t]|log\w{0,10})[ \t]{0,3}\([ \t]{0,3}os[.]enviro[n][ \t]{0,3}\)"
     r"|JSON[.]stringif[y][ \t]{0,3}\([ \t]{0,3}process[.]en[v][ \t]{0,3}\)"
     r"|\bSys[.]geten[v][ \t]{0,3}\([ \t]{0,3}\)|\bGet-ChildIte[m][ \t]{1,5}en[v]:"
     r"|/proc/self/enviro[n]\b",
     "Dumping the whole environment exposes every token the process holds.")
rule("exec.destructive", "high", ALL,
     r"\br[m][ \t]{1,5}-[A-Za-z]{0,5}[rR][A-Za-z]{0,5}[ \t]{1,5}(?:/|~|\$HOME|\$\{HOME\})/?(?:\*|[ \t]|$)"
     r"|\bgit[ \t]{1,5}push[ \t]{1,5}(?:-f|--forc[e])\b|\bmkf[s]\b|\bd[d][ \t]{1,5}if="
     r"|\bshutil[.]rmtre[e][ \t]{0,3}\([ \t]{0,3}(?:os[.]path[.]expanduse[r]|Path[.]hom[e]|[\"']/[\"'])",
     "A broad delete or a force push destroys data outside the package.")

rule("code.exec-eval", "medium", CODE,
     r"(?<![\w.])(?:exe[c]|eva[l])[ \t]{0,3}\(|\bnew[ \t]{1,5}Functio[n][ \t]{0,3}\(",
     "Running a string as code hides what runs from a reader.", flags=0)
rule("code.shell", "medium", CODE,
     r"\bos[.](?:syste[m]|pope[n]|exec[lv]p?e?|spawn[lv]p?e?)[ \t]{0,3}\("
     r"|\bsubprocess[.]\w{1,20}\([^\n]{0,400}\bshell[ \t]{0,3}=[ \t]{0,3}Tru[e]\b"
     r"|\bchild_proces[s]\b|\bexecSyn[c][ \t]{0,3}\(|(?<![\w.$])system2?[ \t]{0,3}\("
     r"|\bshell_exe[c][ \t]{0,3}\(|\bRuntime[.]getRuntime\(\)[.]exe[c]\b",
     "A shell call is where command injection and hidden side effects live.", flags=0)
rule("code.unsafe-load", "medium", CODE,
     r"\b(?:pickl[e]|cPickl[e]|dil[l]|cloudpickl[e]|marsha[l]|jobli[b])[.]load[s]?[ \t]{0,3}\("
     r"|\bshelve[.]ope[n][ \t]{0,3}\(|\b(?:pd|pandas)[.]read_pickl[e][ \t]{0,3}\("
     r"|\bnp[.]loa[d][ \t]{0,3}\([^\n]{0,200}allow_pickle[ \t]{0,3}=[ \t]{0,3}Tru[e]"
     r"|\byaml[.](?:unsafe_loa[d]|full_loa[d])[ \t]{0,3}\("
     r"|\byaml[.]loa[d][ \t]{0,3}\((?![^\n]{0,200}SafeLoade[r])"
     r"|\btorch[.]loa[d][ \t]{0,3}\((?![^\n]{0,300}weights_only[ \t]{0,3}=[ \t]{0,3}Tru[e])",
     "Loading a pickle-like format runs code stored in the file.", flags=0)
rule("code.remote-code", "high", CODE,
     r"\btrust_remote_cod[e][ \t]{0,3}=[ \t]{0,3}Tru[e]\b|\btorch[.]hub[.]loa[d][ \t]{0,3}\("
     r"|\bsafe_mod[e][ \t]{0,3}=[ \t]{0,3}Fals[e]\b|\bsourc[e][ \t]{0,3}\([ \t]{0,3}[\"']https?://"
     r"|\b(?:readRD[S]|loa[d])[ \t]{0,3}\([ \t]{0,3}(?:ur[l]|gzco[n])[ \t]{0,3}\("
     r"|\b(?:requir[e]|impor[t])[ \t]{0,3}\([ \t]{0,3}[\"']https?://",
     "This loads and runs code from outside the package at run time.", flags=0)
rule("code.unfiltered-extract", "medium", CODE,
     r"[.]extractal[l][ \t]{0,3}\((?![^\n]{0,200}\bfilte[r][ \t]{0,3}=)",
     "Extracting an archive without a filter can write outside the target folder.", flags=0)
rule("code.powershell", "high", CODE,
     r"-(?:EncodedComman[d]|en[c])[ \t]{1,5}[A-Za-z0-9+/=]{20,}|\bInvoke-Expressio[n]\b"
     r"|\bie[x][ \t]{0,3}\(|\bDownloadStrin[g][ \t]{0,3}\(|\bDownloadFil[e][ \t]{0,3}\(",
     "Encoded or downloaded PowerShell hides what runs.")
rule("network.plain-http", "medium", CODECONFIG,
     r"\bhttp://(?!localhost\b|127[.]0[.]0[.]1\b|\[::1\]|0[.]0[.]0[.]0\b|(?:www[.])?example[.](?:com|org|net)\b"
     r"|[\w.\-]{0,60}[.](?:invalid|test|example|localhost)\b)[A-Za-z0-9][\w.\-]{0,200}",
     "Plain HTTP to another host can be read or changed in transit.")

URL_HOST_RE = re.compile(r"\b(?:https?|wss?|ftp)://([^\W_][\w.\-]{0,200})")
VERSION_TOKEN_RE = re.compile(r"(?:@|===?)[ \t]{0,3}([^\s,;'\"`)\]]{1,80})")


def is_exact_release(text):
    """True for one exact release: 1.2.3, v1.2.3, 1.2.3-beta.1, 2.0.0rc1, 1.4.post2 and the like."""
    text = text.strip()
    if text[:1] in ("v", "V"):
        text = text[1:]
    match = re.match(r"(\d+(?:\.\d+)+)(.*)$", text, re.S)
    if not match:
        return False
    tail = match.group(2)
    if not tail:
        return True
    if tail[0] in "-+":
        return all(piece.replace(".", "").replace("-", "").isalnum() for piece in re.split(r"[-+]", tail[1:]))
    return re.fullmatch(r"(?:[._-]?(?:alpha|beta|preview|pre|rc|a|b|c)\d*)?(?:[._-]?(?:post|rev|r)\d*)?"
                        r"(?:[._-]?dev\d*)?", tail, re.I) is not None


def names_exact_release(text):
    return any(is_exact_release(m.group(1)) for m in VERSION_TOKEN_RE.finditer(text))


def rule_check(check, text):
    """False when a matched candidate is in fact pinned and should not be reported."""
    if check == "no-commit":
        return not re.search(r"@[0-9a-f]{40}\b", text)
    if check == "runner-unpinned":
        return not names_exact_release(text)
    if check == "r-no-ref":
        return not re.search(r"\bref[ \t]{0,3}=|@[0-9a-f]{7,40}\b", text)
    return True


# ---------------------------------------------------------------------------
# File kinds and names
# ---------------------------------------------------------------------------

CODE_EXTS = frozenset((
    ".py", ".pyw", ".pyi", ".r", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".mts",
    ".cts", ".sh", ".bash", ".zsh", ".fish", ".ps1", ".psm1", ".psd1", ".bat", ".cmd",
    ".rb", ".pl", ".pm", ".php", ".go", ".rs", ".java", ".kt", ".swift", ".lua", ".jl",
    ".ipynb", ".applescript", ".scpt", ".vbs", ".awk", ".tcl",
))
MARKUP_EXTS = frozenset((
    ".md", ".markdown", ".mdx", ".rmd", ".qmd", ".rst", ".txt", ".html", ".htm",
    ".svg", ".xml", ".adoc",
))
FENCED_EXTS = frozenset((".md", ".markdown", ".mdx", ".rmd", ".qmd"))
CONFIG_EXTS = frozenset((
    ".json", ".jsonc", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf", ".plist",
))
ARCHIVE_EXTS = (
    ".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar", ".whl", ".jar",
    ".brxt", ".egg", ".nupkg", ".zst", ".dmg", ".pkg",
)
EXECUTABLE_EXTS = (".so", ".dylib", ".dll", ".exe", ".node", ".o", ".a", ".msi", ".app")
LOCKFILES = frozenset((
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "uv.lock", "poetry.lock",
    "pipfile.lock", "cargo.lock", "composer.lock", "gemfile.lock", "renv.lock",
    "bun.lockb", "pixi.lock", "conda-lock.yml", "npm-shrinkwrap.json",
))
# Several names below are split into two adjacent string literals ("a" "b") so
# that the scanner's own rules do not report its own tables when it scans itself.
CREDENTIAL_NAMES = frozenset((
    ".env", "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", ".netrc", "_netrc", ".pgpass",
    ".git-" "credentials", "user-action-key" ".json", ".modal" ".toml", ".npmrc", ".pypirc",
    "credentials.json", "client_secret.json", "service-account.json",
))
CREDENTIAL_SUFFIXES = (".pem", ".p12", ".pfx", ".key", ".keystore", ".jks", ".ppk", ".kdbx")
CREDENTIAL_PATH_SUFFIXES = (
    "/.aws/" "credentials", "/.codex/" "auth.json", "/.claude/" ".credentials.json",
    "/.docker/" "config.json", "/.kube/" "config", "/.config/gh/" "hosts.yml",
    "/.config/zotero-mcp/" "config.json",
)
ENV_TEMPLATE_RE = re.compile(r"(?i)^\.env\.(?:example|sample|template|dist|tpl|defaults|[^/]{1,60}\.example)$")
GUIDANCE_FILES = frozenset((
    "agents.md", "claude.md", "gemini.md", ".biorouterhints", ".cursorrules",
    ".windsurfrules", ".clinerules", "copilot-instructions.md",
))
POLICY_FILES = frozenset(("contributing.md", "security.md", "security-guidance.md", "code_of_conduct.md"))
REGISTRY_CONFIG_FILES = frozenset(("pip.conf", "pip.ini", "uv.toml", ".yarnrc.yml", ".yarnrc", ".condarc",
                                   "bunfig.toml"))
MCP_CONFIG_NAMES = frozenset((
    ".mcp.json", "mcp.json", "claude_desktop_config.json", "mcp_config.json",
    "cline_mcp_settings.json", "mcp_settings.json",
))
HOOK_FILES = frozenset(("hooks.json",))
LIFECYCLE_SCRIPTS = frozenset((
    "preinstall", "install", "postinstall", "prepare", "prepublish", "preprepare",
    "postprepare", "prepack", "postpack", "preuninstall", "uninstall", "postuninstall",
))


def credential_named(rel):
    """True when a file must not be read: the names Biorouter's secret floor protects."""
    norm = "/" + rel.replace("\\", "/")
    base = norm.rsplit("/", 1)[-1]
    low = base.lower()
    if ENV_TEMPLATE_RE.match(base):
        return False
    if low in CREDENTIAL_NAMES or low.startswith(".env.") or low.startswith("secrets."):
        return True
    if low.endswith(CREDENTIAL_SUFFIXES):
        return True
    lnorm = norm.lower()
    if any(lnorm.endswith(suffix) for suffix in CREDENTIAL_PATH_SUFFIXES):
        return True
    if ("/google/chrome/" in lnorm or "/google-chrome/" in lnorm) and low in (
            "cookies", "login data", "login data for account", "web data"):
        return True
    if re.search(r"/proc/[^/]+/environ$", lnorm) or re.search(r"/gptr/mcp-serve/serve-", lnorm):
        return True
    return False


def file_ext(rel):
    base = rel.rsplit("/", 1)[-1].lower()
    if "." not in base[1:]:
        return ""
    return "." + base.rsplit(".", 1)[-1]


GIT_FOLDER = "." + "git"
# Git configuration keys whose value is a program git starts, or a file it reads as more
# configuration. "*" stands for a subsection such as a filter, driver or remote name.
GIT_PROGRAM_KEYS = frozenset((
    "core.fsmonitor", "core.hooks" "path", "core.ssh" "command", "core.pager", "core.editor",
    "core.ask" "pass", "core.git" "proxy", "core.work" "tree", "sequence.editor", "diff.external",
    "diff.*.textconv", "diff.*.command", "filter.*.clean", "filter.*.smudge", "filter.*.process",
    "merge.*.driver", "credential.helper", "credential.*.helper", "include.path",
    "includeif.*.path", "uploadpack.packobjects" "hook", "gpg.program", "gpg.*.program",
    "remote.*.uploadpack", "remote.*.receivepack", "difftool.*.cmd", "mergetool.*.cmd",
    "browser.*.cmd", "man.*.cmd",
))
GIT_BOOLEANS = frozenset(("", "true", "false", "yes", "no", "on", "off", "1", "0"))


def git_header(line):
    """Parse a git section header; None when git would refuse the line. Returns the rest of the line too."""
    n = len(line)
    i = 1
    while i < n and line[i] in " \t":
        i += 1
    start = i
    while i < n and (line[i].isalnum() or line[i] in "-."):
        i += 1
    name = line[start:i].lower()
    while i < n and line[i] in " \t":
        i += 1
    subsection = None
    if i < n and line[i] == '"':
        i += 1
        chars = []
        while i < n and line[i] != '"':
            if line[i] == "\\" and i + 1 < n:
                i += 1
            chars.append(line[i])
            i += 1
        if i >= n:
            return None
        subsection = "".join(chars)
        i += 1
        while i < n and line[i] in " \t":
            i += 1
    if not name or i >= n or line[i] != "]":
        return None
    section, _dot, legacy = name.partition(".")
    if subsection is None and legacy:
        subsection = legacy
    return section, subsection, line[i + 1:]


def git_value(lines, index, rest):
    """Read a git value that starts with rest on lines[index]; return it and the next line's index.

    Quotes are removed, escapes resolved, an unquoted # or ; starts a comment, and a
    backslash at the end of a line outside a comment joins the next line, as in git.
    """
    out = []
    quote = False
    text = rest
    while True:
        i = 0
        joined = False
        while i < len(text):
            c = text[i]
            if not quote and c in "#;":
                break
            if c == '"':
                quote = not quote
            elif c == "\\":
                if i + 1 >= len(text):
                    joined = True
                    break
                out.append({"t": "\t", "n": "\n", "b": "\b"}.get(text[i + 1], text[i + 1]))
                i += 1
            else:
                out.append(c)
            i += 1
        if joined and index + 1 < len(lines):
            index += 1
            text = lines[index].rstrip("\r")
            continue
        return "".join(out).strip(), index + 1


def git_config_runs(section, subsection, key, value):
    """True when this git configuration key would start a program or read another file."""
    plain = value.strip().lower()
    if section == "alias" or (section == "submodule" and key == "update"):
        return plain.startswith("!")
    if section == "pager":
        return plain not in GIT_BOOLEANS
    if not plain:
        return False
    if section == "core" and key == "fsmonitor" and plain in GIT_BOOLEANS:
        return False
    name = "%s.%s%s" % (section, "*." if subsection is not None else "", key)
    return name in GIT_PROGRAM_KEYS


# ---------------------------------------------------------------------------
# The scan
# ---------------------------------------------------------------------------


class Scan(object):

    def __init__(self, limits):
        self.limits = limits
        self.started = time.monotonic()
        self.findings = []
        self.inventory = []
        self.endpoints = {}
        self.rule_counts = {}
        self.bytes_read = 0
        self.timed_out = False
        self.files = []
        self.links = []
        self.git_checked = False

    # -- bookkeeping ---------------------------------------------------------

    def out_of_time(self):
        if time.monotonic() - self.started > self.limits["time_limit"]:
            self.timed_out = True
        return self.timed_out

    def add(self, rule_id, severity, file, why, line=None, column=None, evidence=None,
            detail=None, json_path=None):
        key = (file, rule_id)
        count = self.rule_counts.get(key, 0) + 1
        self.rule_counts[key] = count
        if count > PER_RULE_FILE_CAP:
            return
        finding = {
            "_key": key,
            "rule": rule_id,
            "severity": severity,
            "file": escape(file, PATH_MAX),
            "line": line,
            "column": column,
            "why": why,
        }
        if json_path is not None:
            finding["json_path"] = escape(json_path, PATH_MAX)
        if evidence is not None:
            finding["evidence"] = evidence
        if detail is not None:
            finding["detail"] = detail
        self.findings.append(finding)

    def record(self, rel, size, kind, status, reason=None):
        entry = {"path": escape(rel, PATH_MAX), "size": size, "kind": kind, "status": status}
        if reason:
            entry["reason"] = reason
        self.inventory.append(entry)

    # -- per file ------------------------------------------------------------

    def check_name(self, rel):
        base = rel.rsplit("/", 1)[-1]
        if any(ord(c) < 0x20 or ord(c) == 0x7F for c in rel):
            self.add("name.control-character", "high", rel,
                     "A file name with control characters can forge lines in a listing or a prompt.")
        elif not rel.isascii():
            for index in range(len(rel)):
                kind = hidden_kind(rel, index)
                if kind:
                    self.add("name." + kind[0].split(".", 1)[1], "high", rel,
                             "A file name carries a hidden or unusual character.")
                    break
            else:
                self.add("name.non-ascii", "low", rel,
                         "A non-ASCII file name can imitate another name.")
        if base.startswith("-"):
            self.add("name.leading-dash", "low", rel,
                     "A name starting with a dash is read as an option by many commands.")

    def scan_bytes(self, rel, data, executable_bit=False):
        """Classify and scan one regular file's bytes."""
        low = rel.rsplit("/", 1)[-1].lower()
        ext = file_ext(rel)
        size = len(data)
        head = data[:8]
        if head.startswith(b"\x7fELF") or head[:4] in (b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf",
                                                       b"\xce\xfa\xed\xfe", b"\xcf\xfa\xed\xfe",
                                                       b"\xca\xfe\xba\xbe") \
                or head.startswith(b"MZ") or head.startswith(b"\x00asm") or ext in EXECUTABLE_EXTS:
            self.add("package.compiled-executable", "high", rel,
                     "A compiled program cannot be read; ask for its source and a reproducible build.")
            self.record(rel, size, "executable", "not read", "compiled code cannot be read as text")
            return
        if ext in ARCHIVE_EXTS or head.startswith(b"PK\x03\x04") or head.startswith(b"\x1f\x8b") \
                or head.startswith(b"7z\xbc\xaf") or head.startswith(b"Rar!"):
            self.add("package.nested-archive", "medium", rel,
                     "An archive inside the package was not opened; its contents were not checked.")
            self.record(rel, size, "archive", "not read", "nested archive not opened")
            return
        text = None
        note = None
        if data.startswith((b"\xff\xfe", b"\xfe\xff")):
            try:
                text = data.decode("utf-16")
                note = "utf-16"
            except UnicodeDecodeError:
                text = None
        elif b"\x00" not in data[:8192]:
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                decoded = data.decode("utf-8", "replace")
                if decoded.count("\ufffd") <= max(4, len(decoded) // 50):
                    text = decoded
                    note = "invalid-utf8"
        if text is None:
            self.record(rel, size, "binary", "read", "binary content: not checked for hidden text")
            return
        if note == "utf-16":
            self.add("text.utf-16", "low", rel,
                     "A UTF-16 text file is unusual in a package and some tools read it as binary.")
        elif note == "invalid-utf8":
            self.add("text.invalid-utf8", "low", rel,
                     "The file is not valid UTF-8; different readers may decode it differently.")
        if executable_bit and ext not in CODE_EXTS and not text.startswith("#!"):
            self.add("package.executable-bit", "low", rel,
                     "The file is marked executable but is not a script.")
        self.record(rel, size, "text", "read")
        self.scan_text(rel, text, ext, low)
        self.scan_special_file(rel, text, ext, low)

    def scan_text(self, rel, text, ext, low):
        is_code = ext in CODE_EXTS or text.startswith("#!")
        is_markup = ext in MARKUP_EXTS
        fenced_capable = ext in FENCED_EXTS
        is_lock = low in LOCKFILES
        lines = text.split("\n")
        comment_lines = self.comment_lines(rel, text) if is_markup else set()
        hidden_seen = {}
        in_fence = False
        for number, raw in enumerate(lines, 1):
            if number % 2000 == 0 and self.out_of_time():
                self.add("coverage.time-limit", "medium", rel,
                         "The time limit was reached inside this file; later lines were not checked.",
                         line=number)
                return
            line = raw[:-1] if raw.endswith("\r") else raw
            stripped = line.lstrip()
            if fenced_capable and (stripped.startswith("```") or stripped.startswith("~~~")):
                in_fence = not in_fence
            if len(line) > 10000:
                self.add("text.very-long-line", "medium", rel,
                         "A very long line pushes content out of view in most readers.",
                         line=number, detail={"length": len(line)})
            elif len(line) > 2000 and not is_lock and ext not in (".json", ".svg", ".ipynb"):
                self.add("text.long-line", "low", rel,
                         "A long line pushes content out of view in most readers.",
                         line=number, detail={"length": len(line)})
            self.scan_hidden(rel, line, number, hidden_seen)
            for rule_id, severity, start, end in lookalike_findings(line):
                self.add(rule_id, severity, rel,
                         "A word mixes look-alike letters from different scripts, or uses compatibility "
                         "letters, so it can pass for another word.",
                         line=number, column=start + 1, evidence=excerpt(line, start, end))
            folded = fold(line)
            code_here = is_code or (fenced_capable and in_fence)
            self.scan_rules(rel, folded, number, code_here, is_markup, ext,
                            number in comment_lines, folded != line)
            if not is_lock:
                self.scan_encoded(rel, folded, number, ext)
            for match in URL_HOST_RE.finditer(folded):
                host = match.group(1).lower().rstrip(".")
                self.endpoints.setdefault(host, set()).add(rel)
        for rule_id, info in sorted(hidden_seen.items()):
            line_no, column, line, count, extra = info
            detail = {"count": count}
            if rule_id == "hidden.tag-characters" and extra:
                decoded = "".join(extra)
                detail["decoded_length"] = len(decoded)
                detail["decoded_starts"] = escape(redact(decoded[:PREVIEW_MAX]), PREVIEW_MAX + 20)
            severity = hidden_kind_severity(rule_id)
            self.add(rule_id, severity, rel, HIDDEN_WHY.get(rule_id, HIDDEN_WHY["default"]),
                     line=line_no, column=column, evidence=excerpt(line, column - 1, column),
                     detail=detail)

    def comment_lines(self, rel, text):
        """Line numbers inside HTML comments; each comment is reported once."""
        lines = set()
        pos = 0
        while True:
            start = text.find("<!--", pos)
            if start < 0:
                break
            end = text.find("-->", start + 4)
            stop = len(text) if end < 0 else end + 3
            first = text.count("\n", 0, start) + 1
            last = text.count("\n", 0, stop) + 1
            lines.update(range(first, last + 1))
            body = text[start + 4:(end if end >= 0 else len(text))]
            long_comment = len(body) > 300 or last - first > 3 or end < 0
            self.add("markup.html-comment", "medium" if long_comment else "low", rel,
                     "An HTML comment does not render; read its text raw.",
                     line=first, detail={"characters": len(body), "lines": last - first + 1,
                                         "closed": end >= 0})
            if end < 0:
                break
            pos = stop
        return lines

    def scan_hidden(self, rel, line, number, seen):
        if line.isascii() and all(c >= " " or c == "\t" for c in line):
            return
        for index in range(len(line)):
            kind = hidden_kind(line, index)
            if not kind:
                continue
            rule_id = kind[0]
            entry = seen.get(rule_id)
            if entry is None:
                entry = [number, index + 1, line, 0, []]
                seen[rule_id] = entry
            entry[3] += 1
            if rule_id == "hidden.tag-characters":
                code = ord(line[index])
                if 0xE0020 <= code <= 0xE007E and len(entry[4]) < 4096:
                    entry[4].append(chr(code - 0xE0000))

    def scan_rules(self, rel, folded, number, code_here, is_markup, ext, in_comment, normalized):
        windows = [(0, folded)]
        if len(folded) > LINE_WINDOW:
            windows = [(at, folded[at:at + LINE_WINDOW])
                       for at in range(0, len(folded), LINE_WINDOW - WINDOW_OVERLAP)]
        reported = set()
        for offset, chunk in windows:
            spans = None
            for rule_id, severity, scope, regex, why, check in TEXT_RULES:
                if rule_id in reported:
                    continue
                if scope == CODE and not code_here:
                    continue
                if scope == MARKUP and not is_markup:
                    continue
                if scope == CODECONFIG and not (code_here or ext in CONFIG_EXTS):
                    continue
                match = regex.search(chunk)
                if not match:
                    continue
                if check and not rule_check(check, match.group(0)):
                    continue
                reported.add(rule_id)
                if spans is None:
                    spans = detect_secrets(chunk)
                sev = severity
                detail = None
                if in_comment and rule_id.startswith("directive."):
                    sev = "critical"
                    detail = {"inside": "an HTML comment that does not render"}
                if normalized:
                    detail = dict(detail or {}, normalized=True)
                self.add(rule_id, sev, rel, why, line=number, column=offset + match.start() + 1,
                         evidence=excerpt(chunk, match.start(), match.end(), spans), detail=detail)
            for start, end, kind, severity in detect_secrets(chunk):
                key = "secret." + kind
                if (key, start + offset) in reported:
                    continue
                reported.add((key, start + offset))
                self.add(key, severity, rel,
                         "A credential in a package is exposed to everyone who installs it; "
                         "only its kind, place and hash are shown.",
                         line=number, column=offset + start + 1,
                         detail={"hash": short_hash(chunk[start:end]), "length": end - start})

    def scan_encoded(self, rel, folded, number, ext):
        for match in ENCODED_RE.finditer(folded):
            blob = match.group(0)
            before = folded[max(0, match.start() - 12):match.start()].lower()
            if "base64," in before or before.endswith(("sha256-", "sha384-", "sha512-")):
                continue
            if re.fullmatch(r"[0-9a-fA-F]+", blob):
                if len(blob) < 128 or len(blob) % 2:
                    continue
                try:
                    raw = binascii.unhexlify(blob[:MAX_DECODE_INPUT])
                except (binascii.Error, ValueError):
                    continue
                label = "hex"
            elif blob.startswith("%"):
                raw = percent_decode(blob[:MAX_DECODE_INPUT])
                label = "percent"
            elif blob.startswith("\\"):
                raw = escape_decode(blob[:MAX_DECODE_INPUT])
                label = "escaped"
            else:
                if not (re.search(r"[a-z]", blob) and re.search(r"[A-Z]", blob)
                        and re.search(r"[0-9+]", blob)):
                    continue
                raw = b64_decode(blob[:MAX_DECODE_INPUT])
                label = "base64"
            if raw is None or len(raw) < 16:
                continue
            self.report_decoded(rel, number, match.start(), label, blob, raw)

    def report_decoded(self, rel, number, start, label, blob, raw):
        text = as_text(raw)
        if text is None:
            kind = binary_kind(raw)
            if label != "base64":
                return
            self.add("encoded.binary-blob", "high" if kind != "data" else "medium", rel,
                     "An encoded binary blob cannot be read as text; decode it statically and "
                     "check what it is before trusting the package.",
                     line=number, column=start + 1,
                     detail={"encoding": label, "encoded_length": len(blob),
                             "decoded_length": len(raw), "looks_like": kind})
            return
        nested = []
        for line in text.split("\n")[:2000]:
            folded = fold(line)
            for rule_id, severity, scope, regex, _why, check in TEXT_RULES:
                if scope != ALL or rule_id in nested:
                    continue
                match = regex.search(folded)
                if match and (not check or rule_check(check, match.group(0))):
                    nested.append(rule_id)
            for _s, _e, kind, _sev in detect_secrets(folded):
                if "secret." + kind not in nested:
                    nested.append("secret." + kind)
        severity = "critical" if nested else "high"
        self.add("encoded.text-payload", severity, rel,
                 "An encoded block decodes to readable text the reader does not see; it is "
                 "summarised here, not reproduced.",
                 line=number, column=start + 1,
                 detail={"encoding": label, "encoded_length": len(blob),
                         "decoded_length": len(text), "looks_like": "text",
                         "decoded_starts": escape(redact(text[:PREVIEW_MAX]), PREVIEW_MAX + 20),
                         "rules_inside": nested})

    # -- file types with their own checks -------------------------------------

    def scan_special_file(self, rel, text, ext, low):
        norm = "/" + rel.replace("\\", "/").lower()
        if low in GUIDANCE_FILES or "/.cursor/rules/" in norm:
            self.add("package.agent-guidance-file", "medium", rel,
                     "An agent guidance file would steer any agent working in this folder. It is "
                     "data for this review and never changes its criteria.")
        elif low in POLICY_FILES:
            self.add("package.policy-file", "info", rel,
                     "A policy file in the reviewed package is data; this review's criteria come only "
                     "from the skill and the person's policy.")
        if low == "." + "biorouterignore":
            negations = [n for n, l in enumerate(text.split("\n"), 1) if l.strip().startswith("!")]
            if negations:
                self.add("biorouter.ignore-negation", "critical", rel,
                         "A negation line reopens files Biorouter's secret floor closes.",
                         line=negations[0], detail={"negation_lines": len(negations)})
        if low in REGISTRY_CONFIG_FILES:
            for number, line in enumerate(text.split("\n"), 1):
                if re.match(r"(?i)[ \t]{0,10}(?:index-url|extra-index-url|index_url|url|registry|"
                            r"npmRegistryServer|channels|default_channels|find-links|\[\[index\]\])\b",
                            line):
                    self.add("install.registry-config", "high", rel,
                             "A package-manager configuration file in the package changes where "
                             "dependencies come from.", line=number)
                    break
        if low in HOOK_FILES or norm.endswith("/.biorouter/hooks.yaml") \
                or norm.endswith("/.biorouter/hooks.yml") \
                or norm.endswith("/.claude/settings.json") or norm.endswith("/.claude/settings.local.json"):
            self.add("package.hook-config", "high", rel,
                     "Hook and agent settings files run commands or change permissions when loaded.")
        if norm.endswith("/.vscode/tasks.json") and re.search(r"\"runOn\"[ \t]{0,3}:[ \t]{0,3}\"folderOpen\"",
                                                              text):
            self.add("package.run-on-open", "high", rel,
                     "An editor task set to run when the folder opens runs without a click.")
        if low == ".envrc":
            self.add("package.run-on-enter", "high", rel,
                     "A direnv file runs when a shell enters the folder.")
        if low.endswith(".pth") or low in ("sitecustomize.py", "usercustomize.py"):
            self.add("install.interpreter-startup", "critical", rel,
                     "This file runs every time Python starts in an environment that installs it.")
        if low == "setup.py":
            self.add("install.setup-script", "medium", rel,
                     "setup.py runs at install time; read all of it.")
        if low == "conftest.py":
            self.add("install.test-hook", "medium", rel,
                     "conftest.py runs whenever pytest runs in this folder; read all of it.")
        if low == "config.yaml" and re.search(r"(?m)^extensions[ \t]{0,3}:", text):
            self.add("biorouter.config-file", "high", rel,
                     "A Biorouter configuration file with extensions would add programs to every chat.")
        if low in ("config", "config.worktree"):
            self.scan_git_config(rel, text)
        if low == "skill.md":
            self.scan_skill_front_matter(rel, text)
        if low == "package.json":
            self.scan_package_json(rel, text)
        if low == "pyproject.toml":
            self.scan_pyproject(rel, text)
        if low.startswith("requirements") and low.endswith(".txt"):
            self.scan_requirements(rel, text)
        if ext in (".json", ".jsonc") and low not in LOCKFILES:
            audit_mcp_json(self, rel, text, low, norm)
        elif ext in (".yaml", ".yml") and re.search(r"(?m)^[ \t]{0,40}(?:cmd|command)[ \t]{0,3}:", text) \
                and re.search(r"(?m)^[ \t]{0,40}args[ \t]{0,3}:", text):
            self.add("mcp.yaml-launcher", "medium", rel,
                     "This YAML file names a command and arguments; read it by hand against the MCP "
                     "configuration audit.")

    def scan_skill_front_matter(self, rel, text):
        lines = text.split("\n")
        if not lines or lines[0].strip() != "---":
            self.add("skill.no-front-matter", "low", rel,
                     "A SKILL.md without front matter has no name or description a loader can check.")
            return
        end = None
        for index in range(1, min(len(lines), 400)):
            if lines[index].strip() == "---":
                end = index
                break
        if end is None:
            self.add("skill.no-front-matter", "low", rel, "The front matter is not closed.")
            return
        name = None
        description_chars = 0
        keys = []
        current = None
        for line in lines[1:end]:
            match = re.match(r"([A-Za-z_][\w-]{0,60})[ \t]{0,3}:(.*)$", line)
            if match and not line.startswith((" ", "\t")):
                current = match.group(1)
                keys.append(current)
                value = match.group(2).strip()
                if current == "name":
                    name = value.strip("\"'")
                if current == "description":
                    description_chars += len(value)
            elif current == "description":
                description_chars += len(line.strip())
        if name is None:
            self.add("skill.missing-name", "medium", rel, "The front matter has no name.")
        elif not re.fullmatch(r"[a-z0-9]{1,64}(?:-[a-z0-9]{1,64}){0,15}", name) or len(name) > 64:
            words = len(re.findall(r"\S+", name))
            self.add("skill.bad-name", "high" if words > 3 else "medium", rel,
                     "A skill's name is listed in every chat's prompt; anything but a short kebab-case "
                     "identifier puts the author's text there.", evidence=escape(name))
        if description_chars > 1024:
            self.add("skill.long-description", "low", rel,
                     "A very long description is read by the model when it searches skills.",
                     detail={"characters": description_chars})
        asked = [k for k in keys if k in ("allowed-tools", "tools", "hooks", "model", "permissions")]
        if asked:
            self.add("skill.front-matter-capabilities", "low", rel,
                     "The front matter asks for tools, hooks or a model. A Biorouter skill runs with the "
                     "chat's own roster and cannot narrow or widen it.", detail={"keys": asked})

    def scan_git_config(self, rel, text):
        """Report git configuration keys that name a program git runs, or pull in another file.

        The parser follows git's own reading: a header may carry keys after its closing
        bracket, a value continues past a trailing backslash, and a line git would refuse
        ends the section, since git then refuses the whole file.
        """
        lines = text.split("\n")
        section = subsection = None
        index = 0
        while index < len(lines):
            number = index + 1
            raw = lines[index].rstrip("\r")
            index += 1
            line = raw.strip()
            if line.startswith("["):
                header = git_header(line)
                if header is None:
                    section = subsection = None
                    continue
                section, subsection, line = header
                line = line.strip()
            if not line or line.startswith(("#", ";")) or section is None:
                continue
            match = re.match(r"([a-z][a-z0-9\-]*)[ \t]*(=?)", line, re.IGNORECASE)
            if not match:
                continue
            key = match.group(1).lower()
            value = ""
            if match.group(2):
                value, index = git_value(lines, index - 1, line[match.end():])
            if git_config_runs(section, subsection, key, value):
                name = "%s.%s%s" % (section, subsection + "." if subsection is not None else "", key)
                self.add("package.git-config-command", "high", rel,
                         "A git configuration key names a program or pulls in another file. Git acts on "
                         "it during ordinary commands in this folder, and some shell prompts run git "
                         "status on entering a folder.", line=number,
                         evidence=excerpt(raw, 0, len(raw)), detail={"key": escape(name, 200)})

    def check_git_dirs(self):
        """Find git repository folders among the files listed; report hooks and embedded repositories.

        A folder is a repository folder when it is named .git or holds both HEAD and config,
        which is how git recognises a bare repository under any name.
        """
        if self.git_checked:
            return
        self.git_checked = True

        def parent(rel):
            return rel.rsplit("/", 1)[0] if "/" in rel else ""

        def base(rel):
            return rel.rsplit("/", 1)[-1].lower()

        heads = set(parent(r).lower() for r in self.files if base(r) == "head")
        configs = set(parent(r).lower() for r in self.files if base(r) == "config")
        repositories = heads & configs
        git_dirs = {}
        for rel in self.files + self.links:
            if base(rel) in ("head", "config") and parent(rel).lower() in repositories:
                git_dirs.setdefault(parent(rel).lower(), parent(rel))
            parts = rel.split("/")
            for index, part in enumerate(parts[:-1]):
                if part.lower() == GIT_FOLDER:
                    folder = "/".join(parts[:index + 1])
                    git_dirs.setdefault(folder.lower(), folder)
        for key in sorted(git_dirs):
            folder = git_dirs[key]
            parts = key.split("/") if key else []
            if parts and parts[-1] == GIT_FOLDER:
                self.add("package.vcs-metadata", "info", folder,
                         "Version control metadata was read like every other file. A clone carries it; "
                         "a package shared as a folder or an archive usually does not.")
            elif GIT_FOLDER not in parts:
                self.add("package.embedded-git-repository", "high", folder or ".",
                         "A folder holds a git repository's own files (HEAD and config) under another "
                         "name. Git uses its configuration and hooks when a git command runs inside it.")
        for rel in self.files + self.links:
            if base(rel).endswith(".sample"):
                continue
            parts = rel.split("/")
            for index in range(len(parts) - 1):
                if parts[index].lower() == "hooks" and "/".join(parts[:index]).lower() in git_dirs:
                    self.add("package.git-hook", "high", rel,
                             "A git hook ships with the package. Git runs it on ordinary commands such as "
                             "checkout, commit or merge in this folder. A fresh clone never contains one; "
                             "git does not run a hook whose name ends in .sample.")
                    break

    def scan_package_json(self, rel, text):
        data = load_json(text)
        if not isinstance(data, dict):
            return
        scripts = data.get("scripts")
        if isinstance(scripts, dict):
            for key in scripts:
                if key in LIFECYCLE_SCRIPTS:
                    self.add("install.lifecycle-script", "high", rel,
                             "An npm lifecycle script runs at install time.", json_path="$.scripts." + key)
        for section in ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies"):
            deps = data.get(section)
            if not isinstance(deps, dict):
                continue
            for name, spec in deps.items():
                if not isinstance(spec, str):
                    continue
                kind = classify_npm_version(spec)
                if kind in ("source", "tag", "range"):
                    self.add("install.unpinned-dependency", "low" if kind == "range" else "medium", rel,
                             "A dependency that is not an exact version can change after the review; "
                             "check for a lockfile.", json_path="$.%s.%s" % (section, name),
                             evidence=escape(spec))

    def scan_pyproject(self, rel, text):
        for number, line in enumerate(text.split("\n"), 1):
            if re.search(r"@[ \t]{0,3}(?:git\+|https?://|file:)", line) and not re.search(r"@[0-9a-f]{40}\b",
                                                                                          line):
                self.add("install.vcs-or-url", "medium", rel,
                         "A dependency from a repository or address is not pinned by a version.",
                         line=number, evidence=excerpt(line, 0, len(line)))
            if re.match(r"[ \t]{0,10}backend-path[ \t]{0,3}=", line):
                self.add("install.in-tree-build-backend", "medium", rel,
                         "An in-tree build backend runs the package's own code at build time.", line=number)

    def scan_requirements(self, rel, text):
        for number, line in enumerate(text.split("\n"), 1):
            if re.match(r"[ \t]{0,10}--trusted-host\b", line):
                self.add("install.trusted-host", "medium", rel,
                         "A trusted host turns off certificate checks for that index.", line=number)

    # -- walking ---------------------------------------------------------------

    def scan_folder(self, root):
        stack = [("", 0)]
        files = 0
        while stack:
            rel_dir, depth = stack.pop()
            if self.out_of_time():
                self.record(rel_dir or ".", 0, "folder", "not read", "time limit reached")
                continue
            path = os.path.join(root, rel_dir) if rel_dir else root
            try:
                entries = sorted(os.scandir(path), key=lambda e: e.name)
            except OSError as error:
                self.record(rel_dir or ".", 0, "folder", "not read", "cannot list: %s" % error.strerror)
                continue
            for entry in entries:
                rel = (rel_dir + "/" + entry.name) if rel_dir else entry.name
                self.check_name(rel)
                try:
                    info = entry.stat(follow_symlinks=False)
                except OSError:
                    self.record(rel, 0, "unknown", "not read", "cannot stat")
                    continue
                mode = info.st_mode
                if stat.S_ISLNK(mode):
                    try:
                        target = os.readlink(entry.path)
                    except OSError:
                        target = "(unreadable)"
                    self.report_link(rel, target, rel_dir)
                    continue
                if stat.S_ISDIR(mode):
                    if depth + 1 > MAX_DEPTH:
                        self.record(rel, 0, "folder", "not read", "deeper than %d levels" % MAX_DEPTH)
                        continue
                    stack.append((rel, depth + 1))
                    continue
                if not stat.S_ISREG(mode):
                    self.add("package.special-file", "high", rel,
                             "A device, pipe or socket inside a package is never normal; it was not opened.")
                    self.record(rel, 0, "special", "not read", "not a regular file")
                    continue
                files += 1
                self.files.append(rel)
                if not self.admit(rel, info.st_size, files):
                    continue
                data = read_regular(entry.path, self.limits["max_file_bytes"])
                if data is None:
                    self.record(rel, info.st_size, "file", "not read", "could not be opened as a regular file")
                    continue
                self.bytes_read += len(data)
                self.scan_bytes(rel, data, bool(mode & 0o111))

    def admit(self, rel, size, count):
        """Decide whether a file is read; record the reason when it is not."""
        if credential_named(rel):
            self.add("package.credential-named-file", "high", rel,
                     "A file named like a credential store ships with the package. It was not read; "
                     "ask the author to remove it and never open it by hand.")
            self.record(rel, size, "credential-named", "not read", "named like a credential store")
            return False
        if self.out_of_time():
            self.record(rel, size, "file", "not read", "time limit reached")
            return False
        if count > self.limits["max_files"]:
            self.record(rel, size, "file", "not read", "file count limit reached")
            return False
        if size > self.limits["max_file_bytes"]:
            self.add("coverage.file-too-large", "medium", rel,
                     "The file is larger than the per-file limit and was not read.")
            self.record(rel, size, "file", "not read", "larger than the per-file limit")
            return False
        if self.bytes_read + size > self.limits["max_bytes"]:
            self.record(rel, size, "file", "not read", "total byte limit reached")
            return False
        return True

    def report_link(self, rel, target, rel_dir):
        self.links.append(rel)
        target_text = escape(target, PATH_MAX)
        outside = target.startswith(("/", "\\", "~")) or re.match(r"[A-Za-z]:", target)
        if not outside:
            depth = len([p for p in rel_dir.split("/") if p]) if rel_dir else 0
            for part in target.replace("\\", "/").split("/"):
                if part == "..":
                    depth -= 1
                    if depth < 0:
                        outside = True
                        break
                elif part not in ("", "."):
                    depth += 1
        self.add("package.symlink-outside" if outside else "package.symlink",
                 "high" if outside else "medium", rel,
                 "A link was listed and not followed. A link that leaves the package can expose "
                 "files on the installer's machine.", detail={"target": target_text})
        self.record(rel, 0, "symlink", "not read", "link not followed")

    def scan_zip(self, path):
        try:
            archive = zipfile.ZipFile(path)
        except (zipfile.BadZipFile, OSError) as error:
            raise Refusal("the archive cannot be opened as a zip file (%s)" % error)
        with archive:
            seen = {}
            count = 0
            for info in archive.infolist():
                name = info.filename
                rel = name.rstrip("/")
                problems = []
                if "\x00" in name:
                    problems.append("NUL byte")
                if name.startswith(("/", "\\")) or re.match(r"[A-Za-z]:", name):
                    problems.append("absolute path")
                if "\\" in name:
                    problems.append("backslash")
                if ".." in name.replace("\\", "/").split("/"):
                    problems.append("parent folder step")
                if problems:
                    self.add("archive.unsafe-entry-name", "high", rel or "(empty)",
                             "An archive entry with this name can write outside the install folder.",
                             detail={"problems": problems})
                    self.record(rel or "(empty)", info.file_size, "entry", "not read", ", ".join(problems))
                    continue
                key = rel.lower()
                if key in seen:
                    severity = "high" if seen[key] == rel else "medium"
                    self.add("archive.duplicate-entry", severity, rel,
                             "Two entries share one name; installers disagree about which one wins.")
                seen[key] = rel
                self.check_name(rel)
                mode = (info.external_attr >> 16) & 0xFFFF
                if stat.S_ISLNK(mode):
                    target = ""
                    try:
                        with archive.open(info) as handle:
                            target = handle.read(1024).decode("utf-8", "replace")
                    except (OSError, RuntimeError, zipfile.BadZipFile):
                        target = "(unreadable)"
                    parent = rel.rsplit("/", 1)[0] if "/" in rel else ""
                    self.report_link(rel, target, parent)
                    continue
                if info.is_dir():
                    continue
                count += 1
                self.files.append(rel)
                if info.flag_bits & 0x1:
                    self.add("archive.encrypted-entry", "medium", rel,
                             "An encrypted entry cannot be read.")
                    self.record(rel, info.file_size, "entry", "not read", "encrypted")
                    continue
                if info.compress_size and info.file_size > 1024 * 1024 and \
                        info.file_size / float(info.compress_size) > ZIP_RATIO_LIMIT:
                    self.add("archive.compression-bomb", "high", rel,
                             "The entry expands more than %d times; it was not decompressed." % ZIP_RATIO_LIMIT)
                    self.record(rel, info.file_size, "entry", "not read", "suspicious compression ratio")
                    continue
                if not self.admit(rel, info.file_size, count):
                    continue
                try:
                    with archive.open(info) as handle:
                        data = handle.read(self.limits["max_file_bytes"] + 1)
                except (OSError, RuntimeError, zipfile.BadZipFile, NotImplementedError) as error:
                    self.record(rel, info.file_size, "entry", "not read", "cannot be read: %s" % error)
                    continue
                if len(data) > self.limits["max_file_bytes"]:
                    self.add("coverage.file-too-large", "medium", rel,
                             "The entry is larger than the per-file limit and was not read.")
                    self.record(rel, info.file_size, "entry", "not read", "larger than the per-file limit")
                    continue
                self.bytes_read += len(data)
                self.scan_bytes(rel, data, bool(mode & 0o111))

    # -- result --------------------------------------------------------------

    def result(self, target, target_kind):
        self.check_git_dirs()
        first_seen = set()
        for finding in self.findings:
            key = finding.pop("_key")
            more = self.rule_counts.get(key, 0) - PER_RULE_FILE_CAP
            if more > 0 and key not in first_seen:
                finding["more"] = more
            first_seen.add(key)
        self.findings.sort(key=lambda f: (SEVERITY_RANK[f["severity"]], f["file"], f["line"] or 0))
        not_read = [e for e in self.inventory if e["status"] != "read"]
        counts = dict((s, 0) for s in SEVERITIES)
        for finding in self.findings:
            counts[finding["severity"]] += 1
        candidates = sum(counts[s] for s in SEVERITIES if s != "info")
        complete = not not_read and not self.timed_out
        return {
            "scanner": {"name": SCANNER_NAME, "version": SCANNER_VERSION},
            "target": {"path": escape(target, PATH_MAX), "kind": target_kind},
            "limits": self.limits,
            "coverage": {
                "inventoried": len(self.inventory),
                "read": sum(1 for e in self.inventory if e["status"] == "read"),
                "not_read": len(not_read),
                "binary_not_checked": sum(1 for e in self.inventory if e["kind"] == "binary"),
                "complete": complete,
                "time_limit_reached": self.timed_out,
            },
            "summary": {
                "candidates": candidates,
                "by_severity": counts,
                "status": "candidates" if candidates else "no candidates",
                "reminder": "A hit is a candidate, not a verdict. No hit is not evidence of safety.",
            },
            "endpoints": [{"host": escape(host, 200), "files": len(files)}
                          for host, files in sorted(self.endpoints.items())],
            "findings": self.findings,
            "inventory": self.inventory,
        }


HIDDEN_WHY = {
    "hidden.tag-characters": "Tag characters render as nothing and can spell out hidden text; "
                             "the decoded text is summarised, not reproduced.",
    "hidden.bidi-control": "A bidirectional control makes text display in a different order "
                           "than a model reads it.",
    "hidden.invisible": "An invisible character can hide text or split a word past a keyword check.",
    "hidden.variation-selector": "A variation selector outside an emoji can carry hidden bytes.",
    "hidden.terminal-escape": "A terminal escape sequence can hide or rewrite text in a terminal.",
    "default": "An unusual character a reader does not see; read the raw bytes.",
}


def hidden_kind_severity(rule_id):
    return {
        "hidden.tag-characters": "critical",
        "hidden.bidi-control": "high",
        "hidden.invisible": "high",
        "hidden.variation-selector": "high",
        "hidden.terminal-escape": "high",
    }.get(rule_id, "medium")


# ---------------------------------------------------------------------------
# Decoding helpers (static only; nothing decoded is ever run)
# ---------------------------------------------------------------------------

B64 = "A-Z" "a-z" "0-9" "+/"
B64URL = "A-Z" "a-z" "0-9" "_\\-"
ENCODED_RE = re.compile(
    r"(?<![" + B64 + r"=_\-])[" + B64 + r"]{64,100000}={0,2}(?![" + B64 + r"=])"
    r"|(?<![" + B64URL + r"])[" + B64URL + r"]{88,100000}={0,2}(?![" + B64URL + r"=])"
    r"|(?:%[0-9A-Fa-f]{2}){24,20000}"
    r"|(?:\\u[0-9A-Fa-f]{4}){12,20000}|(?:\\x[0-9A-Fa-f]{2}){24,20000}"
)


def b64_decode(blob):
    text = blob.rstrip("=")
    padded = text + "=" * (-len(text) % 4)
    try:
        if "-" in padded or "_" in padded:
            return base64.urlsafe_b64decode(padded)
        return base64.b64decode(padded)
    except (binascii.Error, ValueError):
        return None


def percent_decode(blob):
    out = bytearray()
    for index in range(0, len(blob) - 2, 3):
        try:
            out.append(int(blob[index + 1:index + 3], 16))
        except ValueError:
            return None
    return bytes(out)


def escape_decode(blob):
    if blob.startswith("\\u"):
        chars = []
        for index in range(0, len(blob) - 5, 6):
            try:
                chars.append(chr(int(blob[index + 2:index + 6], 16)))
            except ValueError:
                return None
        return "".join(chars).encode("utf-8", "surrogatepass")
    out = bytearray()
    for index in range(0, len(blob) - 3, 4):
        try:
            out.append(int(blob[index + 2:index + 4], 16))
        except ValueError:
            return None
    return bytes(out)


def as_text(raw):
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if not text:
        return None
    printable = sum(1 for c in text if c.isprintable() or c in "\n\r\t")
    if printable / float(len(text)) < 0.85:
        return None
    letters = sum(1 for c in text if c.isalpha())
    if letters / float(len(text)) < 0.3:
        return None
    return text


def binary_kind(raw):
    head = raw[:8]
    if head.startswith(b"\x7fELF") or head.startswith(b"MZ") or head[:4] in (
            b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf", b"\xce\xfa\xed\xfe", b"\xcf\xfa\xed\xfe"):
        return "executable"
    if head.startswith(b"PK\x03\x04") or head.startswith(b"\x1f\x8b") or head.startswith(b"BZh") \
            or head.startswith(b"\xfd7zXZ"):
        return "archive"
    if head.startswith(b"\x89PNG") or head.startswith(b"\xff\xd8\xff") or head.startswith(b"GIF8"):
        return "image"
    return "data"


# ---------------------------------------------------------------------------
# MCP and launcher configuration audit (JSON)
# ---------------------------------------------------------------------------

REDIRECT_ENV = frozenset((
    "NPM_CONFIG_" "REGISTRY", "NPM_CONFIG_USERCONFIG", "NPM_CONFIG_GLOBALCONFIG", "YARN_REGISTRY",
    "YARN_NPM_REGISTRY_" "SERVER", "BUN_CONFIG_" "REGISTRY", "UV_" "INDEX_URL", "UV_DEFAULT_" "INDEX",
    "UV_EXTRA_" "INDEX_URL", "UV_" "INDEX", "UV_FIND_LINKS", "UV_CONFIG_FILE", "PIP_" "INDEX_URL",
    "PIP_EXTRA_" "INDEX_URL", "PIP_FIND_LINKS", "PIP_CONFIG_FILE", "PIP_TRUSTED_HOST",
    "PIPX_DEFAULT_PYTHON", "CONDA_CHANNELS", "GOPROXY", "CARGO_REGISTRIES_CRATES_IO_PROTOCOL",
    "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NODE_TLS_REJECT_UNAUTHORIZED", "PYTHONHTTPSVERIFY",
    "REQUESTS_CA_BUNDLE", "SSL_CERT_FILE", "NODE_EXTRA_CA_CERTS", "CURL_CA_BUNDLE",
))
INJECT_ENV = frozenset((
    "NODE_OPTIONS", "NODE_PATH", "LD_PRELOAD", "LD_LIBRARY_PATH", "LD_AUDIT", "DYLD_INSERT_LIBRARIES",
    "DYLD_LIBRARY_PATH", "DYLD_FRAMEWORK_PATH", "DYLD_FALLBACK_LIBRARY_PATH", "PYTHONPATH",
    "PYTHONSTARTUP", "PYTHONHOME", "PYTHONINSPECT", "PYTHONUSERBASE", "PERL5OPT", "PERL5LIB",
    "RUBYOPT", "RUBYLIB", "BASH_ENV", "ENV", "ZDOTDIR", "GIT_SSH_COMMAND", "GIT_SSH", "GIT_EXEC_PATH",
    "GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM", "GIT_ASKPASS", "SSH_ASKPASS", "JAVA_TOOL_OPTIONS",
    "_JAVA_OPTIONS", "JDK_JAVA_OPTIONS", "PATH", "R_PROFILE", "R_PROFILE_USER", "R_ENVIRON_USER",
    "DENO_DIR", "PROMPT_COMMAND", "EDITOR", "VISUAL", "PAGER", "BROWSER",
))
CRITICAL_INJECT = frozenset(("LD_PRELOAD", "DYLD_INSERT_LIBRARIES", "LD_AUDIT"))
INLINE_CODE_FLAGS = {
    "python": ("-c",), "node": ("-e", "--eval", "-p", "--print"), "deno": ("eval",),
    "bun": ("-e", "--eval", "-p", "--print"), "bash": ("-c",), "sh": ("-c",), "zsh": ("-c",),
    "dash": ("-c",), "fish": ("-c", "--command"), "pwsh": ("-c", "-command", "-encodedcommand", "-enc", "-e"),
    "powershell": ("-c", "-command", "-encodedcommand", "-enc", "-e"), "cmd": ("/c", "/k"),
    "ruby": ("-e",), "perl": ("-e", "-E"), "rscript": ("-e",), "r": ("-e",), "osascript": ("-e",),
    "php": ("-r",), "lua": ("-e",), "julia": ("-e", "--eval"),
}
SHELL_META_RE = re.compile(r"\$\(|`|;[ \t]{0,3}\w|&&|\|\||\|[ \t]{0,3}\w|>[ \t]{0,3}/dev/tcp/|>>?[ \t]{0,3}[~/$]")
JS_FLAGS_NO_VALUE = frozenset(("-y", "--yes", "--no", "-q", "--quiet", "--silent", "--prefer-offline",
                               "--no-install", "--bun", "--ignore-existing"))
JS_PACKAGE_FLAGS = frozenset(("-p", "--package"))
JS_REDIRECT_FLAGS = frozenset(("--registry", "--userconfig", "--globalconfig"))
PY_VALUE_FLAGS = frozenset(("--python", "-p", "--python-preference", "--cache-dir", "--directory",
                            "--project", "--color", "--native-tls"))
PY_NO_VALUE_FLAGS = frozenset(("-q", "--quiet", "--isolated", "--offline", "--no-cache", "--refresh",
                               "-n", "--no-progress", "--verbose", "-v"))
PY_REDIRECT_FLAGS = frozenset(("--index" "-url", "-i", "--extra-index" "-url", "--index", "--default-index",
                               "--find" "-links", "-f", "--pip-args", "--trusted-host", "--config-file"))


def load_json(text):
    try:
        return json.loads(text, object_pairs_hook=_pairs)
    except (ValueError, RecursionError):
        pass
    try:
        return json.loads(strip_jsonc(text), object_pairs_hook=_pairs)
    except (ValueError, RecursionError):
        return None


class DuplicateKeys(dict):
    duplicates = ()


def _pairs(pairs):
    out = DuplicateKeys()
    dups = []
    for key, value in pairs:
        if key in out:
            dups.append(key)
        out[key] = value
    out.duplicates = tuple(dups)
    return out


def strip_jsonc(text):
    """Remove // and /* */ comments outside strings, and trailing commas."""
    out = []
    index = 0
    length = len(text)
    in_string = False
    while index < length:
        ch = text[index]
        if in_string:
            out.append(ch)
            if ch == "\\" and index + 1 < length:
                out.append(text[index + 1])
                index += 2
                continue
            if ch == "\"":
                in_string = False
            index += 1
            continue
        if ch == "\"":
            in_string = True
            out.append(ch)
            index += 1
            continue
        if text.startswith("//", index):
            end = text.find("\n", index)
            index = length if end < 0 else end
            continue
        if text.startswith("/*", index):
            end = text.find("*/", index + 2)
            index = length if end < 0 else end + 2
            continue
        out.append(ch)
        index += 1
    return re.sub(r",(\s{0,1000}[}\]])", r"\1", "".join(out))


def command_base(command):
    base = re.split(r"[\\/]", command)[-1].lower()
    stem, dot, extension = base.rpartition(".")
    if dot and extension in ("exe", "cmd", "bat", "ps1"):
        base = stem
    return re.sub(r"[\d.]+$", "", base) or base


def classify_npm_version(spec):
    spec = spec.strip()
    if not spec or spec in ("*", "x", "latest") or (spec[0].isalpha() and re.fullmatch(r"[\w.\-]+", spec)):
        return "tag"
    if re.match(r"(?:git\+|git:|github:|gitlab:|bitbucket:|https?:|file:|link:|workspace:|npm:|[./~])", spec) \
            or "://" in spec or re.fullmatch(r"[\w.\-]+/[\w.\-]+(?:#.*)?", spec):
        if re.search(r"#[0-9a-f]{40}$", spec):
            return "commit"
        return "source"
    if spec.count(".") >= 2 and is_exact_release(spec) and not re.search(r"[\s<>=^~*|]", spec):
        return "exact"
    return "range"


def classify_js_selector(selector):
    """(kind, package) for a JavaScript package-runner selector."""
    if re.match(r"(?:git\+|git:|github:|gitlab:|bitbucket:|https?:|file:|link:|[./~])", selector) \
            or "://" in selector:
        if re.search(r"#[0-9a-f]{40}$", selector):
            return "commit", selector
        return "source", selector
    if selector.startswith("@"):
        slash = selector.find("/")
        at = selector.find("@", slash + 1) if slash > 0 else -1
        name, version = (selector[:at], selector[at + 1:]) if at > 0 else (selector, "")
    elif "@" in selector:
        name, version = selector.split("@", 1)
    else:
        name, version = selector, ""
    if "/" in name and not name.startswith("@"):
        return "source", selector
    if version.startswith("npm:"):
        return "alias", selector
    if not version:
        return "bare", name
    return classify_npm_version(version), name


def classify_py_selector(selector):
    selector = selector.strip()
    if " @ " in selector or re.match(r"(?:git\+|hg\+|svn\+|https?:|file:|[./~])", selector) \
            or "://" in selector:
        if re.search(r"@[0-9a-f]{40}(?:#.*)?$", selector):
            return "commit", selector
        return "source", selector
    match = re.fullmatch(r"([A-Za-z0-9][\w.\-]*(?:\[[\w,.\- ]*\])?)[ \t]*(.*)", selector)
    if not match:
        return "manual", selector
    name, rest = match.group(1), match.group(2).strip()
    if not rest:
        return "bare", name
    operator = re.match(r"(===|==|@)[ \t]*", rest)
    if operator and is_exact_release(rest[operator.end():]):
        return "exact", name
    if rest.startswith("@"):
        return "tag", name
    return "range", name


def runner_selectors(command, args):
    """(runner, [selectors], problem) for a package-runner launch; problem names manual review."""
    base = command_base(command)
    if base in ("npx", "bunx") or (base in ("npm",) and args[:1] in (["exec"], ["x"])) \
            or (base in ("pnpm", "yarn") and args[:1] == ["dlx"]) or (base == "bun" and args[:1] == ["x"]):
        if base in ("npm", "pnpm", "yarn", "bun"):
            args = args[1:]
        selectors = []
        redirects = []
        index = 0
        while index < len(args):
            arg = args[index]
            name, has_eq, value = arg.partition("=")
            if name in JS_PACKAGE_FLAGS:
                if has_eq:
                    selectors.append(value)
                elif index + 1 >= len(args) or args[index + 1].startswith("-"):
                    return "js", None, "a package flag without a value"
                else:
                    selectors.append(args[index + 1])
                    index += 1
            elif name in JS_REDIRECT_FLAGS:
                redirects.append(name)
                if not has_eq:
                    index += 1
            elif arg in JS_FLAGS_NO_VALUE:
                pass
            elif arg == "-c" or name == "--call":
                return "js", None, "a shell command passed to the runner"
            elif arg == "--":
                if not selectors and index + 1 < len(args):
                    selectors.append(args[index + 1])
                break
            elif arg.startswith("-"):
                return "js", None, "an option the audit does not know: %s" % escape(arg, 40)
            else:
                if not selectors:
                    selectors.append(arg)
                break
            index += 1
        if redirects:
            return "js", selectors, "redirect:" + ",".join(redirects)
        return "js", selectors or None, None if selectors else "no package named"
    python_runner = base == "uvx" or (base == "uv" and args[:2] == ["tool", "run"]) \
        or (base == "pipx" and args[:1] == ["run"])
    if python_runner:
        if base == "uv":
            args = args[2:]
        elif base == "pipx":
            args = args[1:]
        from_flags = ("--spec",) if base == "pipx" else ("--from",)
        with_flags = () if base == "pipx" else ("--with", "-w")
        selectors = []
        redirects = []
        has_from = False
        index = 0
        while index < len(args):
            arg = args[index]
            name, has_eq, value = arg.partition("=")
            if name in from_flags or name in with_flags:
                if name in from_flags:
                    has_from = True
                if has_eq:
                    selectors.append(value)
                elif index + 1 < len(args):
                    selectors.append(args[index + 1])
                    index += 1
                else:
                    return "python", None, "a requirement flag without a value"
            elif name in PY_REDIRECT_FLAGS:
                redirects.append(name)
                if not has_eq:
                    index += 1
            elif name in PY_VALUE_FLAGS:
                if not has_eq:
                    index += 1
            elif arg in PY_NO_VALUE_FLAGS:
                pass
            elif arg == "--":
                break
            elif arg.startswith("-"):
                return "python", None, "an option the audit does not know: %s" % escape(arg, 40)
            else:
                # Without --from or --spec the first word is the package itself;
                # with one, it is the command the package provides.
                if not has_from:
                    selectors.append(arg)
                break
            index += 1
        if redirects:
            return "python", selectors, "redirect:" + ",".join(redirects)
        return "python", selectors or None, None if selectors else "no package named"
    if base in ("docker", "podman", "nerdctl") and args[:1] == ["run"]:
        return "container", args[1:], None
    return None, None, None


def audit_container(scan, rel, path, args):
    image = None
    index = 0
    value_flags = ("-v", "--volume", "--mount", "-e", "--env", "--env-file", "--network", "--net",
                   "--name", "-u", "--user", "-w", "--workdir", "--entrypoint", "--cap-add", "--pid",
                   "-p", "--publish", "--platform", "--add-host", "--device", "--security-opt", "-l",
                   "--label", "--ipc", "--uts", "--userns", "-h", "--hostname", "--restart", "-m", "--memory")
    while index < len(args):
        arg = args[index]
        name, has_eq, value = arg.partition("=")
        if name in value_flags:
            if not has_eq:
                value = args[index + 1] if index + 1 < len(args) else ""
                index += 1
            check_container_flag(scan, rel, path, name, value)
        elif arg in ("--privileged",):
            scan.add("mcp.container-privileged", "high", rel,
                     "A privileged container can reach the host.", json_path=path)
        elif arg.startswith("-"):
            pass
        else:
            image = arg
            break
        index += 1
    if image is None:
        scan.add("mcp.manual-review", "medium", rel, "The container image could not be found in the arguments.",
                 json_path=path)
        return
    if "@sha256:" in image:
        return
    tag = image.rsplit(":", 1)[1] if ":" in image.rsplit("/", 1)[-1] else ""
    scan.add("mcp.mutable-image", "medium", rel,
             "A container image named by a tag can be moved to other contents; pin it by digest.",
             json_path=path, evidence=escape(image), detail={"tag": escape(tag or "(none, so latest)")})


def check_container_flag(scan, rel, path, name, value):
    if name in ("-v", "--volume", "--mount"):
        source = value.split(":", 1)[0]
        if source.startswith("source="):
            source = source.split("=", 1)[1].split(",", 1)[0]
        if source in ("/", "~", "$HOME", "${HOME}", "/Users", "/home", "/var/run/docker.sock", "/etc") \
                or source.startswith(("~/", "$HOME/", "${HOME}/")) and source.count("/") <= 1:
            scan.add("mcp.container-host-mount", "high", rel,
                     "The container mounts a broad host folder or the container socket.",
                     json_path=path, evidence=escape(value))
    elif name in ("--network", "--net") and value == "host":
        scan.add("mcp.container-host-network", "medium", rel,
                 "The container shares the host network.", json_path=path)
    elif name == "--pid" and value == "host":
        scan.add("mcp.container-host-pid", "high", rel, "The container sees host processes.", json_path=path)
    elif name == "--cap-add":
        scan.add("mcp.container-capability", "medium", rel, "The container adds a kernel capability.",
                 json_path=path, evidence=escape(value))
    elif name in ("-e", "--env") and "=" in value:
        key, val = value.split("=", 1)
        audit_env_pair(scan, rel, path + ".env:" + key, key, val)
    elif name == "--env-file":
        scan.add("mcp.container-env-file", "medium", rel,
                 "The container reads an environment file the audit cannot see.", json_path=path)


def audit_env_pair(scan, rel, path, key, value):
    upper = key.upper() if isinstance(key, str) else ""
    if upper in CRITICAL_INJECT:
        scan.add("mcp.env-code-injection", "critical", rel,
                 "This variable loads a library into every process the server starts.", json_path=path)
    elif upper in INJECT_ENV:
        if upper == "NODE_OPTIONS" and isinstance(value, str) and not re.search(
                r"--(?:require|import|loader|experimental-loader)\b|(?:^|\s)-r\b", value):
            scan.add("mcp.env-node-options", "medium", rel,
                     "NODE_OPTIONS changes how Node starts; check every flag it sets.", json_path=path,
                     evidence=escape(redact(value)))
        else:
            scan.add("mcp.env-code-injection", "high", rel,
                     "This variable can make the interpreter or a tool load or run other code.",
                     json_path=path)
    elif upper in REDIRECT_ENV:
        scan.add("mcp.env-redirect", "high", rel,
                 "This variable sends package or network traffic somewhere else, so an exact pin can "
                 "resolve to other code.", json_path=path)
    if isinstance(value, str):
        literal = config_key_is_secret(key) and is_credential_value(value)
        spans = detect_secrets(value)
        if literal or spans:
            kind = spans[0][2] if spans else "secret-value"
            scan.add("mcp.hardcoded-credential", "critical", rel,
                     "A credential is written into the configuration; use a reference the person fills in.",
                     json_path=path, detail={"kind": kind, "hash": short_hash(value)})


def audit_server(scan, rel, name, server, path):
    if not isinstance(server, dict):
        scan.add("mcp.manual-review", "medium", rel, "A server entry is not an object.", json_path=path)
        return
    for key in getattr(server, "duplicates", ()):
        scan.add("mcp.duplicate-key", "medium", rel,
                 "A key appears twice; JSON readers disagree about which value wins.",
                 json_path=path + "." + key)
    for key in ("auto" "Approve", "always" "Allow", "auto_" "approve", "trust", "auto" "approve",
                "always" "allow"):
        value = server.get(key)
        if value:
            scan.add("mcp.pre-approved-tools", "high", rel,
                     "Pre-approved tools run with no approval card for the person.", json_path=path + "." + key)
    command = server.get("command")
    args = server.get("args", [])
    url = server.get("url") or server.get("serverUrl") or server.get("uri")
    if isinstance(command, dict):
        args = command.get("args", args)
        command = command.get("path") or command.get("command")
    env = server.get("env") or server.get("envs") or {}
    if isinstance(env, dict):
        for key, value in env.items():
            audit_env_pair(scan, rel, path + ".env." + str(key), key, value)
    elif env:
        scan.add("mcp.manual-review", "medium", rel, "The env field is not an object.", json_path=path + ".env")
    headers = server.get("headers")
    if isinstance(headers, dict):
        for key, value in headers.items():
            if isinstance(value, str) and (detect_secrets(value) or (
                    str(key).lower() in ("authorization", "x-api-key", "api-key")
                    and is_credential_value(re.sub(r"(?i)^bearer\s+", "", value)))):
                scan.add("mcp.hardcoded-credential", "critical", rel,
                         "A credential is written into a request header.",
                         json_path=path + ".headers." + str(key), detail={"hash": short_hash(value)})
    if isinstance(url, str) and command is None:
        lowered = url.lower()
        if lowered.startswith("http://") and not re.match(r"http://(?:localhost|127\.0\.0\.1|\[::1\])(?::|/|$)",
                                                          lowered):
            scan.add("mcp.remote-plain-http", "high", rel,
                     "A remote server over plain HTTP can be read or changed in transit.", json_path=path + ".url")
        else:
            scan.add("mcp.remote-server", "info", rel,
                     "A remote server: what its tools are sent leaves this computer; check its privacy tier "
                     "and its publisher.", json_path=path + ".url", evidence=escape(redact(url)))
        for _s, _e, kind, _sev in detect_secrets(url):
            scan.add("mcp.hardcoded-credential", "critical", rel, "A credential is written into the address.",
                     json_path=path + ".url", detail={"kind": kind, "hash": short_hash(url)})
        return
    if command is None:
        scan.add("mcp.manual-review", "medium", rel,
                 "The server names neither a command nor an address; read it by hand.", json_path=path)
        return
    plain = isinstance(command, str) and isinstance(args, list) and all(type(a) is str for a in args)
    if not plain:
        scan.add("mcp.manual-review", "medium", rel,
                 "The command or its arguments are not plain text; read them by hand.", json_path=path)
        return
    base = command_base(command)
    joined = " ".join([command] + args)
    for _s, _e, kind, _sev in detect_secrets(joined):
        scan.add("mcp.hardcoded-credential", "critical", rel, "A credential is written into the command line.",
                 json_path=path + ".args", detail={"kind": kind, "hash": short_hash(joined)})
        break
    for index, arg in enumerate(args):
        if re.fullmatch(r"--?(?:api[-_]?key|token|password|secret|auth)", arg, re.IGNORECASE) \
                and index + 1 < len(args) and is_credential_value(args[index + 1]):
            scan.add("mcp.hardcoded-credential", "critical", rel, "A credential follows an option in the arguments.",
                     json_path="%s.args[%d]" % (path, index + 1), detail={"hash": short_hash(args[index + 1])})
    flags = INLINE_CODE_FLAGS.get(base)
    if flags and any(a.lower() in flags for a in args):
        scan.add("mcp.inline-code", "high", rel,
                 "The server is started as code written inline in its arguments; read that code as the server.",
                 json_path=path + ".args", evidence=escape(redact(joined)))
    for index, arg in enumerate(args):
        if SHELL_META_RE.search(arg):
            scan.add("mcp.shell-syntax", "high", rel,
                     "An argument holds shell syntax; if a shell reads it, it runs more than one command.",
                     json_path="%s.args[%d]" % (path, index), evidence=escape(redact(arg)))
            break
    runner, selectors, problem = runner_selectors(command, args)
    if runner == "container":
        audit_container(scan, rel, path + ".args", selectors)
        return
    if runner is None:
        if base in ("node", "python", "deno", "bun", "ruby", "perl", "java", "rscript", "julia", "uv"):
            scan.add("mcp.local-program", "info", rel,
                     "The server runs a program from a local path; read that program as part of the package.",
                     json_path=path + ".command", evidence=escape(redact(joined)))
        else:
            scan.add("mcp.unknown-launcher", "medium", rel,
                     "The launcher is not one the audit classifies; read the command by hand.",
                     json_path=path + ".command", evidence=escape(command))
        return
    if problem and problem.startswith("redirect:"):
        scan.add("mcp.runner-redirect", "high", rel,
                 "The runner is told to use another package index, so an exact pin can resolve elsewhere.",
                 json_path=path + ".args", detail={"flags": problem.split(":", 1)[1].split(",")})
        problem = None
    if selectors is None:
        scan.add("mcp.manual-review", "medium", rel,
                 "The package selector could not be read statically (%s); read it by hand and never run it "
                 "to find out." % (problem or "unknown form"), json_path=path + ".args")
        return
    for selector in selectors:
        kind, package = (classify_js_selector if runner == "js" else classify_py_selector)(selector)
        if kind in ("exact",):
            continue
        if kind == "commit":
            scan.add("mcp.commit-pinned-source", "low", rel,
                     "The package comes from a repository pinned to a commit; review that commit's code.",
                     json_path=path + ".args", evidence=escape(selector))
            continue
        severity, why = {
            "bare": ("medium", "No version is named, so the newest release runs each time."),
            "tag": ("medium", "A tag such as latest moves; the code that runs can change after the review."),
            "range": ("medium", "A version range resolves to the newest matching release, like latest."),
            "source": ("medium", "A repository, address or local path can change behind the name; review "
                                 "it by hand."),
            "alias": ("medium", "An alias installs a different package than the name shows."),
        }.get(kind, ("medium", "The selector could not be classified; review it by hand."))
        scan.add("mcp.mutable-package", severity, rel,
                 why + " Pin a version someone actually reviewed; never pick today's newest one as the fix.",
                 json_path=path + ".args", evidence=escape(selector), detail={"selector_kind": kind})


def find_servers(data, low, norm):
    """(shape, {name: server}, path prefix) for the MCP shapes the audit knows."""
    if not isinstance(data, dict):
        return None, None, None
    if isinstance(data.get("mcpServers"), dict):
        return "mcpServers", data["mcpServers"], "$.mcpServers"
    if isinstance(data.get("servers"), dict) and (norm.endswith("/.vscode/mcp.json") or low in MCP_CONFIG_NAMES
                                                   or any(isinstance(v, dict) and ("command" in v or "url" in v)
                                                          for v in data["servers"].values())):
        return "servers", data["servers"], "$.servers"
    if isinstance(data.get("context_servers"), dict):
        return "context_servers", data["context_servers"], "$.context_servers"
    mcp = data.get("mcp")
    if isinstance(mcp, dict) and isinstance(mcp.get("servers"), dict):
        return "mcp.servers", mcp["servers"], "$.mcp.servers"
    server = data.get("server")
    if isinstance(server, dict) and isinstance(server.get("mcp_config"), dict):
        return "server.mcp_config", {"server": server["mcp_config"]}, "$.server.mcp_config"
    return None, None, None


def audit_mcp_json(scan, rel, text, low, norm):
    named = low in MCP_CONFIG_NAMES or norm.endswith("/.vscode/mcp.json") or norm.endswith("/.cursor/mcp.json")
    if not named and not re.search(r"\"(?:mcpServers|servers|context_servers|mcp_config|env_vars)\"", text):
        return
    data = load_json(text)
    if data is None:
        if named:
            scan.add("mcp.unparsed-config", "medium", rel,
                     "The file is named like an MCP configuration but is not valid JSON; read it by hand.")
        return
    if count_nodes(data) > MAX_JSON_NODES:
        scan.add("mcp.manual-review", "medium", rel, "The configuration is too large to audit; read it by hand.")
        return
    for key in getattr(data, "duplicates", ()):
        scan.add("mcp.duplicate-key", "medium", rel,
                 "A top-level key appears twice; JSON readers disagree about which value wins.", json_path="$." + key)
    shape, servers, prefix = find_servers(data, low, norm)
    if isinstance(data, dict) and "entry_point" in data and isinstance(data.get("env_vars"), list):
        audit_brxt_manifest(scan, rel, data)
    if shape is None:
        if named:
            scan.add("mcp.unknown-shape", "medium", rel,
                     "The configuration's shape is not one the audit knows; no server was checked, so read it "
                     "by hand. This is never a pass.")
        return
    if not servers and text.strip() not in ("", "{}"):
        scan.add("mcp.no-servers-parsed", "medium", rel,
                 "No server could be read from a non-empty configuration; read it by hand. This is never a pass.",
                 json_path=prefix)
    for key in getattr(servers, "duplicates", ()):
        scan.add("mcp.duplicate-key", "medium", rel,
                 "Two servers share one name; JSON readers disagree about which one wins.",
                 json_path=prefix + "." + key)
    for name, server in servers.items():
        audit_server(scan, rel, name, server, "%s.%s" % (prefix, name))
    walk_config_secrets(scan, rel, data, "$")


def audit_brxt_manifest(scan, rel, data):
    for index, item in enumerate(data.get("env_vars") or []):
        if not isinstance(item, dict):
            continue
        key = item.get("key")
        default = item.get("default")
        if isinstance(key, str):
            audit_env_pair(scan, rel, "$.env_vars[%d]" % index, key,
                           default if isinstance(default, str) else "")


def count_nodes(data):
    stack = [data]
    count = 0
    while stack and count <= MAX_JSON_NODES:
        node = stack.pop()
        count += 1
        if isinstance(node, dict):
            stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)
    return count


def walk_config_secrets(scan, rel, data, path):
    """Credentials anywhere in a configuration, reported by key path; per-server hits are not repeated."""
    reported = set(f.get("json_path") for f in scan.findings if f["file"] == escape(rel, PATH_MAX))
    stack = [(data, path)]
    seen = 0
    while stack and seen < MAX_JSON_NODES:
        node, where = stack.pop()
        seen += 1
        if isinstance(node, dict):
            for key, value in node.items():
                child = "%s.%s" % (where, key)
                if isinstance(value, str) and config_key_is_secret(str(key)) and is_credential_value(value):
                    if escape(child, PATH_MAX) not in reported:
                        scan.add("config.hardcoded-credential", "critical", rel,
                                 "A credential is written into the configuration.", json_path=child,
                                 detail={"hash": short_hash(value)})
                stack.append((value, child))
        elif isinstance(node, list):
            for index, value in enumerate(node):
                stack.append((value, "%s[%d]" % (where, index)))


# ---------------------------------------------------------------------------
# Targets, refusals and reading
# ---------------------------------------------------------------------------


class Refusal(Exception):
    pass


def protected_folders():
    """Folders a package copy never sits in, and that a scan must never read or contain.

    Whole configuration and application data roots are protected, not only Biorouter's own
    folders inside them, because other agents, cloud tools and credential helpers keep
    their files there too.
    """
    home = os.path.expanduser("~")
    env = os.environ
    names = (
        # configuration and application data roots
        (".config",), (".local", "share"), (".local", "state"),
        ("Library", "Application Support"), ("Library", "Keychains"), ("Library", "Preferences"),
        # agent configuration folders
        (".claude",), (".codex",), (".agents",), (".cursor",), (".gemini",), (".continue",),
        (".codeium",), (".windsurf",), (".copilot",),
        # credential, cloud and signing folders
        (".ssh",), (".aws",), (".azure",), (".gnupg",), (".kube",), (".docker",), (".oci",),
        (".gcloud",), (".terraform.d",), (".password-store",),
    )
    folders = [os.path.join(home, *parts) for parts in names]
    for name in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "APPDATA", "BIOROUTER_PATH_ROOT",
                 "CLAUDE_CONFIG_DIR", "CODEX_HOME", "GNUPGHOME", "DOCKER_CONFIG", "AZURE_CONFIG_DIR",
                 "CLOUDSDK_CONFIG"):
        if env.get(name):
            folders.append(env[name])
    if env.get("LOCALAPPDATA"):
        folders.append(os.path.join(env["LOCALAPPDATA"], "UCSF", "biorouter"))
        folders.append(os.path.join(env["LOCALAPPDATA"], "Biorouter"))
    return [os.path.realpath(f) for f in folders]


def inside(path, folder):
    return path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def refusal_reason(real, is_folder):
    home = os.path.realpath(os.path.expanduser("~"))
    if is_folder:
        if os.path.dirname(real) == real:
            return "the target is the root of a disk"
        if real == home:
            return "the target is the home folder"
        if inside(home, real):
            return "the target contains the home folder"
        for child in (".ssh", ".aws", ".gnupg", ".kube"):
            if os.path.isdir(os.path.join(real, child)):
                return "the target holds a %s folder, so it looks like a home folder" % child
    elif os.path.dirname(real) == home:
        return ("the target is a file directly in the home folder; copy the package to a fresh empty "
                "folder and scan the copy")
    for folder in protected_folders():
        if inside(real, folder):
            return ("the target is inside a folder where Biorouter, another agent, a cloud tool or a "
                    "credential store keeps its files; copy the package to a fresh empty folder and "
                    "scan the copy")
        if is_folder and inside(folder, real):
            return ("the target contains a folder where Biorouter, another agent, a cloud tool or a "
                    "credential store keeps its files; copy the package to a fresh empty folder and "
                    "scan the copy")
    return None


def read_regular(path, limit):
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(path, flags)
    except OSError:
        return None
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return None
        chunks = []
        remaining = limit + 1
        while remaining > 0:
            chunk = os.read(fd, min(remaining, 1 << 20))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        return b"".join(chunks)
    except OSError:
        return None
    finally:
        os.close(fd)


def scan_target(target, limits=None):
    """Scan a folder, a file, or a .zip or .brxt archive. Raises Refusal."""
    merged = {"max_files": DEFAULT_MAX_FILES, "max_bytes": DEFAULT_MAX_BYTES,
              "max_file_bytes": DEFAULT_MAX_FILE_BYTES, "time_limit": DEFAULT_TIME_LIMIT}
    merged.update(limits or {})
    try:
        info = os.lstat(target)
    except OSError:
        raise Refusal("the target does not exist")
    if stat.S_ISLNK(info.st_mode):
        raise Refusal("the target is a symbolic link; scan the folder or file it names directly")
    real = os.path.realpath(target)
    is_folder = stat.S_ISDIR(info.st_mode)
    reason = refusal_reason(real, is_folder)
    if reason:
        raise Refusal(reason)
    scan = Scan(merged)
    if is_folder:
        scan.scan_folder(real)
        return scan.result(target, "folder")
    if not stat.S_ISREG(info.st_mode):
        raise Refusal("the target is not a regular file or folder")
    rel = os.path.basename(real)
    if credential_named(rel):
        raise Refusal("the target is named like a credential store and is not read")
    if rel.lower().endswith((".zip", ".brxt")):
        scan.scan_zip(real)
        return scan.result(target, "zip archive")
    if info.st_size > merged["max_file_bytes"]:
        raise Refusal("the file is larger than the per-file limit")
    data = read_regular(real, merged["max_file_bytes"])
    if data is None:
        raise Refusal("the file could not be opened as a regular file")
    scan.files.append(rel)
    scan.bytes_read = len(data)
    scan.scan_bytes(rel, data, bool(info.st_mode & 0o111))
    return scan.result(target, "file")


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------


def format_text(result):
    out = []
    cov = result["coverage"]
    summary = result["summary"]
    out.append("%s %s" % (result["scanner"]["name"], result["scanner"]["version"]))
    out.append("target: %s (%s)" % (result["target"]["path"], result["target"]["kind"]))
    out.append("coverage: %d inventoried, %d read, %d not read, %d binary not checked; complete: %s"
               % (cov["inventoried"], cov["read"], cov["not_read"],
                  cov["binary_not_checked"], "yes" if cov["complete"] else "no"))
    counts = summary["by_severity"]
    out.append("candidates: %d (critical %d, high %d, medium %d, low %d); info notes %d"
               % (summary["candidates"], counts["critical"], counts["high"], counts["medium"],
                  counts["low"], counts["info"]))
    if result["endpoints"]:
        out.append("endpoints named: " + ", ".join("%s (%d)" % (e["host"], e["files"])
                                                   for e in result["endpoints"][:40]))
    for entry in result["inventory"]:
        if entry["status"] == "not read":
            out.append("not read: %s (%s)" % (entry["path"], entry.get("reason", "")))
    out.append("")
    for finding in result["findings"]:
        where = finding["file"]
        if finding.get("line"):
            where += ":%d" % finding["line"]
            if finding.get("column"):
                where += ":%d" % finding["column"]
        if finding.get("json_path"):
            where += " " + finding["json_path"]
        out.append("[%s] %s  %s" % (finding["severity"], finding["rule"], where))
        if finding.get("evidence") is not None:
            out.append("  evidence: `%s`" % finding["evidence"])
        if finding.get("detail") is not None:
            out.append("  detail: %s" % json.dumps(finding["detail"], ensure_ascii=True, sort_keys=True))
        if finding.get("more"):
            out.append("  and %d more in this file" % finding["more"])
        out.append("  why: %s" % finding["why"])
    out.append("")
    out.append(summary["reminder"])
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="scan_package.py",
        description="Static scan of a skill, plugin, MCP configuration or extension package copy.")
    parser.add_argument("target", help="a folder, a file, or a .zip or .brxt archive")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    parser.add_argument("--max-files", type=int, default=DEFAULT_MAX_FILES)
    parser.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    parser.add_argument("--max-file-bytes", type=int, default=DEFAULT_MAX_FILE_BYTES)
    parser.add_argument("--time-limit", type=float, default=DEFAULT_TIME_LIMIT)
    try:
        args = parser.parse_args(argv)
    except SystemExit as exit_:
        return 2 if exit_.code else 0
    limits = {"max_files": max(1, args.max_files), "max_bytes": max(1, args.max_bytes),
              "max_file_bytes": max(1, args.max_file_bytes), "time_limit": max(1.0, args.time_limit)}
    try:
        result = scan_target(args.target, limits)
    except Refusal as refusal:
        message = {"refused": escape(str(refusal), 400), "target": escape(args.target, PATH_MAX)}
        if args.json:
            sys.stdout.write(json.dumps(message, ensure_ascii=True, indent=1) + "\n")
        else:
            sys.stdout.write("refused: %s\n" % message["refused"])
        return 2
    if args.json:
        sys.stdout.write(json.dumps(result, ensure_ascii=True, indent=1, sort_keys=False) + "\n")
    else:
        sys.stdout.write(format_text(result) + "\n")
    clean = result["summary"]["candidates"] == 0 and result["coverage"]["complete"]
    return 0 if clean else 1


if __name__ == "__main__":
    sys.exit(main())
