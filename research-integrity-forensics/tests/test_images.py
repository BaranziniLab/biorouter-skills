"""Known-answer tests for the image scripts. They need numpy, Pillow and OpenCV:

    uv run --with opencv-python-headless==4.10.0.84 --with pillow --with numpy --with defusedxml==0.7.1 \
        python3 -I -m unittest discover -s tests

Without them the image cases are skipped and the report says so. All images are generated here.
"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SC = os.path.join(HERE, "..", "scripts")
sys.path.insert(0, SC)

try:
    import numpy as np
    import cv2
    from PIL import Image
    HAVE = True
except ImportError:
    HAVE = False

import _fixtures as fx  # noqa: E402


def run(script, *args):
    return subprocess.run([sys.executable, "-I", os.path.join(SC, script), *args], capture_output=True, text=True)


@unittest.skipUnless(HAVE, "numpy, Pillow and OpenCV are not installed: run with uv run --with opencv-python-headless==4.10.0.84 --with pillow --with numpy")
class Orb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.mkdtemp()
        t1, t2 = fx.texture(1), fx.texture(2)
        cls.a = os.path.join(cls.d, "a.png")
        cls.b = os.path.join(cls.d, "b_mirror.png")
        cls.c = os.path.join(cls.d, "c_text_only.png")
        cls.e = os.path.join(cls.d, "e_rotated_crop.png")
        fx.save_png(fx.labelled(t1), cls.a)
        fx.save_png(fx.labelled(np.fliplr(t1).copy()), cls.b)
        fx.save_png(fx.labelled(t2), cls.c)
        crop = t1[40:360, 30:370]
        rot = np.asarray(Image.fromarray(crop).rotate(25, expand=True, fillcolor=128).point(lambda v: min(255, int(v * 1.15))), dtype=np.uint8)
        fx.save_png(rot, cls.e)

    def test_mirrored_pair_must_match(self):
        r = run("image_dup_orb.py", self.a, self.b)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("mirror", r.stdout)

    def test_text_only_pair_must_not_match_with_mask(self):
        r = run("image_dup_orb.py", self.a, self.c)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("MATCH", r.stdout)

    def test_text_only_pair_matches_without_mask_so_the_mask_is_what_prevents_it(self):
        r = run("image_dup_orb.py", self.a, self.c, "--no-text-mask", "--strong", "10")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)

    def test_rotated_cropped_brightened_copy_matches(self):
        r = run("image_dup_orb.py", self.a, self.e)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)

    def test_unrelated_textures_do_not_match(self):
        t3 = os.path.join(self.d, "t3.png")
        t4 = os.path.join(self.d, "t4.png")
        fx.save_png(fx.texture(3), t3)
        fx.save_png(fx.texture(4), t4)
        self.assertEqual(run("image_dup_orb.py", t3, t4).returncode, 0)

    def test_full_table_goes_to_tsv_and_only_flagged_pairs_print(self):
        tsv = os.path.join(self.d, "o.tsv")
        r = run("image_dup_orb.py", self.a, self.b, self.c, "--tsv", tsv)
        self.assertEqual(r.stdout.count("MATCH"), 1)
        with open(tsv) as fh:
            self.assertEqual(len(fh.read().strip().splitlines()), 4)  # header + 3 pairs

    def test_mask_report_is_written(self):
        mdir = os.path.join(self.d, "masks")
        run("image_dup_orb.py", self.a, self.c, "--mask-report", mdir)
        self.assertTrue(any(f.endswith("_mask.png") for f in os.listdir(mdir)))

    def test_text_mask_covers_the_caption_band_and_not_the_texture(self):
        import image_dup_orb as o
        g = np.asarray(Image.open(self.a).convert("L"), dtype=np.uint8)
        m = o.text_mask(g)
        self.assertGreater(m[400:, :].mean(), 0.5)
        self.assertEqual(m[:350, :].mean(), 0.0)  # the texture proper is never masked

    def test_dark_field_with_blobs_is_not_masked_away_and_its_mirror_still_matches(self):
        import image_dup_orb as o
        rng = np.random.default_rng(7)
        img = np.zeros((400, 400), np.uint8)
        yy, xx = np.mgrid[:400, :400]
        for _ in range(30):
            cy, cx = rng.integers(30, 370, 2)
            disc = (yy - cy) ** 2 + (xx - cx) ** 2 <= 14 ** 2
            img[disc] = rng.integers(90, 255, disc.sum()).astype(np.uint8)
        self.assertLess(o.text_mask(img).mean(), 0.05)
        p1, p2 = os.path.join(self.d, "dark1.png"), os.path.join(self.d, "dark2.png")
        fx.save_png(img, p1)
        fx.save_png(np.fliplr(img).copy(), p2)
        r = run("image_dup_orb.py", p1, p2)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)

    def test_image_limit(self):
        big = os.path.join(self.d, "big.png")
        Image.new("L", (8000, 7000), 0).save(big)  # 56 million pixels
        r = run("image_dup_orb.py", big, self.a)
        self.assertIn("skipped", r.stdout)
        self.assertIn("more than", r.stdout)

    def test_too_many_images(self):
        r = run("image_dup_orb.py", self.a, self.b, "--max-images", "1")
        self.assertEqual(r.returncode, 2)


@unittest.skipUnless(HAVE, "numpy and Pillow are not installed")
class Hash(unittest.TestCase):
    def test_exact_and_mirror_copies_are_close_and_others_are_not(self):
        with tempfile.TemporaryDirectory() as d:
            t1 = fx.texture(1)
            p = [os.path.join(d, n) for n in ("a.png", "a_copy.png", "a_mirror.png", "other.png")]
            fx.save_png(t1, p[0])
            fx.save_png(t1, p[1])
            fx.save_png(np.fliplr(t1).copy(), p[2])
            fx.save_png(fx.texture(9), p[3])
            tsv = os.path.join(d, "o.tsv")
            r = run("image_dup.py", *p, "--tsv", tsv)
            self.assertEqual(r.returncode, 1, r.stdout)
            close = [l for l in r.stdout.splitlines() if l.startswith("CLOSE")]
            self.assertEqual(len(close), 3)  # copy, mirror vs original, mirror vs copy
            self.assertFalse(any("other.png" in l for l in close))
            with open(tsv) as fh:
                self.assertEqual(len(fh.read().strip().splitlines()), 7)

    def test_blank_images_are_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, "a.png"), os.path.join(d, "b.png")
            Image.new("L", (200, 200), 255).save(a)
            Image.new("L", (200, 200), 255).save(b)
            r = run("image_dup.py", a, b)
            self.assertEqual(r.returncode, 0)
            self.assertIn("nearly uniform", r.stdout)

    def test_image_cap(self):
        with tempfile.TemporaryDirectory() as d:
            ps = []
            for i in range(3):
                p = os.path.join(d, f"{i}.png")
                fx.save_png(fx.texture(i), p)
                ps.append(p)
            self.assertEqual(run("image_dup.py", *ps, "--max-images", "2").returncode, 2)


@unittest.skipUnless(HAVE, "numpy and Pillow are not installed")
class Split(unittest.TestCase):
    def test_four_panels_are_found(self):
        with tempfile.TemporaryDirectory() as d:
            canvas = np.full((520, 520, 3), 255, np.uint8)
            for k, (y, x) in enumerate(((10, 10), (10, 270), (270, 10), (270, 270))):
                canvas[y:y + 240, x:x + 240] = fx.texture(k + 20, 240)[:, :, None]
            fig = os.path.join(d, "fig.png")
            Image.fromarray(canvas).save(fig)
            out = os.path.join(d, "panels")
            r = run("panel_split.py", fig, out)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(len(os.listdir(out)), 4)


@unittest.skipUnless(HAVE, "numpy and Pillow are not installed")
class Channels(unittest.TestCase):
    def test_label_swap_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            dapi = np.zeros((60, 60, 3), np.uint8)
            dapi[:, :, 2] = 180
            merge_ok = dapi.copy()
            merge_ok[:, :, 1] = 150
            mislabeled = merge_ok.copy()  # called DAPI, but it holds green signal
            for name, arr in (("dapi_ok.png", dapi), ("merge_ok.png", merge_ok), ("dapi_swapped.png", mislabeled)):
                Image.fromarray(arr).save(os.path.join(d, name))
            files = [os.path.join(d, n) for n in ("dapi_ok.png", "merge_ok.png", "dapi_swapped.png")]
            r = run("channel_check.py", *files, "--expect", "dapi=b", "--expect", "merge=bg")
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("dapi_swapped.png", r.stdout)
            self.assertNotIn("DIFFERS  dapi_ok", r.stdout)
            self.assertNotIn("DIFFERS  merge_ok", r.stdout)

    def test_no_expectation_is_refused(self):
        r = run("channel_check.py", "x.png")
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
