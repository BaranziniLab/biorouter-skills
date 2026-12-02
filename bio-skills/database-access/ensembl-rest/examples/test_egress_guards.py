"""Tests that every VEP example function refuses to run without
public_variants_confirmed=True. No network: requests is replaced by a recorder, and a
refused call must not reach it. Invented variants only.

Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0.

Run: python3 -I test_egress_guards.py   (by absolute path)
"""
import importlib.util
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SENT = []


class _Resp:
    status_code = 200
    headers = {}

    def raise_for_status(self):
        pass

    def json(self):
        return []


def _record(*args, **kwargs):
    SENT.append((args, kwargs))
    return _Resp()


requests_stub = types.ModuleType('requests')
requests_stub.get = _record
sys.modules['requests'] = requests_stub

spec = importlib.util.spec_from_file_location('vep_annotation_under_test', os.path.join(HERE, 'vep_annotation.py'))
vep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vep)  # must not touch the network on import
IMPORT_SENT = list(SENT)

CASES = [
    ('vep_region', lambda **k: vep.vep_region('human', '1:100-100:1', 'T', **k)),
    ('vep_hgvs', lambda **k: vep.vep_hgvs('human', 'ENST00000000000:c.1A>T', **k)),
    ('vep_id', lambda **k: vep.vep_id('human', 'rs1', **k)),
]


class EgressGuards(unittest.TestCase):
    def test_import_sends_nothing(self):
        self.assertEqual(IMPORT_SENT, [])

    def test_refused_without_the_flag(self):
        for name, call in CASES:
            with self.subTest(name):
                SENT.clear()
                with self.assertRaises(PermissionError):
                    call()
                self.assertEqual(SENT, [], name + ' reached the network after refusing')

    def test_refused_for_values_that_are_not_true(self):
        for value in (False, None, 'yes', 1):
            for name, call in CASES:
                with self.subTest(name=name, value=value):
                    SENT.clear()
                    with self.assertRaises(PermissionError):
                        call(public_variants_confirmed=value)
                    self.assertEqual(SENT, [])

    def test_runs_when_confirmed(self):
        for name, call in CASES:
            with self.subTest(name):
                SENT.clear()
                call(public_variants_confirmed=True)
                self.assertEqual(len(SENT), 1, name + ' did not send exactly one request when confirmed')


if __name__ == '__main__':
    unittest.main()
