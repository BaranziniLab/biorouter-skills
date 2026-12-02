#!/usr/bin/env python3
"""Convert an article-class LaTeX file to Typst, conservatively. Standard library only, no network.

Part of the latex-manuscript-workbench skill. This is Biorouter's own converter, written
from the Typst documentation and the LaTeX-to-Typst mapping tables the skill's
references carry. It converts the common core and leaves everything else in place as
a marked comment, so nothing is dropped silently:

    /* TODO(latex2typst): \\somecommand{...} */

It never runs TeX or Typst, never follows \\input outside the project folder, and
refuses to overwrite its output file.

  python3 -I latex2typst.py main.tex -o main.typ [--project DIR] [--strict] [--report]

--strict exits 1 when anything was left as a TODO. --report prints what was left.
Exit codes: 0 converted, 1 converted with TODOs under --strict, 2 bad usage.
"""
import argparse
import os
import re
import sys

GREEK = {"alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta", "theta", "iota", "kappa", "lambda", "mu", "nu", "xi",
         "pi", "rho", "sigma", "tau", "upsilon", "phi", "chi", "psi", "omega", "Gamma", "Delta", "Theta", "Lambda", "Xi",
         "Pi", "Sigma", "Upsilon", "Phi", "Psi", "Omega"}
MATH_WORDS = {
    "varepsilon": "epsilon.alt", "vartheta": "theta.alt", "varphi": "phi.alt", "varrho": "rho.alt", "varsigma": "sigma.alt",
    "infty": "infinity", "partial": "partial", "nabla": "nabla", "cdot": "dot", "cdots": "dots.c", "ldots": "dots.h", "dots": "dots.h",
    "vdots": "dots.v", "ddots": "dots.down", "times": "times", "div": "div", "pm": "plus.minus", "mp": "minus.plus",
    "leq": "<=", "le": "<=", "geq": ">=", "ge": ">=", "neq": "!=", "ne": "!=", "approx": "approx", "sim": "tilde.op",
    "equiv": "equiv", "propto": "prop", "ll": "<<", "gg": ">>", "in": "in", "notin": "in.not", "subset": "subset",
    "subseteq": "subset.eq", "supset": "supset", "cup": "union", "cap": "sect", "emptyset": "emptyset", "forall": "forall",
    "exists": "exists", "neg": "not", "land": "and", "lor": "or", "to": "->", "rightarrow": "->", "leftarrow": "<-",
    "Rightarrow": "=>", "Leftarrow": "<=", "Leftrightarrow": "<=>", "leftrightarrow": "<->", "mapsto": "|->", "implies": "==>",
    "iff": "<==>", "mid": "|", "sum": "sum", "prod": "product", "int": "integral", "oint": "integral.cont", "lim": "lim",
    "sin": "sin", "cos": "cos", "tan": "tan", "log": "log", "ln": "ln", "exp": "exp", "max": "max", "min": "min", "sup": "sup",
    "inf": "inf", "det": "det", "dim": "dim", "arg": "arg", "ker": "ker", "Pr": "Pr", "gcd": "gcd", "top": "top", "bot": "bot",
    "perp": "perp", "angle": "angle", "circ": "compose", "star": "star", "ell": "ell", "hbar": "planck.reduce", "quad": "quad",
    "qquad": "wide", ",": "thin", ";": "med", ":": "med", "!": "", " ": "space", "langle": "angle.l", "rangle": "angle.r",
    "lfloor": "floor.l", "rfloor": "floor.r", "lceil": "ceil.l", "rceil": "ceil.r", "lVert": "‖", "rVert": "‖", "|": "‖",
    "{": "{", "}": "}", "%": "%", "&": "&", "_": "_", "#": "#", "$": "dollar", "langle": "angle.l", "rangle": "angle.r",
    "prime": "'", "ast": "ast", "oplus": "plus.circle", "otimes": "times.circle", "wedge": "and", "vee": "or", "dagger": "dagger",
    "Re": "Re", "Im": "Im", "ldotp": ".", "colon": ":", "backslash": "backslash", "setminus": "without", "varnothing": "emptyset",
}
BLACKBOARD = {"R": "RR", "N": "NN", "Z": "ZZ", "Q": "QQ", "C": "CC", "P": "PP", "E": "EE", "H": "HH", "F": "FF"}
SECTION = {"section": 1, "subsection": 2, "subsubsection": 3, "paragraph": 4, "subparagraph": 5}
CITE_NAMES = ("cite", "citep", "citet", "citealp", "citealt", "citeauthor", "citeyear", "parencite", "textcite", "autocite", "footcite", "Cite", "Citep", "Citet")
REF_NAMES = ("ref", "eqref", "autoref", "cref", "Cref", "vref", "pageref")
DROP = {"centering", "noindent", "clearpage", "newpage", "bigskip", "medskip", "smallskip", "hfill", "vfill", "raggedright", "raggedleft",
        "small", "footnotesize", "normalsize", "large", "Large", "LARGE", "tiny", "scriptsize", "protect", "relax", "sloppy", "fussy",
        "printbibliography", "tableofcontents", "listoffigures", "listoftables", "linewidth", "textwidth"}


