import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_support import load

m = load("render_structure.py", __file__)

PDB = "HEADER    INVENTED\nATOM      1  N   ALA A   1      11.104  13.207   2.100  1.00 20.00           N\nEND\n"
CIF = "data_invented\nloop_\n_atom_site.group_PDB\nATOM\n"


class RenderGuardTests(unittest.TestCase):
    def write(self, folder, name, text, mode="w"):
        path = os.path.join(folder, name)
        with open(path, mode) as handle:
            handle.write(text)
        return path

    def test_coordinate_files_pass(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(m.check_input(self.write(d, "a.pdb", PDB))[1], "pdb")
            self.assertEqual(m.check_input(self.write(d, "a.cif", CIF))[1], "cif")

    def test_scripts_sessions_and_other_extensions_are_refused(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ("a.py", "a.pml", "a.pse", "a.txt", "a.pdb.py", "a"):
                with self.assertRaises(m.Refused):
                    m.check_input(self.write(d, name, PDB))

    def test_a_script_disguised_as_pdb_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            for body in ("import os\nos.system('x')\n", "@run.pml\nATOM\n", "run evil.py\nATOM  \n", "cmd.do('x')\nATOM  \n"):
                with self.assertRaises(m.Refused):
                    m.check_input(self.write(d, "a.pdb", body))
            with self.assertRaises(m.Refused):
                m.check_input(self.write(d, "b.pdb", b"\x00\x01ATOM  ", "wb"))
            with self.assertRaises(m.Refused):
                m.check_input(self.write(d, "c.pdb", "hello world\n"))

    def test_a_symlink_to_a_script_is_judged_by_its_real_name(self):
        with tempfile.TemporaryDirectory() as d:
            real = self.write(d, "evil.py", PDB)
            link = os.path.join(d, "ok.pdb")
            os.symlink(real, link)
            with self.assertRaises(m.Refused):
                m.check_input(link)

    def test_outputs_and_options(self):
        with tempfile.TemporaryDirectory() as d:
            existing = self.write(d, "x.png", "x")
            with self.assertRaises(m.Refused):
                m.check_output(existing)
            with self.assertRaises(m.Refused):
                m.check_output(os.path.join(d, "x.jpg"))
            self.assertTrue(m.check_output(os.path.join(d, "y.png")).endswith("y.png"))

        class A:
            style, colour, width, height = "cartoon", "chain", 800, 600
            highlight = ["A:175", "B:120-130"]

        self.assertEqual(m.check_options(A), ["A:175", "B:120-130"])
        for bad in (["A:1; run x"], ["A"], ["A:x"]):
            A.highlight = bad
            with self.assertRaises(m.Refused):
                m.check_options(A)
        A.highlight, A.width = None, 99999
        with self.assertRaises(m.Refused):
            m.check_options(A)


if __name__ == "__main__":
    unittest.main()
