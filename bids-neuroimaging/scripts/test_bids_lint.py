#!/usr/bin/env python3
"""Checks for bids_lint.py on invented datasets. Run: python3 -I test_bids_lint.py"""
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bids_lint as bl  # noqa: E402


def write(root, rel, text="", mode="w"):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, mode) as fh:
        fh.write(text)


def good_dataset(root):
    write(root, "dataset_description.json", json.dumps({"Name": "Invented", "BIDSVersion": "1.11.2", "License": "CC0", "Authors": ["A. B"]}))
    write(root, "README", "Invented data.\n")
    write(root, "participants.tsv", "participant_id\tage\nsub-01\t30\nsub-02\tn/a\n")
    write(root, "task-rest_bold.json", json.dumps({"RepetitionTime": 2.0, "TaskName": "rest", "SliceTiming": [0, 1], "PhaseEncodingDirection": "j-"}))
    for s in ("01", "02"):
        write(root, f"sub-{s}/anat/sub-{s}_T1w.nii.gz", "x")
        write(root, f"sub-{s}/func/sub-{s}_task-rest_bold.nii.gz", "x")
        write(root, f"sub-{s}/func/sub-{s}_task-rest_events.tsv", "onset\tduration\ttrial_type\n1.0\t2.0\ta\n")


class Lint(unittest.TestCase):
    def run_lint(self, mutate=None):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        good_dataset(d)
        if mutate:
            mutate(d)
        rep, _ = bl.lint(d)
        return rep

    def codes(self, rep, level="ERROR"):
        return sorted({i["code"] for i in rep.items if i["level"] == level})

    def test_good_dataset_has_no_errors_and_states_its_scope(self):
        rep = self.run_lint()
        self.assertEqual(rep.errors(), [])
        self.assertTrue(any(i["code"] == "BL-SCOPE" for i in rep.items))

    def test_inherited_sidecar_satisfies_bold(self):
        rep = self.run_lint()
        self.assertFalse([i for i in rep.items if i["code"] == "BL-BOLD"])

    def test_missing_inherited_fields_flagged(self):
        rep = self.run_lint(lambda d: os.remove(os.path.join(d, "task-rest_bold.json")))
        msgs = [i["message"] for i in rep.errors() if i["code"] == "BL-BOLD"]
        self.assertTrue(any("RepetitionTime" in m for m in msgs))
        self.assertTrue(any("TaskName" in m for m in msgs))

    def test_sidecar_for_another_task_does_not_apply(self):
        def m(d):
            os.remove(os.path.join(d, "task-rest_bold.json"))
            write(d, "task-other_bold.json", json.dumps({"RepetitionTime": 2.0, "TaskName": "other"}))
        rep = self.run_lint(m)
        self.assertTrue([i for i in rep.errors() if i["code"] == "BL-BOLD"])

    def test_events_needs_duration_second(self):
        rep = self.run_lint(lambda d: write(d, "sub-02/func/sub-02_task-rest_events.tsv", "onset\tlen\n1\t2\n"))
        self.assertTrue(any(i["code"] == "BL-EVENTS" for i in rep.errors()))

    def test_missing_description_fields_and_readme(self):
        def m(d):
            os.remove(os.path.join(d, "README"))
            write(d, "dataset_description.json", json.dumps({"Name": "x"}))
        rep = self.run_lint(m)
        self.assertEqual(self.codes(rep), ["BL-DESC", "BL-README"])

    def test_derivative_needs_generatedby(self):
        rep = self.run_lint(lambda d: write(d, "dataset_description.json", json.dumps({"Name": "x", "BIDSVersion": "1.11.2", "DatasetType": "derivative"})))
        self.assertTrue(any("GeneratedBy" in i["message"] for i in rep.errors()))

    def test_participants_mismatch(self):
        rep = self.run_lint(lambda d: write(d, "participants.tsv", "participant_id\nsub-01\nsub-09\n"))
        msgs = " ".join(i["message"] for i in rep.items if i["code"] == "BL-PART")
        self.assertIn("sub-02 has a folder", msgs)
        self.assertIn("sub-09 is listed", msgs)

    def test_file_name_must_match_folder(self):
        rep = self.run_lint(lambda d: write(d, "sub-01/anat/sub-02_T2w.nii.gz", "x"))
        self.assertTrue(any(i["code"] == "BL-NAME" and "sub-01_" in i["message"] for i in rep.errors()))

    def test_session_entity_must_match(self):
        rep = self.run_lint(lambda d: write(d, "sub-01/ses-a/anat/sub-01_T1w.nii.gz", "x"))
        self.assertTrue(any("ses entity" in i["message"] for i in rep.errors()))

    def test_tsv_hygiene(self):
        def m(d):
            write(d, "sub-01/func/sub-01_task-rest_events.tsv", "onset\tduration\r\n1\t2\r\n")
            write(d, "participants.tsv", "participant_id\tage\nsub-01\tNA\nsub-02\t3\t4\n")
        rep = self.run_lint(m)
        text = " ".join(i["message"] for i in rep.items)
        self.assertIn("carriage returns", text)
        self.assertIn("n/a", text)
        self.assertIn("line 3 has 3 cells", text)

    def test_byte_order_mark_and_duplicate_entity(self):
        def m(d):
            write(d, "sub-02/func/sub-02_task-rest_events.tsv", "\ufeffonset\tduration\n1\t2\n")
            write(d, "sub-01/func/sub-01_task-a_task-b_bold.nii.gz", "x")
        rep = self.run_lint(m)
        text = " ".join(i["message"] for i in rep.errors())
        self.assertIn("byte order mark", text)
        self.assertIn("appears twice", text)

    def test_events_columns(self):
        rep = self.run_lint(lambda d: write(d, "sub-02/func/sub-02_task-rest_events.tsv", "time\tlen\n1\t2\n"))
        self.assertTrue(any(i["code"] == "BL-EVENTS" for i in rep.errors()))

    def test_dicom_and_bad_json_and_spaces(self):
        def m(d):
            write(d, "sub-01/anat/IM0001.dcm", "x")
            write(d, "sub-01/anat/sub-01_T1w.json", "{not json")
            write(d, "sub-01/anat/sub-01 copy_T1w.nii.gz", "x")
        rep = self.run_lint(m)
        self.assertEqual(sorted({"BL-DICOM", "BL-JSON", "BL-NAME"} & set(self.codes(rep))), ["BL-DICOM", "BL-JSON", "BL-NAME"])

    def test_sourcedata_and_derivatives_are_skipped(self):
        rep = self.run_lint(lambda d: write(d, "sourcedata/sub-01/dicom/IM0001.dcm", "x"))
        self.assertEqual(rep.errors(), [])

    def test_unknown_top_level_folder_warns(self):
        rep = self.run_lint(lambda d: os.makedirs(os.path.join(d, "scratch")))
        self.assertIn("BL-EXTRA", self.codes(rep, "WARNING"))

    def test_cli_exit_codes(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        good_dataset(d)
        self.assertEqual(bl.main([d]), 0)
        os.remove(os.path.join(d, "README"))
        self.assertEqual(bl.main([d]), 1)
        self.assertEqual(bl.main([os.path.join(d, "nope")]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=1)