def slurp(path, mode="r", **kw):
    with open(path, mode, **kw) as fh:
        return fh.read()


class Converter:
    def __init__(self, project=None):
        self.project = project
        self.todos = []
        self.uses_numbered_eq = False
        self.meta = {"title": None, "author": None, "date": None}
        self.bib = None
        self.bib_style = None
        self.line = 1

    # ------------------------------------------------------------- helpers
    def todo(self, what):
        self.todos.append(what)
        return "/* TODO(latex2typst): %s */" % what.replace("*/", "* /")

    @staticmethod
    def group(s, i):
        """s[i] == '{'. Return (inner, index after the closing brace)."""
        depth = 0
        j = i
        while j < len(s):
            c = s[j]
            if c == "\\":
                j += 2
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return s[i + 1:j], j + 1
            j += 1
        return s[i + 1:], len(s)

    @staticmethod
    def optional(s, i):
        j = i
        while j < len(s) and s[j] in " \t":
            j += 1
        if j < len(s) and s[j] == "[":
            k = s.find("]", j)
            if k > 0:
                return s[j + 1:k], k + 1
        return None, i

    def args(self, s, i, n):
        out = []
        for _ in range(n):
            while i < len(s) and s[i] in " \t\n":
                i += 1
            if i < len(s) and s[i] == "{":
                a, i = self.group(s, i)
                out.append(a)
            else:
                out.append("")
        return out, i

    @staticmethod
    def esc(t):
        t = t.replace("\\", "\\\\")
        for ch, rep in (("#", "\\#"), ("@", "\\@"), ("*", "\\*"), ("_", "\\_"), ("`", "\\`"), ("<", "\\<"), ("[", "\\["), ("]", "\\]"), ("$", "\\$")):
            t = t.replace(ch, rep)
        return t

    # --------------------------------------------------------------- math
    def math(self, s):
        out = []
        i = 0
        n = len(s)

        def word(w):
            out.append((" " if out and out[-1] not in "( _^" else "") + w + " ")

        while i < n:
            c = s[i]
            if c == "\\":
                m = re.match(r"\\([A-Za-z]+|.)", s[i:])
                name = m.group(1)
                i += len(m.group(0))
                if name in ("left", "right", "big", "Big", "bigg", "Bigg", "bigl", "bigr", "Bigl", "Bigr", "displaystyle", "textstyle", "nonumber", "notag", "limits", "nolimits"):
                    if name in ("left", "right", "bigl", "bigr", "Bigl", "Bigr", "big", "Big", "bigg", "Bigg"):
                        # a delimiter follows; "\left." is an invisible one
                        if i < n and s[i] == ".":
                            i += 1
                        elif i < n and s[i] == "\\" and s[i + 1:i + 2] in ("{", "}", "|"):
                            pass
                    continue
                if name == "\\":
                    out.append(" \\ ")
                    continue
                if name in GREEK:
                    word(name)
                    continue
                if name == "frac" or name == "dfrac" or name == "tfrac":
                    (a, b), i = self.args(s, i, 2)
                    out.append("frac(%s, %s)" % (self.math(a).strip(), self.math(b).strip()))
                    continue
                if name == "binom":
                    (a, b), i = self.args(s, i, 2)
                    out.append("binom(%s, %s)" % (self.math(a).strip(), self.math(b).strip()))
                    continue
                if name == "sqrt":
                    opt, i = self.optional(s, i)
                    (a,), i = self.args(s, i, 1)
                    out.append("root(%s, %s)" % (self.math(opt).strip(), self.math(a).strip()) if opt else "sqrt(%s)" % self.math(a).strip())
                    continue
                if name in ("mathbb", "mathbf", "boldsymbol", "bm", "mathrm", "mathcal", "mathit", "mathsf", "mathtt", "mathfrak", "operatorname", "text", "textrm", "textit", "textbf", "mbox", "hat", "bar", "tilde", "vec", "dot", "ddot", "overline", "underline", "widehat", "widetilde", "overrightarrow", "mathscr"):
                    (a,), i = self.args(s, i, 1)
                    inner = a.strip()
                    if name == "mathbb":
                        out.append(" " + (BLACKBOARD[inner] if inner in BLACKBOARD else "bb(%s)" % self.math(inner).strip()) + " ")
                    elif name in ("mathbf", "boldsymbol", "bm", "textbf"):
                        out.append(" bold(%s) " % self.math(inner).strip())
                    elif name in ("mathrm", "textrm", "operatorname"):
                        out.append(' upright(%s) ' % (self.math(inner).strip() if len(inner) == 1 else '"%s"' % inner.replace('"', '\\"')))
                    elif name in ("text", "mbox", "textit"):
                        out.append(' "%s" ' % inner.replace("\\", "\\\\").replace('"', '\\"'))
                    elif name in ("mathcal", "mathscr"):
                        out.append(" cal(%s) " % self.math(inner).strip())
                    elif name == "mathfrak":
                        out.append(" frak(%s) " % self.math(inner).strip())
                    elif name in ("mathsf",):
                        out.append(" sans(%s) " % self.math(inner).strip())
                    elif name in ("mathtt",):
                        out.append(" mono(%s) " % self.math(inner).strip())
                    elif name == "mathit":
                        out.append(" italic(%s) " % self.math(inner).strip())
                    else:
                        fn = {"hat": "hat", "widehat": "hat", "bar": "macron", "overline": "overline", "underline": "underline", "tilde": "tilde", "widetilde": "tilde", "vec": "arrow", "overrightarrow": "arrow", "dot": "dot", "ddot": "dot.double"}[name]
                        out.append(" %s(%s) " % (fn, self.math(inner).strip()))
                    continue
                if name == "label":
                    (a,), i = self.args(s, i, 1)
                    out.append("\x00LABEL:%s\x00" % a.strip())
                    continue
                if name in ("begin", "end"):
                    (env,), i = self.args(s, i, 1)
                    if name == "begin" and env in ("matrix", "pmatrix", "bmatrix", "vmatrix", "cases"):
                        k = s.find("\\end{%s}" % env, i)
                        body = s[i:k]
                        i = k + len("\\end{%s}" % env)
                        rows = [r for r in re.split(r"\\\\", body) if r.strip()]
                        if env == "cases":
                            out.append(" cases(" + ", ".join(self.math(r.replace("&", " quad ")).strip() for r in rows) + ") ")
                        else:
                            delim = {"matrix": "none", "pmatrix": "\"(\"", "bmatrix": "\"[\"", "vmatrix": "\"|\""}[env]
                            out.append(" mat(delim: %s, " % delim + "; ".join(", ".join(self.math(c).strip() for c in r.split("&")) for r in rows) + ") ")
                    else:
                        out.append(self.todo("math environment %s" % env))
                    continue
                if name in MATH_WORDS:
                    w = MATH_WORDS[name]
                    if w:
                        word(w)
                    continue
                out.append(" " + self.todo("math command \\" + name) + " ")
                continue
            if c in "_^":
                out.append(c)
                i += 1
                while i < n and s[i] == " ":
                    i += 1
                if i < n and s[i] == "{":
                    inner, i = self.group(s, i)
                    out.append("(" + self.math(inner).strip() + ")")
                elif i < n and s[i] == "\\":
                    m = re.match(r"\\([A-Za-z]+|.)", s[i:])
                    sub = self.math(m.group(0))
                    i += len(m.group(0))
                    out.append("(" + sub.strip() + ")")
                elif i < n:
                    out.append(s[i])
                    i += 1
                continue
            if c == "{":
                inner, i = self.group(s, i)
                out.append("(" + self.math(inner).strip() + ")")
                continue
            if c.isalpha():
                m = re.match(r"[A-Za-z]+", s[i:])
                run = m.group(0)
                i += len(run)
                out.append(" ".join(run) + (" " if i < n and (s[i].isalpha() or s[i] == "\\") else ""))
                continue
            if c == "&":
                out.append(" & ")
            elif c == "~":
                out.append(" ")
            elif c in "'":
                out.append("'")
            elif c == "|":
                out.append(" | ")
            else:
                out.append(c)
            i += 1
        res = "".join(out)
        res = re.sub(r"[ \t]+", " ", res)
        res = re.sub(r"\s+([_^])", r"\1", res)
        res = re.sub(r"\s+,", ",", res)
        return res

    def display_math(self, body, label_from_env=None):
        m = self.math(body)
        labels = re.findall(r"\x00LABEL:([^\x00]*)\x00", m)
        m = re.sub(r"\x00LABEL:[^\x00]*\x00", "", m)
        lines = [ln.strip() for ln in m.split("\n")]
        text = " ".join(l for l in lines if l)
        text = re.sub(r"\s+", " ", text).strip()
        lab = "".join(" <%s>" % l for l in labels)
        return "$ %s $%s" % (text, lab)

    # ------------------------------------------------------------- inline text
    def text(self, s):
        out = []
        i = 0
        n = len(s)
        while i < n:
            c = s[i]
            if c == "\\":
                m = re.match(r"\\([A-Za-z]+\*?|.)", s[i:], re.S)
                name = m.group(1)
                i += len(m.group(0))
                base = name.rstrip("*")
                if name in ("%", "&", "{", "}"):
                    out.append(name)
                elif name in ("#", "$", "_", "@"):
                    out.append("\\" + name)
                elif name == "\\":
                    out.append(" \\\n")
                elif name == " " or name == ",":
                    out.append(" ")
                elif name == "-":
                    pass
                elif name == "ldots" or name == "dots":
                    out.append("...")
                elif name == "and":
                    out.append(", ")
                elif name == "LaTeX":
                    out.append("LaTeX")
                elif name == "TeX":
                    out.append("TeX")
                elif name == "today":
                    out.append("#datetime.today().display()")
                elif name in DROP:
                    pass
                elif base in SECTION:
                    opt, i = self.optional(s, i)
                    (title,), i = self.args(s, i, 1)
                    lvl = SECTION[base]
                    if name.endswith("*"):
                        out.append("\n#heading(level: %d, numbering: none)[%s]" % (lvl, self.text(title).strip()))
                    elif lvl <= 3:
                        out.append("\n%s %s" % ("=" * lvl, self.text(title).strip()))
                    else:
                        out.append("\n#heading(level: %d, numbering: none)[%s]" % (lvl, self.text(title).strip()))
                elif name == "label":
                    (a,), i = self.args(s, i, 1)
                    # attach to the element just written
                    if out:
                        out[-1] = out[-1].rstrip()
                    out.append(" <%s>" % a.strip())
                elif name in REF_NAMES:
                    (a,), i = self.args(s, i, 1)
                    keys = [k.strip() for k in a.split(",") if k.strip()]
                    parts = []
                    for k in keys:
                        nxt = s[i:i + 1]
                        parts.append("#ref(<%s>)" % k if (nxt.isalnum() or nxt == "_") else "@%s" % k)
                    out.append(" ".join(parts))
                    if name == "pageref":
                        self.todo("\\pageref{%s}: Typst needs a page query" % a)
                elif name in CITE_NAMES:
                    pre, i = self.optional(s, i)
                    post, i2 = self.optional(s, i)
                    if post is not None:
                        i = i2
                    (a,), i = self.args(s, i, 1)
                    keys = [k.strip() for k in a.split(",") if k.strip()]
                    sup = post if post is not None else pre
                    if name in ("citet", "textcite", "Citet", "citeauthor"):
                        form = 'form: "author"' if name == "citeauthor" else 'form: "prose"'
                        out.append(" ".join("#cite(<%s>, %s)" % (k, form) for k in keys))
                    elif name == "citeyear":
                        out.append(" ".join("#cite(<%s>, form: \"year\")" % k for k in keys))
                    else:
                        cites = []
                        for j, k in enumerate(keys):
                            if sup and j == len(keys) - 1:
                                cites.append("@%s[%s]" % (k, self.text(sup).strip().replace("]", "\\]")))
                            else:
                                cites.append("@%s" % k)
                        out.append(" ".join(cites))
                elif name in ("textbf", "emph", "textit", "underline", "textsc", "textsuperscript", "textsubscript", "textrm", "textsf", "uline", "textnormal", "mbox", "hbox"):
                    (a,), i = self.args(s, i, 1)
                    inner = self.text(a)
                    fn = {"textbf": "strong", "emph": "emph", "textit": "emph", "underline": "underline", "uline": "underline", "textsc": "smallcaps",
                          "textsuperscript": "super", "textsubscript": "sub"}.get(name)
                    out.append("#%s[%s]" % (fn, inner) if fn else inner)
                elif name == "texttt":
                    (a,), i = self.args(s, i, 1)
                    out.append('#raw("%s")' % a.replace("\\", "\\\\").replace('"', '\\"'))
                elif name == "footnote":
                    (a,), i = self.args(s, i, 1)
                    out.append("#footnote[%s]" % self.text(a).strip())
                elif name == "url":
                    (a,), i = self.args(s, i, 1)
                    out.append('#link("%s")' % a.replace('"', '%22'))
                elif name == "href":
                    (u, t), i = self.args(s, i, 2)
                    out.append('#link("%s")[%s]' % (u.replace('"', '%22'), self.text(t)))
                elif name == "title":
                    (a,), i = self.args(s, i, 1)
                    self.meta["title"] = self.text(a).strip()
                elif name == "author":
                    (a,), i = self.args(s, i, 1)
                    self.meta["author"] = self.text(re.sub(r"\s*\\and\s*", ", ", a)).strip()
                elif name == "date":
                    (a,), i = self.args(s, i, 1)
                    self.meta["date"] = self.text(a).strip() or None
                elif name == "maketitle":
                    out.append("\x00TITLE\x00")
                elif name == "bibliographystyle":
                    (a,), i = self.args(s, i, 1)
                    self.bib_style = a.strip()
                elif name == "bibliography":
                    (a,), i = self.args(s, i, 1)
                    files = [f.strip() + ("" if f.strip().endswith(".bib") else ".bib") for f in a.split(",") if f.strip()]
                    self.bib = files
                    arg = '"%s"' % files[0] if len(files) == 1 else "(%s)" % ", ".join('"%s"' % f for f in files)
                    note = "" if not self.bib_style else " // LaTeX style %s: choose a CSL style" % self.bib_style
                    out.append("\n#bibliography(%s)%s\n" % (arg, note))
                elif name == "includegraphics":
                    opt, i = self.optional(s, i)
                    (a,), i = self.args(s, i, 1)
                    out.append(self.image(a, opt))
                elif name in ("usepackage", "documentclass", "RequirePackage"):
                    opt, i = self.optional(s, i)
                    (a,), i = self.args(s, i, 1)
                elif name in ("newcommand", "renewcommand", "providecommand", "DeclareMathOperator", "newtheorem", "def"):
                    (a, b), i = self.args(s, i, 2)
                    out.append(self.todo("macro \\%s %s: port it by hand as a Typst function or show rule" % (name, a)))
                elif name in ("vspace", "hspace"):
                    (a,), i = self.args(s, i, 1)
                    out.append("#%s(%s)" % ("v" if name == "vspace" else "h", a.strip()))
                elif name in ("item",):
                    out.append("\x00ITEM\x00")
                elif name == "begin":
                    (env,), i = self.args(s, i, 1)
                    k = self.find_end(s, i, env)
                    body, i = s[i:k[0]], k[1]
                    out.append(self.environment(env, body))
                else:
                    # unknown command: keep its arguments' text, mark it
                    if i < n and s[i] == "{":
                        a, i = self.group(s, i)
                        out.append(self.todo("\\%s{...}" % name) + self.text(a))
                    else:
                        out.append(self.todo("\\" + name))
            elif c == "$":
                if s[i:i + 2] == "$$":
                    k = s.find("$$", i + 2)
                    body = s[i + 2:k]
                    i = k + 2
                    out.append("\n" + self.display_math(body) + "\n")
                else:
                    k = i + 1
                    while k < n and not (s[k] == "$" and s[k - 1] != "\\"):
                        k += 1
                    body = s[i + 1:k]
                    i = k + 1
                    out.append("$" + self.math(body).strip() + "$")
            elif c == "~":
                out.append("~")
                i += 1
            elif c == "{" or c == "}":
                i += 1
            elif s.startswith("``", i):
                out.append('"'); i += 2
            elif s.startswith("''", i):
                out.append('"'); i += 2
            elif c == "%":
                k = s.find("\n", i)
                k = n if k < 0 else k
                out.append("//" + s[i + 1:k])
                i = k
            elif c in "#@*_`<[]":
                out.append("\\" + c)
                i += 1
            else:
                out.append(c)
                i += 1
        return "".join(out)

    def find_end(self, s, i, env):
        depth = 1
        pat = re.compile(r"\\(begin|end)\{%s\}" % re.escape(env))
        for m in pat.finditer(s, i):
            depth += 1 if m.group(1) == "begin" else -1
            if depth == 0:
                return m.start(), m.end()
        return len(s), len(s)

    # --------------------------------------------------------------- images
    def image(self, name, opts):
        name = name.strip()
        path = name
        if self.project and not os.path.splitext(name)[1]:
            for ext in (".pdf", ".png", ".jpg", ".jpeg", ".svg"):
                for d in ("", "figures/", "figs/", "images/"):
                    if os.path.isfile(os.path.join(self.project, d + name + ext)):
                        path = d + name + ext
                        break
                else:
                    continue
                break
        if not os.path.splitext(path)[1]:
            self.todo("image %s has no extension; Typst needs the full file name" % name)
        width = ""
        if opts:
            m = re.search(r"width\s*=\s*([0-9.]+)\s*\\(?:linewidth|textwidth|columnwidth)", opts)
            if m:
                width = ", width: %d%%" % round(float(m.group(1)) * 100)
            else:
                m = re.search(r"width\s*=\s*([0-9.]+)\s*(cm|mm|in|pt)", opts)
                if m:
                    width = ", width: %s%s" % (m.group(1), m.group(2))
        return 'image("%s"%s)' % (path, width)

    # --------------------------------------------------------- environments
    def environment(self, env, body):
        base = env.rstrip("*")
        if base in ("equation", "align", "gather", "multline", "eqnarray", "flalign"):
            if not env.endswith("*"):
                self.uses_numbered_eq = True
            text = self.display_math(body)
            return "\n" + text + "\n"
        if env == "abstract":
            return "\n#align(center)[#strong[Abstract]]\n#block(inset: (x: 2em))[%s]\n" % self.text(body).strip()
        if env in ("itemize", "enumerate", "description"):
            return "\n" + self.list_block(env, body, 0) + "\n"
        if env in ("figure", "figure*"):
            return self.figure(body)
        if env in ("table", "table*"):
            return self.float_table(body)
        if env == "tabular":
            return self.tabular(body)
        if env in ("verbatim", "lstlisting", "minted"):
            return "\n```\n%s\n```\n" % body.strip("\n")
        if env in ("quote", "quotation"):
            return "\n#quote(block: true)[%s]\n" % self.text(body).strip()
        if env in ("center",):
            return "\n#align(center)[%s]\n" % self.text(body).strip()
        if env in ("document",):
            return self.text(body)
        return "\n// TODO(latex2typst): environment %s kept as plain text\n%s%s" % (env, self.text(body), self.todo("environment " + env))

    def list_block(self, env, body, depth):
        items = re.split(r"\\item\b", body)[1:]
        lines = []
        for it in items:
            term = None
            if env == "description":
                opt, rest = self.optional(it, 0)
                if opt is not None:
                    term, it = opt, it[rest:]
            # nested lists
            nested = []

            def grab(m):
                nested.append(m.group(0))
                return ""
            it = re.sub(r"\\begin\{(itemize|enumerate|description)\}.*?\\end\{\1\}", grab, it, flags=re.S)
            txt = re.sub(r"\s+", " ", self.text(it)).strip()
            pad = "  " * depth
            if env == "itemize":
                lines.append("%s- %s" % (pad, txt))
            elif env == "enumerate":
                lines.append("%s+ %s" % (pad, txt))
            else:
                lines.append("%s/ %s: %s" % (pad, self.text(term or "").strip(), txt))
            for nb in nested:
                m = re.match(r"\\begin\{(itemize|enumerate|description)\}(.*)\\end\{\1\}", nb, re.S)
                lines.append(self.list_block(m.group(1), m.group(2), depth + 1))
        return "\n".join(lines)

    def figure(self, body):
        cap = lab = None
        m = re.search(r"\\caption\s*(?:\[[^\]]*\])?\s*\{", body)
        if m:
            cap, _ = self.group(body, m.end() - 1)
        m = re.search(r"\\label\s*\{([^}]*)\}", body)
        if m:
            lab = m.group(1).strip()
        imgs = [self.image(m.group(2), m.group(1)) for m in re.finditer(r"\\includegraphics\*?\s*(?:\[([^\]]*)\])?\s*\{([^}]*)\}", body)]
        if not imgs:
            return "\n" + self.todo("figure without \\includegraphics (tikz or other); redraw it, for example with CeTZ") + "\n"
        if len(imgs) > 1:
            self.todo("figure with %d images: arranged one under the other; use a grid for side by side" % len(imgs))
        content = ", ".join(imgs)
        inner = ("#grid(columns: %d, %s)" % (len(imgs), content)) if len(imgs) > 1 else content
        return "\n#figure(\n  %s,\n  caption: [%s],\n)%s\n" % (inner, self.text(cap or "").strip(), " <%s>" % lab if lab else "")

    def float_table(self, body):
        cap = lab = None
        m = re.search(r"\\caption\s*(?:\[[^\]]*\])?\s*\{", body)
        if m:
            cap, _ = self.group(body, m.end() - 1)
        m = re.search(r"\\label\s*\{([^}]*)\}", body)
        if m:
            lab = m.group(1).strip()
        m = re.search(r"\\begin\{tabular\}(.*?)\\end\{tabular\}", body, re.S)
        if not m:
            return "\n" + self.todo("table without a tabular") + "\n"
        tab = self.tabular(m.group(1), wrap=False).lstrip("#")
        return "\n#figure(\n  %s,\n  caption: [%s],\n  kind: table,\n)%s\n" % (tab, self.text(cap or "").strip(), " <%s>" % lab if lab else "")

    def tabular(self, body, wrap=True):
        spec, i = self.args(body, 0, 1)
        body = body[i:]
        cols = re.sub(r"[|@{}!<>]|\{[^}]*\}", "", spec[0])
        aligns = [{"l": "left", "c": "center", "r": "right", "p": "left", "m": "left", "b": "left", "X": "left"}.get(ch, "left") for ch in cols if ch in "lcrpmbX"]
        n = len(aligns) or 1
        rules = r"\\(hline|toprule|midrule|bottomrule)\b"
        rows = re.split(r"\\\\", body)
        cells, pieces = 0, []
        for r in rows:
            had_rule = bool(re.search(rules, r))
            r2 = re.sub(rules, "", r)
            r2 = re.sub(r"\\cmidrule(\([^)]*\))?\{[^}]*\}", "", r2)
            if had_rule:
                pieces.append("table.hline()")
            if not r2.strip():
                continue
            if re.search(r"\\multicolumn|\\multirow", r2):
                pieces.append(self.todo("multicolumn or multirow: use table.cell(colspan:, rowspan:)"))
            for c in r2.split("&"):
                pieces.append("[%s]" % re.sub(r"\s+", " ", self.text(c)).strip())
        al = "(" + ", ".join(aligns) + ")" if aligns else "left"
        tbl = "#table(\n    columns: %d,\n    align: %s,\n    %s,\n  )" % (n, al, ",\n    ".join(pieces))
        return tbl if not wrap else "\n" + tbl + "\n"

    # ----------------------------------------------------------- the document
    def convert(self, src):
        preamble_m = re.search(r"\\begin\{document\}", src)
        pre = src[:preamble_m.start()] if preamble_m else ""
        body = src[preamble_m.end():] if preamble_m else src
        endm = re.search(r"\\end\{document\}", body)
        if endm:
            body = body[:endm.start()]
        head = []
        cls = re.search(r"\\documentclass\s*(?:\[([^\]]*)\])?\s*\{([^}]*)\}", pre)
        opts = (cls.group(1) or "") if cls else ""
        size = re.search(r"(\d+)pt", opts)
        paper = "us-letter" if "letterpaper" in opts or not cls else "a4" if "a4paper" in opts else None
        margin = re.search(r"\\usepackage\s*\[[^\]]*margin\s*=\s*([^,\]]+)[^\]]*\]\s*\{geometry\}", pre)
        page = []
        if paper:
            page.append('paper: "%s"' % paper)
        if margin:
            page.append("margin: %s" % margin.group(1).strip())
        if cls and cls.group(2) not in ("article", "report"):
            head.append(self.todo("document class %s: reproduce it with a Typst template" % cls.group(2)))
        if "twocolumn" in opts:
            page.append("columns: 2")
        if page:
            head.append("#set page(%s)" % ", ".join(page))
        head.append("#set text(size: %spt)" % (size.group(1) if size else "10"))
        head.append("#set par(justify: true)")
        head.append('#set heading(numbering: "1.1")')
        pkgs = re.findall(r"\\usepackage\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}", pre)
        known = {"amsmath", "amssymb", "amsfonts", "graphicx", "hyperref", "geometry", "booktabs", "natbib", "inputenc", "fontenc", "cleveref", "xcolor", "url", "caption", "mathtools", "amsthm", "microtype", "biblatex", "babel", "lmodern", "subcaption"}
        for grp in pkgs:
            for p in grp.split(","):
                p = p.strip()
                if p and p not in known:
                    head.append(self.todo("package %s has no automatic equivalent" % p))
        # preamble commands that set metadata or define macros
        self.text(pre)
        text = self.text(body)
        text = re.sub(r"[ \t]+\n", "\n", text)
        # Typst's @label already writes the supplement ("Figure 1"), so a word in front of it would be printed twice
        text = re.sub(r"\b(?:Figures?|Figs?\.|Tables?|Sections?|Secs?\.|Equations?|Eqs?\.|Theorems?|Lemmas?|Propositions?|Corollar(?:y|ies)|Appendix)~(@[\w:.\-]*\w)", r"\1", text)
        title = ""
        if "\x00TITLE\x00" in text:
            parts = []
            if self.meta["title"]:
                parts.append("#text(size: 17pt, weight: \"bold\")[%s]" % self.meta["title"])
            if self.meta["author"]:
                parts.append(self.meta["author"])
            if self.meta["date"]:
                parts.append(self.meta["date"])
            title = "#align(center)[\n  %s\n]\n" % " \\\n  ".join(parts)
            text = text.replace("\x00TITLE\x00", "\n" + title)
        if self.uses_numbered_eq:
            head.append('#set math.equation(numbering: "(1)")')
        # list items inside text() (a stray \item outside a list) are left visible
        text = text.replace("\x00ITEM\x00", "- ")
        text = re.sub(r"\n{3,}", "\n\n", text).strip("\n") + "\n"
        return "\n".join(head) + "\n\n" + text


def main(argv=None):
    ap = argparse.ArgumentParser(description="Conservative LaTeX to Typst converter")
    ap.add_argument("input")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--project", help="folder to look in for extension-less image names")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--report", action="store_true")
    args = ap.parse_args(argv)
    if os.path.exists(args.output):
        print("refused: %s exists" % args.output)
        return 2
    src = slurp(args.input, encoding="utf-8", errors="replace")
    conv = Converter(args.project or os.path.dirname(os.path.abspath(args.input)))
    out = conv.convert(src)
    with open(args.output, "x", encoding="utf-8") as fh:
        fh.write(out)
    if args.report or conv.todos:
        print("left for you: %d item(s)" % len(conv.todos))
        for t in conv.todos:
            print("  - " + t)
    else:
        print("converted with nothing left over; compile it with typst to check")
    return 1 if (args.strict and conv.todos) else 0


if __name__ == "__main__":
    sys.exit(main())
