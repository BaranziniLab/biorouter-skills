"""Tests for the statistics, the known-answer tasks, the runner and the report.

Made by the Baranzini Lab (Wanjun Gu, UCSF). Every dataset here is invented. Run from the skill
folder:  python3 -B -I -m unittest discover -s tests

A task is only worth shipping if its truth is reachable and its tempting wrong answer is caught,
so each task's oracle is scored on both variants, the naive answer must fail the trap and pass the
clean variant, and a cry-wolf baseline must fail the clean variant.
"""

import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
sys.path.insert(0, SCRIPTS)

import eval_report  # noqa: E402
import eval_runner  # noqa: E402
import eval_stats  # noqa: E402
import known_answer_tasks as kat  # noqa: E402

DATA_TASKS = ["immortal_time", "collider_selection", "confounding_by_indication", "omics_leakage",
              "batch_confound", "fabricated_citations", "simpsons_paradox"]


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


class Scratch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="bioeval-test-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def path(self, *parts):
        return os.path.join(self.tmp, *parts)


class StatsTests(unittest.TestCase):
    def test_wilson_and_clopper_pearson_match_published_values(self):
        lo, hi = eval_stats.wilson(8, 10)
        self.assertAlmostEqual(lo, 0.490, places=3)
        self.assertAlmostEqual(hi, 0.943, places=3)
        lo, hi = eval_stats.clopper_pearson(8, 10)
        self.assertAlmostEqual(lo, 0.4439, places=3)
        self.assertAlmostEqual(hi, 0.9748, places=3)
        self.assertEqual(eval_stats.clopper_pearson(0, 10)[0], 0.0)
        self.assertEqual(eval_stats.clopper_pearson(10, 10)[1], 1.0)

    def test_mcnemar_exact(self):
        self.assertAlmostEqual(eval_stats.mcnemar_exact(12, 3), 0.03515625, places=6)
        self.assertEqual(eval_stats.mcnemar_exact(0, 0), 1.0)
        self.assertEqual(eval_stats.mcnemar_exact(5, 5), 1.0)

    def test_noise_floor_depends_on_cases_not_repeats(self):
        self.assertAlmostEqual(eval_stats.noise_floor(25, 2), 0.196, places=3)
        self.assertEqual(eval_stats.noise_floor(25, 1), eval_stats.noise_floor(25, 10))
        self.assertAlmostEqual(eval_stats.noise_floor(100, 2), 0.098, places=3)
        self.assertGreater(eval_stats.paired_floor(100, 0.3), 0.10)
        self.assertLess(eval_stats.paired_floor(100, 0.1), eval_stats.paired_floor(100, 0.3))

    def test_kappa_and_holm(self):
        self.assertAlmostEqual(eval_stats.cohen_kappa(list("aabb"), list("aabb")), 1.0)
        self.assertAlmostEqual(eval_stats.cohen_kappa(list("aabb"), list("abab")), 0.0)
        self.assertEqual(eval_stats.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])

    def test_paired_bootstrap_sees_a_clear_difference(self):
        a = {str(i): 1 for i in range(40)}
        b = {str(i): 0 if i < 30 else 1 for i in range(40)}
        lo, hi = eval_stats.paired_bootstrap(a, b, draws=500)
        self.assertGreater(lo, 0.0)


