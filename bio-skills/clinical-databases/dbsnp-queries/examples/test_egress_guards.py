"""Tests that every variant-sending example function refuses to run without
public_variants_confirmed=True. No network: requests and myvariant are replaced by
recorders, and a refused call must not reach them. Invented variants only.

Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0.

Run: python3 -I test_egress_guards.py   (by absolute path)
"""
import importlib.util
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))

SENT = []


class _Resp:
    ok = True
    status_code = 200

    def raise_for_status(self):
        pass

    def json(self):
        return {}


def _record(*args, **kwargs):
    SENT.append((args, kwargs))
    return _Resp()


class _MV:
    def getvariants(self, *a, **k):
        SENT.append((a, k))
        return []

    def getvariant(self, *a, **k):
        SENT.append((a, k))
        return {}

    def querymany(self, *a, **k):
        SENT.append((a, k))
        return []


def _stub(name, **attrs):
    mod = types.ModuleType(name)
    for k, v in attrs.items():
        setattr(mod, k, v)
    sys.modules[name] = mod
    return mod


_stub('requests', get=_record, post=_record, put=_record)
_stub('myvariant', MyVariantInfo=_MV)
_stub('pandas', DataFrame=lambda *a, **k: None)
_stub('cyvcf2', VCF=object)


def load(skill, filename):
    path = os.path.join(ROOT, skill, 'examples', filename)
    spec = importlib.util.spec_from_file_location(filename[:-3] + '_under_test', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if hasattr(mod, 'time'):
        mod.time = types.SimpleNamespace(sleep=lambda s: None)
    return mod


dbsnp = load('dbsnp-queries', 'dbsnp_lookup.py')
gnomad = load('gnomad-frequencies', 'gnomad_query.py')
myv = load('myvariant-queries', 'query_myvariant.py')
prio = load('variant-prioritization', 'prioritize_variants.py')
acmg = load('acmg-classification', 'acmg_classify.py')
clinvar = load('clinvar-lookup', 'clinvar_query.py')

CASES = [
    ('dbsnp refsnp', lambda **k: dbsnp.refsnp('rs1', **k)),
    ('dbsnp resolve_merge_chain', lambda **k: dbsnp.resolve_merge_chain('rs1', **k)),
    ('dbsnp vcf_to_canonical_spdi', lambda **k: dbsnp.vcf_to_canonical_spdi('1', 100, 'A', 'T', **k)),
    ('dbsnp spdi_to_rsid', lambda **k: dbsnp.spdi_to_rsid('NC_000001.11:99:A:T', **k)),
    ('dbsnp hgvs_to_canonical_spdi', lambda **k: dbsnp.hgvs_to_canonical_spdi('NC_000001.11:g.100A>T', **k)),
    ('dbsnp alfa_population_frequencies', lambda **k: dbsnp.alfa_population_frequencies('rs1', **k)),
    ('dbsnp batch_normalize_rsids', lambda **k: dbsnp.batch_normalize_rsids(['rs1'], **k)),
    ('gnomad query_variant_v4', lambda **k: gnomad.query_variant_v4('1', 100, 'A', 'T', **k)),
    ('gnomad annotate_variant_list', lambda **k: gnomad.annotate_variant_list(['chr1:g.100A>T'], **k)),
    ('variant-prioritization stage5_annotate_with_myvariant',
     lambda **k: prio.stage5_annotate_with_myvariant(None, hgvs_list=['chr1:g.100A>T'], **k)),
    ('myvariant annotate_variants', lambda **k: myv.annotate_variants(['chr1:g.100A>T'], **k)),
    ('acmg genebe_api', lambda **k: acmg.genebe_api('chr1:g.100A>T', **k)),
    ('clinvar car_id', lambda **k: clinvar.car_id('NC_000001.11:g.100A>T', **k)),
    ('clinvar batch_resolve_to_car_then_clinvar',
     lambda **k: clinvar.batch_resolve_to_car_then_clinvar(['NC_000001.11:g.100A>T'], **k)),
]


class EgressGuards(unittest.TestCase):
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
                try:
                    call(public_variants_confirmed=True)
                except PermissionError:
                    self.fail(name + ' refused although public_variants_confirmed=True')
                except Exception:
                    pass  # the stubbed services return empty data; only the guard is under test
                self.assertTrue(SENT, name + ' sent nothing when confirmed')


if __name__ == '__main__':
    unittest.main()
