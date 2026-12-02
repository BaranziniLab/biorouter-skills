"""The single-cell HDF5 guard refuses files that read other files.

Every file is invented with h5py. The guard must refuse external links,
external storage and virtual datasets at any depth, accept internal soft links
and hard-link cycles, and never open the files a link points to.
"""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import h5py
    import numpy
except ImportError:  # pragma: no cover - depends on the machine
    h5py = None


BUNDLE = Path(__file__).resolve().parents[2] / "bio-skills" / "single-cell"
GUARD = BUNDLE / "data-io" / "scripts" / "check_hdf5_input.py"
GUARD_POINTER = "$SKILL_DIR/../data-io/scripts/check_hdf5_input.py"
# Calls that read an HDF5 file (.h5ad, .h5mu, .loom, 10x .h5) in the bundle's
# Python and R examples and guides.
HDF5_READ = re.compile(
    r"read_h5ad|read_10x_h5|read_h5mu|read_loom|\bmu\.read\(|\bscv\.read\(|\bsc\.read\("
    r"|anndata\.read|\bad\.read|Read10X_h5|LoadH5Seurat|readH5AD|h5py\.File\("
)


@unittest.skipIf(h5py is None, "h5py and numpy are needed to build the fixtures")
class Hdf5GuardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()

    def tearDown(self):
        self.tmp.cleanup()

    def guard(self, path):
        result = subprocess.run(
            [sys.executable, "-I", str(GUARD), str(path)],
            capture_output=True, text=True, cwd=self.root,
        )
        return result.returncode, json.loads(result.stdout)

    def anndata_like(self, name):
        path = self.root / name
        with h5py.File(path, "w") as f:
            f.create_dataset("X", data=numpy.arange(12, dtype="f4").reshape(3, 4))
            obs = f.create_group("obs")
            obs.create_dataset("_index", data=numpy.array([b"c1", b"c2", b"c3"]))
            f.create_group("uns").create_group("nested").create_dataset("v", data=[1, 2])
        return path

    def test_clean_file_with_internal_links_passes(self):
        path = self.anndata_like("clean.h5ad")
        with h5py.File(path, "a") as f:
            f["uns/alias"] = h5py.SoftLink("/X")
            f["uns/dangling"] = h5py.SoftLink("/nowhere")
            f["uns/nested/back_to_uns"] = f["uns"]  # a hard-link cycle
        code, report = self.guard(path)
        self.assertEqual(code, 0, report)
        self.assertEqual(report["status"], "ok")
        self.assertGreaterEqual(report["links_checked"], 7)

    def test_external_link_is_refused_without_opening_its_target(self):
        path = self.anndata_like("linked.h5ad")
        target = self.root / "never-created.h5"
        with h5py.File(path, "a") as f:
            f["uns/nested/deep"] = h5py.ExternalLink(str(target), "/secret")
        code, report = self.guard(path)
        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "refused")
        self.assertEqual(report["problems"], [{"kind": "external_link", "object": "/uns/nested/deep"}])
        self.assertFalse(target.exists())
        self.assertNotIn(str(target), json.dumps(report))

    def test_external_storage_is_refused(self):
        raw = self.root / "local-file.bin"
        raw.write_bytes(bytes(range(16)))
        path = self.root / "storage.h5ad"
        with h5py.File(path, "w") as f:
            f.create_dataset("X", shape=(16,), dtype="u1", external=[(str(raw), 0, 16)])
        code, report = self.guard(path)
        self.assertEqual(code, 1)
        self.assertEqual(report["problems"], [{"kind": "external_storage", "object": "/X"}])

    def test_virtual_dataset_is_refused(self):
        source = self.root / "source.h5"
        with h5py.File(source, "w") as f:
            f.create_dataset("data", data=numpy.arange(4))
        layout = h5py.VirtualLayout(shape=(4,), dtype="i8")
        layout[:] = h5py.VirtualSource(str(source), "data", shape=(4,))
        path = self.root / "virtual.h5ad"
        with h5py.File(path, "w") as f:
            f.create_group("layers").create_virtual_dataset("counts", layout)
        code, report = self.guard(path)
        self.assertEqual(code, 1)
        self.assertEqual(report["problems"], [{"kind": "virtual_dataset", "object": "/layers/counts"}])

    def test_every_problem_is_counted(self):
        path = self.anndata_like("many.h5ad")
        with h5py.File(path, "a") as f:
            for index in range(25):
                f[f"uns/link{index:02d}"] = h5py.ExternalLink("elsewhere.h5", "/x")
        code, report = self.guard(path)
        self.assertEqual(code, 1)
        self.assertEqual(report["problem_count"], 25)
        self.assertEqual(len(report["problems"]), 20)

    def test_unreadable_inputs_fail_closed(self):
        not_hdf5 = self.root / "notes.h5ad"
        not_hdf5.write_text("not an HDF5 file")
        for path, reason in [
            (not_hdf5, "not a readable HDF5 file"),
            (self.root / "absent.h5ad", "does not exist"),
            (self.root, "not a regular file"),
        ]:
            with self.subTest(path=path.name):
                code, report = self.guard(path)
                self.assertEqual(code, 1)
                self.assertIn(reason, report["reason"])

    def test_component_skills_point_to_the_guard(self):
        readers = [
            p for p in BUNDLE.glob("*/SKILL.md")
            if "read_h5ad" in p.read_text(encoding="utf-8") or ".h5ad" in p.read_text(encoding="utf-8")
        ]
        self.assertGreaterEqual(len(readers), 8)
        for skill in readers:
            with self.subTest(skill=skill.parent.name):
                self.assertIn("data-io/scripts/check_hdf5_input.py", skill.read_text(encoding="utf-8"))


class GuardWiringTest(unittest.TestCase):
    """Every way into the bundle that reads HDF5 is told to run the guard first."""

    def components(self):
        return sorted(p.parent for p in BUNDLE.glob("*/SKILL.md"))

    def test_every_component_that_reads_hdf5_points_to_the_guard(self):
        readers = {}
        for component in self.components():
            for path in sorted(component.rglob("*")):
                if path.is_file() and path.suffix in {".md", ".py", ".R", ".r"}:
                    if HDF5_READ.search(path.read_text(encoding="utf-8")):
                        readers.setdefault(component.name, []).append(path.relative_to(BUNDLE))
        # The examples read .h5ad, .h5mu, .loom and 10x .h5 files in at least these.
        for name in ("data-io", "trajectory-inference", "differential-abundance",
                     "hashing-demultiplexing", "multimodal-integration"):
            self.assertIn(name, readers)
        for name, paths in readers.items():
            with self.subTest(component=name, reads=[str(p) for p in paths]):
                text = (BUNDLE / name / "SKILL.md").read_text(encoding="utf-8")
                self.assertTrue(GUARD_POINTER in text, f"{name}/SKILL.md does not point to the guard")

    def test_every_component_points_to_the_guard(self):
        components = self.components()
        self.assertEqual(len(components), 16)
        for component in components:
            with self.subTest(component=component.name):
                text = (component / "SKILL.md").read_text(encoding="utf-8")
                self.assertTrue(GUARD_POINTER in text, f"{component.name}/SKILL.md does not point to the guard")
                self.assertTrue("## Untrusted HDF5 Input" in text, f"{component.name}/SKILL.md has no guard section")
        self.assertIn("data-io/scripts/check_hdf5_input.py", (BUNDLE / "README.md").read_text(encoding="utf-8"))

if __name__ == "__main__":
    unittest.main()