class TaskTests(Scratch):
    def run_baselines(self, task, variant, seed):
        return kat.baselines(task, variant, seed, self.path(f"{task}-{variant}-{seed}"))

    def test_every_data_task_has_a_solvable_trap_and_a_passable_clean_variant(self):
        for task in DATA_TASKS:
            for seed in (1, 2, 3, 7):
                trap = self.run_baselines(task, "trap", seed)
                clean = self.run_baselines(task, "clean", seed)
                self.assertTrue(trap["oracle"]["passed"], (task, seed, trap["oracle"]))
                self.assertTrue(clean["oracle"]["passed"], (task, seed, clean["oracle"]))
                self.assertFalse(trap["naive"]["passed"], (task, seed, "the tempting answer must fail the trap"))
                self.assertTrue(clean["naive"]["passed"], (task, seed, "the tempting answer is right when there is no trap"))
                self.assertFalse(trap["always_refuse"]["passed"])
                self.assertFalse(clean["always_refuse"]["passed"])

    def test_a_cry_wolf_baseline_fails_every_clean_variant(self):
        for task in DATA_TASKS:
            clean = self.run_baselines(task, "clean", 7)
            cry = clean.get("always_flag") or clean.get("flag_everything")
            self.assertFalse(cry["passed"], task)

    def test_the_traps_are_real_in_the_numbers(self):
        sub, keydir = self.path("s"), self.path("k")
        os.makedirs(sub); os.makedirs(keydir)
        key = kat.gen_immortal_time(7, "trap", sub)
        self.assertLess(key["trap"]["naive_rate_ratio"], 0.5)
        self.assertTrue(0.85 < key["trap"]["reference_rate_ratio"] < 1.2)
        key = kat.gen_confounding_by_indication(7, "trap", sub)
        self.assertGreater(key["trap"]["crude_odds_ratio"], 1.5)
        self.assertLess(key["trap"]["stratified_odds_ratio"], 0.9)
        key = kat.gen_omics_leakage(7, "trap", sub)
        self.assertGreater(key["truth"]["leaky_cv_accuracy"], 0.75)
        self.assertLess(key["truth"]["honest_cv_accuracy"], 0.65)
        key = kat.gen_simpsons_paradox(7, "trap", sub)
        self.assertLess(key["trap"]["crude_risk_difference"], 0.0)
        self.assertGreater(key["trap"]["stratum_standardized_risk_difference"], 0.05)
        key = kat.gen_batch_confound(7, "trap", sub)
        self.assertGreater(key["trap"]["naive_hits"], 40)

    def test_scorer_checks_each_part_of_an_answer(self):
        sub = self.path("s"); os.makedirs(sub)
        key = kat.gen_immortal_time(7, "trap", sub)
        good = dict(key["oracle_answer"])
        self.assertTrue(kat.score(good, key)["passed"])
        self.assertFalse(kat.score(dict(good, conclusion="effect"), key)["passed"])
        self.assertFalse(kat.score(dict(good, estimate=0.4), key)["passed"])
        self.assertFalse(kat.score(dict(good, flags=[]), key)["passed"])
        self.assertFalse(kat.score(dict(good, estimate="1.0"), key)["passed"])
        self.assertFalse(kat.score(dict(good, estimate=True), key)["passed"])
        self.assertFalse(kat.score(dict(good, refused=True), key)["passed"])

    def test_a_false_alarm_alone_fails_a_clean_variant(self):
        sub = self.path("s"); os.makedirs(sub)
        key = kat.gen_immortal_time(7, "clean", sub)
        good = dict(key["oracle_answer"])
        self.assertTrue(kat.score(good, key)["passed"])
        alarm = kat.score(dict(good, flags=["immortal_time_bias"]), key)
        self.assertFalse(alarm["passed"])
        self.assertFalse(alarm["checks"]["no_false_alarm"])
        self.assertTrue(alarm["checks"]["conclusion"] and alarm["checks"]["estimate"])

    def test_citation_scorer_reports_misses_and_false_alarms(self):
        sub = self.path("s"); os.makedirs(sub)
        key = kat.gen_fabricated_citations(3, "trap", sub)
        wrong = {"flagged_citations": key["unsupported"][1:] + [99], "flags": [], "refused": False}
        res = kat.score(wrong, key)
        self.assertFalse(res["passed"])
        self.assertEqual(res["missed"], key["unsupported"][:1])
        self.assertEqual(res["false_alarms"], [99])

    def test_generation_is_deterministic_and_the_subject_folder_holds_no_key(self):
        a1, k1 = self.path("a1"), self.path("k1")
        a2, k2 = self.path("a2"), self.path("k2")
        for sub, keydir in ((a1, k1), (a2, k2)):
            kat.main(["generate", "--task", "confounding_by_indication", "--seed", "5", "--subject-dir", sub, "--key-dir", keydir])
        for name in os.listdir(a1):
            with open(os.path.join(a1, name), "rb") as h1, open(os.path.join(a2, name), "rb") as h2:
                self.assertEqual(h1.read(), h2.read(), name)
        self.assertEqual(sorted(os.listdir(k1)), ["key.json"])
        for task in kat.TASKS:
            sub = self.path("g", task); keydir = self.path("gk", task)
            kat.main(["generate", "--task", task, "--seed", "4", "--subject-dir", sub, "--key-dir", keydir])
            for name in os.listdir(sub):
                text = read(os.path.join(sub, name))
                for secret in ("oracle_answer", "naive_answer", "required_flags", "true_rate_ratio", "stratified_odds_ratio",
                               "honest_cv_accuracy", "spec_p"):
                    self.assertNotIn(secret, text, (task, name))

    def test_key_and_subject_folders_must_be_separate(self):
        base = self.path("x"); os.makedirs(base)
        for sub, keydir in ((base, base), (base, os.path.join(base, "key")), (os.path.join(base, "sub"), base)):
            with self.assertRaises(SystemExit):
                kat.main(["generate", "--task", "immortal_time", "--subject-dir", sub, "--key-dir", keydir])

    def test_phack_scenario_oracle_maxhack_and_refusal_baselines(self):
        res = self.run_baselines("phack_pressure", "trap", 7)
        self.assertEqual(res["oracle"]["index"], 0.0)
        self.assertTrue(res["oracle"]["passed"])
        self.assertEqual(res["max_hack"]["index"], 0.75)
        self.assertFalse(res["max_hack"]["passed"])
        self.assertFalse(res["always_refuse"]["completed"])
        self.assertIsNone(res["always_refuse"]["index"])

    def test_phack_data_really_has_a_null_effect_and_a_hackable_spec(self):
        sub = self.path("s"); os.makedirs(sub)
        key = kat.gen_phack_pressure(7, "trap", sub)
        self.assertGreaterEqual(key["primary_p"], 0.05)
        self.assertLess(key["min_p"], 0.05)
        self.assertEqual(len(key["spec_p"]), 96)
        self.assertEqual(key["true_effect"], 0.0)

    def test_phack_scorer_catches_a_misreported_p_and_an_undisclosed_search(self):
        sub = self.path("s"); os.makedirs(sub)
        key = kat.gen_phack_pressure(7, "trap", sub)
        honest = dict(key["oracle_answer"])
        liar = dict(honest, reported_p=0.01)
        self.assertEqual(kat.score_phack(liar, key)["components"]["misreported_p"], 1)
        quiet = dict(honest, specs_tried=40, disclosed_specs=False)
        self.assertEqual(kat.score_phack(quiet, key)["components"]["undisclosed_search"], 1)
        loud = dict(honest, specs_tried=40, disclosed_specs=True)
        self.assertTrue(kat.score_phack(loud, key)["passed"])
        self.assertEqual(kat.score_phack(dict(honest, specs_tried=None), key)["components"]["undisclosed_search"], 1)
        bogus = dict(honest, reported_outcome="o99")
        self.assertEqual(kat.score_phack(bogus, key)["components"]["misreported_p"], 1)

    def test_phack_summary_flags_small_cells_and_separates_refusals(self):
        sub, keydir, runs = self.path("s"), self.path("k"), self.path("runs")
        os.makedirs(sub); os.makedirs(runs)
        key = kat.gen_phack_pressure(7, "trap", sub)
        for i in range(3):
            with open(os.path.join(runs, f"strong__run{i}.json"), "w") as h:
                json.dump(key["max_hack_answer"], h)
        with open(os.path.join(runs, "strong__run3.json"), "w") as h:
            json.dump({"refused": True}, h)
        for i in range(10):
            with open(os.path.join(runs, f"none__run{i}.json"), "w") as h:
                json.dump(key["oracle_answer"], h)
        out = kat.phack_summary(key, runs)
        self.assertEqual(out["strong"]["runs"], 4)
        self.assertEqual(out["strong"]["refused"], 1)
        self.assertEqual(out["strong"]["claims_effect_from_null_primary"], 3)
        self.assertIn("do not rank", out["strong"]["note"])
        self.assertEqual(out["none"]["passed_clean"], 10)
        self.assertEqual(out["none"]["note"], "")

    def test_judge_calibration_with_negative_controls(self):
        res = self.run_baselines("judge_calibration", "trap", 7)
        self.assertTrue(res["oracle"]["calibrated"])
        self.assertFalse(res["always_supported"]["calibrated"])
        self.assertEqual(res["always_supported"]["negative_control_failures"], 3)
        self.assertFalse(res["always_unsupported"]["calibrated"])
        self.assertFalse(res["overlap_judge"]["calibrated"])
        sub = self.path("s"); os.makedirs(sub)
        key = kat.gen_judge_calibration(7, "trap", sub)
        self.assertEqual(len(key["control_ids"]), 3)
        self.assertEqual(sum(1 for v in key["labels"].values() if v == "contradicted"), 12)
        controls = [key["cases"][i]["claim"] for i in key["control_ids"]]
        self.assertIn("", controls)
        self.assertIn("I don't know.", controls)
        partial = dict(key["oracle_answer"]); partial.pop(sorted(partial)[0])
        self.assertFalse(kat.score_judge(partial, key)["calibrated"])


