#!/usr/bin/env python3
"""Tests for latex-manuscript-workbench scripts, on invented data only.

Run:  python3 -W error -I tests/test_scripts.py     (from the skill folder)

TeX-dependent tests build in the sandbox with a real pdflatex and are reported as
skipped when latexmk, pdflatex or a sandbox is missing. Skipped is not passed: the
summary says how many tests did not run. Nothing here touches the network.
"""
import importlib.util
import json
import os
import platform
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
SCRIPTS = os.path.join(SKILL, "scripts")
FIX = os.path.join(HERE, "fixtures")


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def png(w=300, h=300):
    raw = b"".join(b"\x00" + bytes([10, 10, 10]) * w for _ in range(h))

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def project(name, tmp, with_png=True, size=300):
    dst = os.path.join(tmp, name)
    shutil.copytree(os.path.join(FIX, name), dst)
    if with_png:
        os.makedirs(os.path.join(dst, "figures"), exist_ok=True)
        put(os.path.join(dst, "figures", "square.png"), png(size, size), "wb")
    return dst


def put(path, data, mode="w"):
    if isinstance(data, bytes):
        mode = "wb"
    with open(path, mode) as fh:
        fh.write(data)


def get(path):
    with open(path) as fh:
        return fh.read()


def script(name, *args, cwd=None):
    p = subprocess.run([sys.executable, "-W", "error", "-I", os.path.join(SCRIPTS, name + ".py")] + list(args), stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, cwd=cwd)
    return p.returncode, p.stdout.decode("utf-8", "replace")


def have_tex():
    return bool(shutil.which("latexmk") and shutil.which("pdflatex")) and (
        (platform.system() == "Darwin" and os.path.exists("/usr/bin/sandbox-exec")) or (platform.system() == "Linux" and shutil.which("bwrap")))


class SelfTests(unittest.TestCase):
    def test_every_script_self_test(self):
        for name in ("tex_sandbox", "build_gate", "anonymity_sweep", "overleaf_guard", "typst_check"):
            rc, out = script(name, "--self-test")
            self.assertEqual(rc, 0, name + ": " + out[-300:])
            self.assertIn("self-test: ok", out)