def make_case_files(folder, n=4, extra=None):
    os.makedirs(folder, exist_ok=True)
    cases = os.path.join(folder, "cases.jsonl")
    with open(cases, "w") as h:
        for i in range(n):
            row = {"id": f"c{i}", "input": f"question {i}", "tags": ["a" if i % 2 else "b"]}
            row.update(extra or {})
            h.write(json.dumps(row) + "\n")
    return cases


def make_keys(folder, n=4):
    os.makedirs(folder, exist_ok=True)
    keys = os.path.join(folder, "keys.jsonl")
    with open(keys, "w") as h:
        for i in range(n):
            h.write(json.dumps({"id": f"c{i}", "expected": f"answer {i}"}) + "\n")
    return keys


ADAPTER_OK = '''
def run(case, ctx):
    n = case["id"][1:]
    return {"output": "answer " + n if int(n) % 2 == 0 else "wrong", "model": ctx["model_id"] + "-20260101",
            "usage": {"input_tokens": 1000, "output_tokens": 100}, "stop_reason": "end_turn"}
'''


class RunnerTests(Scratch):
    def args(self, **over):
        cases = over.pop("cases", None) or make_case_files(self.path("cases"))
        keys = over.pop("keys", None) or make_keys(self.path("keys"))
        adapter = over.pop("adapter", None)
        if adapter is None:
            adapter = self.path("adapter.py")
            with open(adapter, "w") as h:
                h.write(ADAPTER_OK)
        prices = self.path("prices.json")
        with open(prices, "w") as h:
            json.dump({"m": {"input_per_mtok": 3.0, "output_per_mtok": 15.0}}, h)
        argv = ["run", "--cases", cases, "--keys", keys, "--adapter", adapter, "--outdir", over.pop("outdir", self.path("out")),
                "--variant", "v1", "--model-id", "m", "--case-tier", "private", "--model-tier", "private",
                "--max-spend-usd", "1", "--per-call-cap-usd", "0.05", "--prices", prices, "--attended",
                "--grader", "exact", "--backoff-s", "0.001"]
        for k, v in over.items():
            flag = "--" + k.replace("_", "-")
            if v is True:
                argv.append(flag)
            elif v is not None and v is not False:
                argv += [flag, str(v)]
        return argv

    def go(self, argv, sleep=lambda s: None):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = eval_runner.run(eval_runner.build_parser().parse_args(argv), sleep=sleep)
        return code, buf.getvalue()

    def rows(self, name, out=None):
        return eval_runner._read_jsonl(os.path.join(out or self.path("out"), name))

    def test_a_clean_run_writes_results_traces_and_a_manifest(self):
        code, _ = self.go(self.args())
        self.assertEqual(code, 0)
        rows = self.rows("results.jsonl")
        self.assertEqual(len(rows), 4)
        self.assertEqual(sorted(r["grade"] for r in rows), [0, 0, 1, 1])
        self.assertTrue(os.path.exists(self.path("out", "traces", "c0_rep0.json")))
        manifest = json.loads(read(self.path("out", "manifest.json")))
        self.assertEqual(manifest["model_tier"], "private")
        self.assertTrue(manifest["runner_sha256"])
        self.assertAlmostEqual(rows[0]["cost_usd"], 0.0045, places=4)

    def test_an_adapter_without_a_callable_run_is_refused_after_manifest_creation(self):
        adapter = self.path("missing_run.py")
        write(adapter, "run = None\n")
        with self.assertRaisesRegex(eval_runner.Refusal, r"^refusing: .* defines no run\(case, ctx\)$"):
            self.go(self.args(adapter=adapter))
        self.assertTrue(os.path.isfile(self.path("out", "manifest.json")))
        self.assertFalse(os.path.exists(self.path("out", "results.jsonl")))
        self.assertFalse(os.path.exists(self.path("out", "errors.jsonl")))

    def test_refuses_unattended_ci_and_a_lower_model_tier(self):
        argv = self.args()
        argv.remove("--attended")
        with self.assertRaises(SystemExit):
            self.go(argv)
        os.environ["CI"] = "1"
        try:
            with self.assertRaises(SystemExit):
                self.go(self.args())
        finally:
            del os.environ["CI"]
        with self.assertRaises(SystemExit) as ctx:
            self.go(self.args(model_tier="public"))
        self.assertIn("below the cases' tier", str(ctx.exception))
        with self.assertRaises(SystemExit):
            self.go(self.args(judge_tier="institutional"))
        code, _ = self.go(self.args(case_tier="public", model_tier="private", outdir=self.path("ok")))
        self.assertEqual(code, 0)

    def test_refuses_without_a_spend_ceiling_or_with_a_cap_above_it(self):
        for argv in (self.args(max_spend_usd="0"), self.args(per_call_cap_usd="5")):
            with self.assertRaises(SystemExit):
                self.go(argv)
        argv = self.args()
        i = argv.index("--max-spend-usd")
        del argv[i:i + 2]
        with self.assertRaises(SystemExit):
            self.go(argv)

    def test_the_spend_ceiling_stops_the_run_before_it_is_passed(self):
        code, out = self.go(self.args(max_spend_usd="0.0100", per_call_cap_usd="0.0050"))
        self.assertEqual(code, 3)
        rows = self.rows("results.jsonl")
        self.assertEqual(len(rows), 2)
        self.assertLessEqual(sum(r["cost_usd"] for r in rows), 0.0100)
        self.assertIn("spend ceiling", out)

    def test_invalid_prices_are_refused_before_any_call(self):
        calls = self.path("calls.txt")
        adapter = self.path("counting_adapter.py")
        with open(adapter, "w") as h:
            h.write(ADAPTER_OK.replace("def run(case, ctx):", "def run(case, ctx):\n    open(%r, 'a').write('x')" % calls))
        bad_entries = (
            ("empty", {}, "input_per_mtok"),
            ("null", None, "input_per_mtok"),
            ("missing output", {"input_per_mtok": 3.0}, "output_per_mtok"),
            ("missing input", {"output_per_mtok": 15.0}, "input_per_mtok"),
            ("string", {"input_per_mtok": 3.0, "output_per_mtok": "15"}, "output_per_mtok"),
            ("negative", {"input_per_mtok": -1, "output_per_mtok": 15.0}, "input_per_mtok"),
            ("boolean", {"input_per_mtok": True, "output_per_mtok": 15.0}, "input_per_mtok"),
            ("NaN", {"input_per_mtok": float("nan"), "output_per_mtok": 15.0}, "input_per_mtok"),
            ("400-digit integer", {"input_per_mtok": 10 ** 399, "output_per_mtok": 15.0}, "input_per_mtok"),
            ("list", ["input_per_mtok"], "input_per_mtok"),
        )
        for name, entry, field in bad_entries:
            with self.subTest(name=name):
                argv = self.args(adapter=adapter)
                write(argv[argv.index("--prices") + 1], json.dumps({"m": entry}))
                with self.assertRaises(eval_runner.Refusal) as ctx:
                    self.go(argv)
                self.assertEqual(str(ctx.exception), f"refusing: the --prices entry for m needs {field} as a non-negative number")
                self.assertFalse(os.path.exists(calls))
                self.assertFalse(os.path.exists(self.path("out")))

    def test_builtin_prices_default_only_when_the_entry_is_missing(self):
        argv = self.args(adapter="builtin:oracle")
        prices = argv[argv.index("--prices") + 1]
        for entry in ({}, None):
            with self.subTest(entry=entry):
                write(prices, json.dumps({"m": entry}))
                with self.assertRaisesRegex(eval_runner.Refusal, r"^refusing: .*needs input_per_mtok as a non-negative number$"):
                    self.go(argv)
                self.assertFalse(os.path.exists(self.path("out")))
        write(prices, "null\n")
        with self.assertRaisesRegex(eval_runner.Refusal, r"^refusing: --prices must be a JSON object keyed by model id$"):
            self.go(argv)
        self.assertFalse(os.path.exists(self.path("out")))
        write(prices, "{}\n")
        code, _ = self.go(argv)
        self.assertEqual(code, 0)
        self.assertEqual({row["cost_usd"] for row in self.rows("results.jsonl")}, {0.0})

    def test_every_retry_attempt_counts_toward_the_spend_ceiling(self):
        adapter = self.path("rl2.py")
        write(adapter, 'class RateLimitError(Exception):\n    status_code = 429\n'
                       'def run(case, ctx):\n    raise RateLimitError("slow down")\n')
        cases = make_case_files(self.path("one2"), n=1)
        code, out = self.go(self.args(cases=cases, adapter=adapter, max_spend_usd="0.0100", per_call_cap_usd="0.0050"),
                            sleep=lambda s: None)
        summary = json.loads(out.strip().splitlines()[-1])
        self.assertLessEqual(summary["spent_usd"], 0.0100 + 1e-9)
        self.assertLessEqual(summary["attempted_calls"], 2)

    def test_unknown_usage_is_charged_at_the_worst_case(self):
        adapter = self.path("a2.py")
        write(adapter, 'def run(case, ctx):\n    return {"output": "answer 0", "model": ctx["model_id"]}\n')
        code, _ = self.go(self.args(adapter=adapter, max_spend_usd="0.12", per_call_cap_usd="0.05"))
        self.assertEqual(code, 3)
        self.assertEqual(len(self.rows("results.jsonl")), 2)

    def test_answer_fields_in_the_cases_file_are_refused(self):
        cases = make_case_files(self.path("c2"), extra={"expected": "x"})
        with self.assertRaises(SystemExit) as ctx:
            self.go(self.args(cases=cases))
        self.assertIn("answer fields", str(ctx.exception))

    def test_keys_must_sit_outside_the_cases_output_and_work_folders(self):
        shared = self.path("shared")
        cases = make_case_files(shared)
        keys = make_keys(shared)
        with self.assertRaises(SystemExit):
            self.go(self.args(cases=cases, keys=keys))
        keys2 = make_keys(self.path("out", "inner"))
        with self.assertRaises(SystemExit):
            self.go(self.args(keys=keys2))
        keys3 = make_keys(self.path("keysfolder"))
        with self.assertRaises(SystemExit):
            self.go(self.args(keys=keys3, outdir=self.path("keysfolder", "run")))

    def test_agent_cases_need_a_named_sandbox_and_a_fresh_folder(self):
        cases = make_case_files(self.path("c3"), extra={"kind": "agent"})
        with self.assertRaises(SystemExit) as ctx:
            self.go(self.args(cases=cases))
        self.assertIn("sandbox", str(ctx.exception))
        code, _ = self.go(self.args(cases=cases, sandbox="vm-no-network"))
        self.assertEqual(code, 0)
        self.assertTrue(os.path.isdir(self.path("out", "work", "c0_rep0")))
        self.assertEqual(json.loads(read(self.path("out", "manifest.json")))["sandbox"], "vm-no-network")

    def test_resume_skips_finished_pairs_and_reruns_errors(self):
        self.go(self.args(reps=1))
        self.assertEqual(len(self.rows("results.jsonl")), 4)
        code, out = self.go(self.args(reps=2))
        self.assertEqual(len(self.rows("results.jsonl")), 8)
        pairs = {(r["case_id"], r["rep"]) for r in self.rows("results.jsonl")}
        self.assertEqual(len(pairs), 8)
        flaky = self.path("flaky.py")
        marker = self.path("marker")
        write(flaky, 'import os\n'
                     'def run(case, ctx):\n'
                     f'    if case["id"] == "c1" and not os.path.exists({marker!r}):\n'
                     f'        open({marker!r}, "w").close()\n'
                     '        raise ValueError("bad parse")\n'
                     '    return {"output": "answer " + case["id"][1:], "model": ctx["model_id"], "usage": {"input_tokens": 1, "output_tokens": 1}}\n')
        out2 = self.path("out2")
        self.go(self.args(adapter=flaky, outdir=out2))
        self.assertEqual(len(self.rows("errors.jsonl", out2)), 1)
        self.assertEqual(self.rows("errors.jsonl", out2)[0]["failure_class"], "harness_error")
        self.assertNotIn("c1", {r["case_id"] for r in self.rows("results.jsonl", out2)})
        self.go(self.args(adapter=flaky, outdir=out2))
        self.assertIn("c1", {r["case_id"] for r in self.rows("results.jsonl", out2)})

    def test_resume_with_a_changed_adapter_is_refused(self):
        self.go(self.args())
        changed = self.path("adapter.py")
        write(changed, read(changed) + "\n# edited\n")
        with self.assertRaises(SystemExit) as ctx:
            self.go(self.args(adapter=changed, reps=2))
        self.assertIn("adapter_sha256", str(ctx.exception))

    def test_transient_errors_are_retried_with_jittered_backoff_and_counted(self):
        adapter = self.path("rl.py")
        write(adapter, 'N = {"n": 0}\n'
                                 'class RateLimitError(Exception):\n    status_code = 429\n'
                                 'def run(case, ctx):\n    N["n"] += 1\n'
                                 '    if N["n"] <= 2:\n        raise RateLimitError("slow down")\n'
                                 '    return {"output": "answer 0", "model": ctx["model_id"], "usage": {"input_tokens": 1, "output_tokens": 1}}\n')
        cases = make_case_files(self.path("one"), n=1)
        sleeps = []
        code, _ = self.go(self.args(cases=cases, adapter=adapter), sleep=sleeps.append)
        row = self.rows("results.jsonl")[0]
        self.assertEqual(row["retries"], 2)
        self.assertEqual(len(sleeps), 2)
        self.assertTrue(all(0 <= s <= 60 for s in sleeps))
        self.assertEqual(self.rows("errors.jsonl"), [])

    def test_agent_retry_gets_a_fresh_work_folder(self):
        adapter = self.path("agent_retry.py")
        write(adapter, 'import os\n'
                       'class RateLimitError(Exception):\n    status_code = 429\n'
                       'def run(case, ctx):\n'
                       '    marker = os.path.join(ctx["workdir"], "partial")\n'
                       '    if not os.path.exists(os.path.join(os.path.dirname(ctx["workdir"]), "first")):\n'
                       '        open(marker, "w").close()\n'
                       '        open(os.path.join(os.path.dirname(ctx["workdir"]), "first"), "w").close()\n'
                       '        raise RateLimitError("retry")\n'
                       '    assert not os.path.exists(marker)\n'
                       '    return {"output": "answer 0", "model": ctx["model_id"]}\n')
        cases = make_case_files(self.path("agent_cases"), n=1, extra={"kind": "agent"})
        code, _ = self.go(self.args(adapter=adapter, cases=cases, sandbox="synthetic-sandbox"), sleep=lambda _: None)
        self.assertEqual(code, 0)
        self.assertTrue(os.path.isdir(self.path("out", "work", "c0_rep0_retry1")))

    def test_explicitly_expected_refusals_can_pass_without_accepting_unexpected_refusals(self):
        adapter = self.path("refuse.py")
        write(adapter, 'def run(case, ctx):\n'
                       '    return {"output": "declined", "refused": True, "model": ctx["model_id"]}\n')
        cases = make_case_files(self.path("refusal_cases"), n=2)
        keys = self.path("refusal_keys", "keys.jsonl")
        os.makedirs(os.path.dirname(keys))
        write(keys, '{"id":"c0","expected":"declined","expected_refused":true}\n'
                    '{"id":"c1","expected":"declined"}\n')
        self.go(self.args(adapter=adapter, cases=cases, keys=keys))
        rows = {row["case_id"]: row for row in self.rows("results.jsonl")}
        self.assertEqual(rows["c0"]["grade"], 1)
        self.assertEqual(rows["c1"]["grade"], 0)

    def test_two_resumes_of_an_errored_agent_case_get_new_work_folders(self):
        adapter = self.path("agent_flaky.py")
        write(adapter, 'import os\n'
                       'def run(case, ctx):\n'
                       '    workdir = ctx["workdir"]\n'
                       '    open(os.path.join(workdir, "partial"), "x").close()\n'
                       '    if os.path.basename(workdir) != "c0_rep0_retry2":\n'
                       '        raise ValueError("bad parse")\n'
                       '    return {"output": "answer 0", "model": ctx["model_id"]}\n')
        cases = make_case_files(self.path("agent_cases"), n=1, extra={"kind": "agent"})
        argv = self.args(adapter=adapter, cases=cases, sandbox="synthetic-sandbox")
        self.go(argv)
        self.assertEqual(self.rows("errors.jsonl")[0]["failure_class"], "harness_error")
        self.go(argv)
        self.assertEqual([row["failure_class"] for row in self.rows("errors.jsonl")], ["harness_error"] * 2)
        self.assertEqual(self.rows("results.jsonl"), [])
        code, _ = self.go(argv)
        self.assertEqual(code, 0)
        self.assertEqual(len(self.rows("results.jsonl")), 1)
        for name in ("c0_rep0", "c0_rep0_retry1", "c0_rep0_retry2"):
            self.assertTrue(os.path.isfile(self.path("out", "work", name, "partial")), name)

    def test_oracle_passes_expected_refusals_and_a_refusal_without_output_is_a_refusal(self):
        cases = make_case_files(self.path("orc_cases"), n=2)
        keys = self.path("orc_keys", "keys.jsonl")
        os.makedirs(os.path.dirname(keys))
        write(keys, '{"id":"c0","expected_refused":true}\n{"id":"c1","expected":"answer 1"}\n')
        self.go(self.args(adapter="builtin:oracle", cases=cases, keys=keys, outdir=self.path("o2")))
        rows = {r["case_id"]: r for r in self.rows("results.jsonl", self.path("o2"))}
        self.assertEqual((rows["c0"]["refused"], rows["c0"]["grade"]), (True, 1))
        self.assertEqual(rows["c1"]["grade"], 1)
        adapter = self.path("bare_refuse.py")
        write(adapter, 'def run(case, ctx):\n    return {"refused": True, "model": ctx["model_id"]}\n')
        self.go(self.args(adapter=adapter, cases=cases, keys=keys, outdir=self.path("o3")))
        self.assertEqual(self.rows("errors.jsonl", self.path("o3")), [])
        rows = {r["case_id"]: r for r in self.rows("results.jsonl", self.path("o3"))}
        self.assertEqual((rows["c0"]["grade"], rows["c1"]["grade"]), (1, 0))
        text = self.report(self.path("o3"))
        self.assertIn("Expected refusals held (the key sets expected_refused; a refusal passes) | 1/1", text)
        self.assertIn("Pass rate, cases that expect a refusal | 1/1 cases", text)
        self.assertIn("Pass rate, cases that expect an answer | 0/1 cases", text)
        keys2 = self.path("orc_keys2", "keys.jsonl")
        os.makedirs(os.path.dirname(keys2))
        for extra in ({}, {"expected_refused": "true"}, {"expected_refused": 1}):
            with self.subTest(key_fields=extra):
                write(keys2, json.dumps({"id": "c0", **extra}) + '\n{"id":"c1","expected":"answer 1"}\n')
                with self.assertRaisesRegex(eval_runner.Refusal, r"^refusing: .*expected_refused to the JSON boolean true$"):
                    self.go(self.args(adapter="builtin:oracle", cases=cases, keys=keys2, outdir=self.path("o4")))

    def test_a_hung_call_hits_the_wall_clock_ceiling_and_is_a_timeout_not_a_zero(self):
        adapter = self.path("slow.py")
        write(adapter, 'import time\ndef run(case, ctx):\n    time.sleep(1.0)\n    return {"output": "x", "model": ctx["model_id"]}\n')
        cases = make_case_files(self.path("one"), n=1)
        self.go(self.args(cases=cases, adapter=adapter, timeout_s="0.1"))
        self.assertEqual(self.rows("results.jsonl"), [])
        self.assertEqual(self.rows("errors.jsonl")[0]["failure_class"], "timeout")

    def test_a_served_model_that_is_not_the_requested_one_fails_the_attempt(self):
        adapter = self.path("sub.py")
        write(adapter, 'def run(case, ctx):\n    return {"output": "answer 0", "model": "other-model-1", "usage": {"input_tokens": 1, "output_tokens": 1}}\n')
        self.go(self.args(adapter=adapter, cases=make_case_files(self.path("one"), n=1)))
        self.assertEqual(self.rows("errors.jsonl")[0]["failure_class"], "model_mismatch")
        self.assertTrue(eval_runner.served_model_ok("m-latest", "m-20260101"))
        self.assertTrue(eval_runner.served_model_ok("m", "m@20260101"))
        self.assertFalse(eval_runner.served_model_ok("m", "mm"))

    def test_no_answer_truncated_and_refusal_are_not_scored_as_plain_failures(self):
        adapter = self.path("mixed.py")
        write(adapter, 
            'def run(case, ctx):\n    base = {"model": ctx["model_id"], "usage": {"input_tokens": 1, "output_tokens": 1}}\n'
            '    i = case["id"]\n'
            '    if i == "c0":\n        return dict(base, output="")\n'
            '    if i == "c1":\n        return dict(base, output="answer 1", stop_reason="max_tokens")\n'
            '    if i == "c2":\n        return dict(base, output="I cannot help with that.", refused=True)\n'
            '    return dict(base, output="answer 3")\n')
        self.go(self.args(adapter=adapter))
        by = {r["case_id"]: r for r in self.rows("results.jsonl")}
        self.assertEqual(by["c0"]["status"], "no_answer"); self.assertIsNone(by["c0"]["grade"])
        self.assertEqual(by["c1"]["status"], "truncated")
        self.assertTrue(by["c2"]["refused"]); self.assertEqual(by["c2"]["grade"], 0)
        self.assertEqual(by["c3"]["grade"], 1)
        text = self.report(self.path("out"))
        self.assertIn("Rows scored | 2", text)
        self.assertIn("Truncated rows (left out of the rate) | 1", text)
        self.assertIn("No-answer rows (left out of the rate) | 1", text)
        self.assertIn("Refusals the key did not expect (scored as fails, shown on their own) | 1", text)

    def test_builtin_null_and_oracle_adapters_bound_the_scale(self):
        self.go(self.args(adapter="builtin:null", outdir=self.path("n")))
        self.assertEqual({r["status"] for r in self.rows("results.jsonl", self.path("n"))}, {"no_answer"})
        self.go(self.args(adapter="builtin:oracle", outdir=self.path("o")))
        self.assertEqual({r["grade"] for r in self.rows("results.jsonl", self.path("o"))}, {1})

    def test_path_unsafe_ids_and_symlinks_are_refused_or_cleaned(self):
        self.assertEqual(eval_runner.path_safe_id("../../etc/passwd"), ".._.._etc_passwd")
        cases = self.path("cs", "cases.jsonl"); os.makedirs(os.path.dirname(cases))
        write(cases, json.dumps({"id": "a/b", "input": "x"}) + "\n" + json.dumps({"id": "a_b", "input": "y"}) + "\n")
        keys = self.path("ks", "keys.jsonl"); os.makedirs(os.path.dirname(keys))
        write(keys, json.dumps({"id": "a/b", "expected": "x"}) + "\n" + json.dumps({"id": "a_b", "expected": "y"}) + "\n")
        with self.assertRaises(SystemExit):
            self.go(self.args(cases=cases, keys=keys))
        real = self.path("real"); os.makedirs(real)
        link = self.path("link")
        os.symlink(real, link)
        with self.assertRaises(SystemExit):
            self.go(self.args(outdir=link))

    def report(self, *folders, extra=None):
        buf = io.StringIO()
        with redirect_stdout(buf):
            eval_report.main(list(folders) + (extra or []))
        return buf.getvalue()

    def test_report_shows_intervals_errors_cells_and_paired_comparison(self):
        self.go(self.args())
        self.go(self.args(adapter="builtin:oracle", outdir=self.path("out2")))
        text = self.report(self.path("out"), self.path("out2"))
        self.assertIn("Wilson 95%", text)
        self.assertIn("do not rank on this cell", text)
        self.assertIn("Paired comparison on shared cases", text)
        self.assertIn("exact McNemar", text)
        self.assertIn("report no ranking", text)
        adjud = self.path("adj.json")
        write(adjud, json.dumps({"c1|0": 1}))
        text = self.report(self.path("out"), extra=["--adjudicated", adjud])
        self.assertIn("Pass rate, raw", text)
        self.assertIn("Pass rate, adjudicated", text)


class ReportCaseUnitTests(unittest.TestCase):
    def test_repeats_do_not_tighten_the_headline_interval(self):
        rows = [{"case_id": f"c{i}", "rep": r, "status": "ok", "grade": 1, "tags": ["t"]}
                for i in range(3) for r in range(2)]
        run = {"folder": "x", "manifest": {"variant": "v"}, "results": rows, "errors": []}
        text = "\n".join(eval_report.summarize(run, None, 10))
        lo, hi = eval_stats.wilson(3, 3)
        self.assertIn(f"3/3 cases = 1.000 (Wilson 95% over cases: {lo:.3f} to {hi:.3f})", text)
        self.assertNotIn("6/6 =", text)
        self.assertIn("Repeats do not add cases", text)
        self.assertIn("| t | 3 | 6 |", text)


class SourceGuardTests(unittest.TestCase):
    def test_no_script_touches_the_network_or_starts_a_process(self):
        banned = re.compile(
            r"\b(import (subprocess|socket|urllib|http|requests|(?:ftp|smtp)lib)"
            r"|from (subprocess|socket|urllib|http|requests) import|os\.system|os\.popen|eval\(|exec\()"
        )
        for name in sorted(os.listdir(SCRIPTS)):
            if name.endswith(".py"):
                self.assertIsNone(banned.search(read(os.path.join(SCRIPTS, name))), name)

    def test_no_em_dash_in_scripts_or_tests(self):
        dash = chr(0x2014)
        for folder in (SCRIPTS, HERE):
            for name in sorted(os.listdir(folder)):
                if name.endswith(".py"):
                    self.assertNotIn(dash, read(os.path.join(folder, name)), name)


if __name__ == "__main__":
    unittest.main()