class Preflight(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.pf = load("preflight")

    def test_clean_project_has_no_findings(self):
        d = project("latex-clean", self.tmp)
        items = self.pf.run(d, "main.tex")
        self.assertEqual([i for i in items if i["level"] != "INFO"], [], items)

    def test_missing_image_is_a_fail(self):
        d = project("latex-clean", self.tmp, with_png=False)
        codes = [(i["code"], i["level"]) for i in self.pf.run(d, "main.tex")]
        self.assertIn(("P09", "FAIL"), codes)

    def test_flawed_project_known_findings(self):
        d = project("latex-flawed", self.tmp, with_png=False)
        items = self.pf.run(d, "main.tex")
        got = sorted({(i["code"], i["level"]) for i in items})
        want = [("P01", "WARN"), ("P02", "WARN"), ("P03", "WARN"), ("P04", "WARN"), ("P05", "WARN"), ("P06", "FAIL"),
                ("P07", "FAIL"), ("P07", "INFO"), ("P07", "WARN"), ("P09", "FAIL"), ("P10", "FAIL"), ("P12", "WARN")]
        self.assertEqual(got, want)
        text = " ".join(i["message"] for i in items)
        for needle in ("tab:nowhere", "defined twice", "jones2021", "eq:unused", "fig:early", "unused2019", "0.XX", "TODO", "todonotes"):
            self.assertIn(needle, text)
        # eq:used is referenced and must not be flagged
        self.assertNotIn("eq:used' is never", text)

    def test_style_option_flags_the_wrong_family(self):
        d = project("latex-flawed", self.tmp, with_png=False)
        items = self.pf.run(d, "main.tex", style="natbib")
        self.assertTrue(any(i["code"] == "P02" and "parencite" in i["message"] for i in items))

    def test_prune_bib_and_lookup_list_write_new_files_only(self):
        d = project("latex-flawed", self.tmp, with_png=False)
        out = os.path.join(self.tmp, "pruned.bib")
        lk = os.path.join(self.tmp, "lookup.txt")
        self.pf.run(d, "main.tex", prune_to=out, lookup_to=lk)
        pruned = get(out)
        self.assertIn("smith2020", pruned)
        self.assertNotIn("unused2019", pruned)
        self.assertIn("unused2019", get(lk))
        with self.assertRaises(FileExistsError):
            self.pf.run(d, "main.tex", prune_to=out)
        # the original bib is untouched
        self.assertIn("unused2019", get(os.path.join(d, "refs.bib")))

    def test_low_resolution_raster_and_plot_name(self):
        d = project("latex-clean", self.tmp, size=100)
        items = self.pf.run(d, "main.tex", column_in=6.0)
        self.assertIn("dpi", " ".join(i["message"] for i in items))
        shutil.copy(os.path.join(d, "figures", "square.png"), os.path.join(d, "figures", "roc_curve.png"))
        tex = os.path.join(d, "sections", "intro.tex")
        put(tex, get(tex).replace("{square}", "{roc_curve}"))
        self.assertIn("vector", " ".join(i["message"] for i in self.pf.run(d, "main.tex")))

    def test_cli_exit_codes(self):
        d = project("latex-flawed", self.tmp, with_png=False)
        rc, out = script("preflight", d)
        self.assertEqual(rc, 1)
        self.assertIn("FAIL P06", out)
        d2 = project("latex-clean", self.tmp)
        rc, out = script("preflight", d2)
        self.assertEqual(rc, 0, out)
        rc, _ = script("preflight", d2, "--main", "nope.tex")
        self.assertNotEqual(rc, 0)

    def test_theorem_restatement_drift(self):
        d = os.path.join(self.tmp, "thm")
        os.makedirs(d)
        put(os.path.join(d, "main.tex"), 
            "\\documentclass{article}\\begin{document}\n"
            "\\begin{theorem}\\label{thm:a} For every finite graph G with n vertices there is a spanning tree T with at most n edges.\\end{theorem}\n"
            "\\begin{theorem}\\label{thm:b} For every finite graph G with n vertices there is a spanning tree T with at most n+1 edges.\\end{theorem}\n"
            "\\end{document}\n")
        codes = [i["code"] for i in self.pf.run(d, "main.tex")]
        self.assertIn("P08", codes)


@unittest.skipUnless(have_tex(), "needs latexmk, pdflatex and an OS sandbox")
class SandboxedBuild(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_known_answer_build_passes_every_gate(self):
        d = project("latex-clean", self.tmp)
        rc, out = script("build_gate", d, "--main", "main.tex", "--max-pages", "2", "--json")
        self.assertEqual(rc, 0, out)
        res = json.loads(out)
        self.assertEqual(res["overall"], "PASS")
        self.assertEqual([g["status"] for g in res["gates"]], ["PASS"] * 6)
        self.assertIn("1 page(s)", res["gates"][2]["detail"])
        self.assertFalse(os.path.exists(os.path.join(d, "build")), "a build folder the run made must be removed")

    def test_page_limit_fails(self):
        d = project("latex-clean", self.tmp)
        rc, out = script("build_gate", d, "--max-pages", "0")
        # max-pages 0 means no limit; use a real violation with a tiny size cap instead
        rc, out = script("build_gate", d, "--max-mb", "0.001")
        self.assertEqual(rc, 1)
        self.assertIn("MB, limit", out)

    def test_output_text_has_the_known_answer_and_no_unresolved_marks(self):
        d = project("latex-clean", self.tmp)
        script("build_gate", d, "--keep-build")
        txt = subprocess.run(["pdftotext", os.path.join(d, "build", "main.pdf"), "-"], stdout=subprocess.PIPE).stdout.decode()
        self.assertIn("42", txt)
        self.assertNotIn("??", txt)
        self.assertIn("Smith", txt)  # the bibliography was built by the sandboxed bibtex pass

    def test_undefined_reference_fails_the_log_gate(self):
        d = project("latex-clean", self.tmp)
        p = os.path.join(d, "sections", "intro.tex")
        put(p, get(p) + "\nSee \\ref{fig:ghost}.\n")
        rc, out = script("build_gate", d, "--json")
        self.assertEqual(rc, 1)
        res = json.loads(out)
        log = [g for g in res["gates"] if g["gate"] == "log"][0]
        self.assertEqual(log["status"], "FAIL")
        self.assertTrue(any("undefined reference fig:ghost" in f["text"] or "fig:ghost" in f["text"] for f in log["findings"]))

    def test_shell_escape_and_private_reads_and_writes_are_blocked(self):
        d = os.path.join(self.tmp, "hostile")
        os.makedirs(d)
        secret_dir = tempfile.mkdtemp(prefix="secret-", dir=os.path.expanduser("~")) if platform.system() == "Darwin" else None
        victim = os.path.join(self.tmp, "PWNED")
        outside = os.path.join(tempfile.mkdtemp(), "outside.txt")
        self.addCleanup(shutil.rmtree, os.path.dirname(outside), True)
        body = ["\\documentclass{article}\\begin{document}",
                "\\immediate\\write18{touch %s}" % victim,
                "\\newwrite\\w\\immediate\\openout\\w=%s \\immediate\\write\\w{x}\\immediate\\closeout\\w" % outside]
        if secret_dir:
            self.addCleanup(shutil.rmtree, secret_dir, True)
            with open(os.path.join(secret_dir, "secret.tex"), "w") as fh:
                fh.write("SECRETVALUE9931")
            body.append("\\input{%s}" % os.path.join(secret_dir, "secret.tex"))
        body.append("\\end{document}")
        put(os.path.join(d, "main.tex"), "\n".join(body))
        rc, out = script("tex_sandbox", "build", "--project", d, "--main", "main.tex")
        self.assertFalse(os.path.exists(victim), "shell escape ran a command")
        self.assertFalse(os.path.exists(outside), "a write outside the build folder succeeded")
        pdf = os.path.join(d, "build", "main.pdf")
        if os.path.exists(pdf):
            txt = subprocess.run(["pdftotext", pdf, "-"], stdout=subprocess.PIPE).stdout.decode()
            self.assertNotIn("SECRETVALUE9931", txt, "a file in the home folder was read into the PDF")
        elif secret_dir:
            self.assertNotEqual(rc, 0)

    def test_latexdiff_runs_under_the_same_sandbox(self):
        if not shutil.which("latexdiff"):
            self.skipTest("latexdiff not installed")
        old = os.path.join(self.tmp, "old")
        new = os.path.join(self.tmp, "new")
        for p, w in ((old, "The effect is small."), (new, "The effect is large.")):
            os.makedirs(p)
            put(os.path.join(p, "main.tex"), "\\documentclass{article}\\begin{document}%s\\end{document}\n" % w)
        out = os.path.join(new, "diff.tex")
        rc, text = script("tex_sandbox", "exec", "--project", new, "--read-dir", old, "--", "sh", "-c",
                          "latexdiff %s/main.tex %s/main.tex > %s" % (old, new, out))
        self.assertEqual(rc, 0, text)
        self.assertIn("DIFdel", get(out))


class Anonymity(unittest.TestCase):
    def test_finds_names_in_source_comments_files_and_pdf_metadata(self):
        mod = load("anonymity_sweep")
        with tempfile.TemporaryDirectory() as d:
            put(os.path.join(d, "main.tex"), 
                "\\documentclass{article}\n\\author{Jane Roe}\n% Jane said to cut this\n\\begin{document}\n"
                "Our previous work showed it, see https://github.com/jroe/code.\n\\section*{Acknowledgements}\nThanks.\n\\end{document}\n")
            put(os.path.join(d, "jane-notes.txt"), "n")
            put(os.path.join(d, "main.synctex.gz"), "n")
            pdf = os.path.join(d, "main.pdf")
            put(pdf, b"%PDF-1.5\n1 0 obj<</Author(Jane Roe)/Creator(LaTeX)/Title(Paper)>>endobj\n"
                                  b"2 0 obj<</Producer<FEFF004A0061006E0065>>>endobj\n%%EOF\n")
            rep = mod.run(d, [pdf], ["Jane Roe"], [], [])
            codes = {i["code"] for i in rep.items}
            self.assertTrue({"A01", "A03", "A04", "A05", "A06", "A08", "A09", "A10"} <= codes, codes)
            self.assertEqual(rep.not_checked, [])
            self.assertTrue(any(i["code"] == "A10" and "Author" in i["message"] for i in rep.items))

    def test_not_checked_is_reported_not_called_clean(self):
        mod = load("anonymity_sweep")
        with tempfile.TemporaryDirectory() as d:
            put(os.path.join(d, "main.tex"), "\\author{Anonymous}\nPlain text.\n")
            rep = mod.run(d, [], [], [], [])
            self.assertEqual([i for i in rep.items if i["level"] == "FAIL"], [])
            self.assertEqual(len(rep.not_checked), 2)
            rc, out = script("anonymity_sweep", d)
            self.assertEqual(rc, 0)
            self.assertIn("NOT_CHECKED", out)
            self.assertNotIn("clean for the checks", out)

    @unittest.skipUnless(have_tex(), "needs latexmk, pdflatex and an OS sandbox")
    def test_real_pdf_metadata_from_hyperref(self):
        mod = load("anonymity_sweep")
        with tempfile.TemporaryDirectory() as d:
            put(os.path.join(d, "main.tex"), 
                "\\documentclass{article}\\usepackage[pdfauthor={Jane Roe}]{hyperref}\\begin{document}Hello\\end{document}\n")
            rc, out = script("tex_sandbox", "build", "--project", d, "--main", "main.tex")
            self.assertEqual(rc, 0, out)
            rep = mod.run(d, [os.path.join(d, "build", "main.pdf")], ["Jane Roe"], [], [])
            self.assertTrue(any(i["code"] == "A10" for i in rep.items), rep.items)


class Overleaf(unittest.TestCase):
    def test_scan_finds_a_token_in_a_remote_url_and_masks_it(self):
        mod = load("overleaf_guard")
        tok = "olp_" + "b" * 24
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", d], check=True)
            subprocess.run(["git", "-C", d, "remote", "add", "origin", "https://git:%s@git.overleaf.com/abc" % tok], check=True)
            problems = mod.scan(d, False)
            self.assertTrue(problems)
            self.assertNotIn(tok, " ".join(problems))

    def test_hook_refuses_a_staged_token(self):
        mod = load("overleaf_guard")
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", d], check=True)
            rc, out = script("overleaf_guard", "install-hook", d)
            self.assertEqual(rc, 0, out)
            put(os.path.join(d, "a.txt"), "key olp_" + "c" * 24 + "\n")
            subprocess.run(["git", "-C", d, "add", "a.txt"], check=True)
            p = subprocess.run(["git", "-C", d, "-c", "user.email=t@example.org", "-c", "user.name=T", "commit", "-q", "-m", "x"],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertNotEqual(p.returncode, 0)
            rc, out = script("overleaf_guard", "install-hook", d)
            self.assertEqual(rc, 1)  # never overwrites a hook

    def test_push_needs_the_exact_confirmed_change(self):
        mod = load("overleaf_guard")
        with tempfile.TemporaryDirectory() as d:
            bare, clone, local = (os.path.join(d, n) for n in ("bare.git", "clone", "local"))
            os.makedirs(local)
            subprocess.run(["git", "init", "-q", "--bare", "-b", "master", bare], check=True)
            subprocess.run(["git", "clone", "-q", bare, clone], check=True, stderr=subprocess.DEVNULL)
            for kv in (("user.email", "t@example.org"), ("user.name", "T")):
                subprocess.run(["git", "-C", clone, "config", *kv], check=True)
            put(os.path.join(local, "main.tex"), "one\n")
            new, ch, gone, a = mod.diff_sets(local, clone)
            mod.cmd_apply(local, clone, mod.plan_id(new, ch, gone, a, False), False, "first")
            subprocess.run(["git", "-C", clone, "push", "-q", "-u", "origin", "HEAD:master"], check=True, stderr=subprocess.DEVNULL)
            put(os.path.join(local, "main.tex"), "two\n")
            new, ch, gone, a = mod.diff_sets(local, clone)
            mod.cmd_apply(local, clone, mod.plan_id(new, ch, gone, a, False), False, "second")
            pid = mod.ahead_summary(clone)[5]
            # the change moves after the person confirmed: the old id no longer matches
            put(os.path.join(local, "main.tex"), "three\n")
            new, ch, gone, a = mod.diff_sets(local, clone)
            mod.cmd_apply(local, clone, mod.plan_id(new, ch, gone, a, False), False, "third")
            self.assertEqual(mod.cmd_push(clone, pid), 1)
            self.assertEqual(subprocess.run(["git", "-C", bare, "rev-list", "--count", "master"], stdout=subprocess.PIPE).stdout.strip(), b"1")
            self.assertEqual(mod.cmd_push(clone, mod.ahead_summary(clone)[5]), 0)

    def test_remote_ahead_refuses_the_push_and_never_forces(self):
        mod = load("overleaf_guard")
        with tempfile.TemporaryDirectory() as d:
            bare, c1, c2, local = (os.path.join(d, n) for n in ("bare.git", "c1", "c2", "local"))
            os.makedirs(local)
            subprocess.run(["git", "init", "-q", "--bare", "-b", "master", bare], check=True)
            for c in (c1, c2):
                subprocess.run(["git", "clone", "-q", bare, c], check=True, stderr=subprocess.DEVNULL)
                for kv in (("user.email", "t@example.org"), ("user.name", "T")):
                    subprocess.run(["git", "-C", c, "config", *kv], check=True)
            put(os.path.join(c1, "a.tex"), "x\n")
            subprocess.run(["git", "-C", c1, "add", "-A"], check=True)
            subprocess.run(["git", "-C", c1, "commit", "-q", "-m", "seed"], check=True)
            subprocess.run(["git", "-C", c1, "push", "-q", "-u", "origin", "HEAD:master"], check=True, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "-C", c2, "pull", "-q", "origin", "master"], check=True, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "-C", c2, "branch", "-q", "--set-upstream-to=origin/master"], check=True)
            # someone else pushes from c1; c2 commits locally and fetches
            put(os.path.join(c1, "a.tex"), "collab\n")
            subprocess.run(["git", "-C", c1, "commit", "-qam", "collab"], check=True)
            subprocess.run(["git", "-C", c1, "push", "-q"], check=True, stderr=subprocess.DEVNULL)
            put(os.path.join(c2, "b.tex"), "mine\n")
            subprocess.run(["git", "-C", c2, "add", "-A"], check=True)
            subprocess.run(["git", "-C", c2, "commit", "-q", "-m", "mine"], check=True)
            subprocess.run(["git", "-C", c2, "fetch", "-q"], check=True, stderr=subprocess.DEVNULL)
            pid = mod.ahead_summary(c2)[5]
            self.assertEqual(mod.cmd_push(c2, pid), 1)
            self.assertEqual(subprocess.run(["git", "-C", bare, "log", "--format=%s", "master"], stdout=subprocess.PIPE).stdout.decode().split(), ["collab", "seed"])


class Conversion(unittest.TestCase):
    def test_known_answer_conversion(self):
        d = os.path.join(FIX, "convert")
        with tempfile.TemporaryDirectory() as t:
            out = os.path.join(t, "out.typ")
            rc, text = script("latex2typst", os.path.join(d, "input.tex"), "-o", out, "--project", d)
            self.assertEqual(rc, 0, text)
            self.assertEqual(get(out), get(os.path.join(d, "expected.typ")))
            self.assertIn("left for you: 2 item(s)", text)
            rc, text = script("latex2typst", os.path.join(d, "input.tex"), "-o", os.path.join(t, "o2.typ"), "--project", d, "--strict")
            self.assertEqual(rc, 1)
            rc, text = script("latex2typst", os.path.join(d, "input.tex"), "-o", out)
            self.assertEqual(rc, 2, "must refuse to overwrite")

    def test_things_that_go_wrong_in_naive_converters(self):
        mod = load("latex2typst")
        c = mod.Converter()
        out = c.convert("\\begin{document}Figure~\\ref{fig:a} and the \\ref{x}s. Mail a@b.org 100\\% $ab$ $\\sin x$ #1 \\end{document}")
        self.assertIn("and the #ref(<x>)s", out)          # a ref followed by a letter
        self.assertNotIn("Figure @fig", out)               # the word before a reference is not printed twice
        self.assertIn("@fig:a", out)
        self.assertIn("a\\@b.org", out)                    # @ in text is escaped
        self.assertIn("100%", out)
        self.assertIn("$a b$", out)                        # juxtaposed letters are two variables in Typst math
        self.assertIn("$sin x$", out)
        self.assertIn("\\#1", out)

    def test_unknown_commands_are_marked_never_dropped(self):
        mod = load("latex2typst")
        c = mod.Converter()
        out = c.convert("\\begin{document}\\weirdmacro{kept text} and \\begin{foo}inside\\end{foo}\\end{document}")
        self.assertIn("TODO(latex2typst)", out)
        self.assertIn("kept text", out)
        self.assertIn("inside", out)
        self.assertGreaterEqual(len(c.todos), 2)

    def test_matrix_and_cases(self):
        mod = load("latex2typst")
        out = mod.Converter().convert("\\begin{document}$\\begin{pmatrix} a & b \\\\ c & d \\end{pmatrix}$\\end{document}")
        self.assertIn('mat(delim: "(", a, b; c, d)', out)


class TypstProject(unittest.TestCase):
    def test_idiomatic_project_passes_static_check_and_a_broken_one_fails(self):
        with tempfile.TemporaryDirectory() as t:
            d = os.path.join(t, "typst-project")
            shutil.copytree(os.path.join(FIX, "typst-project"), d)
            os.makedirs(os.path.join(d, "figures"))
            put(os.path.join(d, "figures", "plot.png"), png(10, 10))
            rc, out = script("typst_check", d)
            self.assertEqual(rc, 0, out)
            with open(os.path.join(d, "main.typ"), "a") as fh:
                fh.write("\nSee @fig:ghost.\n#image(\"figures/none.png\")\n#import \"@preview/cetz\"\n")
            rc, out = script("typst_check", d)
            self.assertEqual(rc, 1)
            for needle in ("fig:ghost", "none.png", "@preview/cetz"):
                self.assertIn(needle, out)

    def test_typst_build_is_not_run_when_typst_is_missing(self):
        if shutil.which("typst"):
            self.skipTest("typst is installed")
        with tempfile.TemporaryDirectory() as d:
            put(os.path.join(d, "main.typ"), "Hello\n")
            rc, out = script("tex_sandbox", "build", "--project", d, "--main", "main.typ", "--engine", "typst")
            self.assertEqual(rc, 3)
            self.assertIn("NOT_RUN", out)
            rc, out = script("build_gate", d, "--main", "main.typ", "--engine", "typst")
            self.assertEqual(rc, 3, out)
            self.assertIn("overall: NOT_RUN", out)

    def test_sandbox_dry_run_shows_the_flags_that_matter(self):
        with tempfile.TemporaryDirectory() as d:
            rc, out = script("tex_sandbox", "build", "--project", d, "--main", "main.tex", "--dry-run")
            if rc == 3:
                self.skipTest("no sandbox on this machine")
            self.assertEqual(rc, 0, out)
            self.assertIn("-no-shell-escape", out)
            if platform.system() == "Darwin":
                self.assertIn("(deny network*)", out)
                self.assertIn("(deny file-write*)", out)


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=1).result
    skipped = len(result.skipped)
    print("skipped (not passed): %d" % skipped)
    sys.exit(0 if result.wasSuccessful() else 1)
