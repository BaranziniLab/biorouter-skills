"""Tests for the network-analysis scripts. Invented data only; no network access.

Run:  python3 -W error -I tests/test_scripts.py
"""
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
SCRIPTS = os.path.join(SKILL, "scripts")
EXAMPLE = os.path.join(SKILL, "assets", "example")
sys.path.insert(0, SCRIPTS)

import networkx as nx  # noqa: E402

import _netio  # noqa: E402
import community_stability  # noqa: E402
import network_medicine  # noqa: E402


def run(script, *args, expect=0):
    proc = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, script), *args],
                          capture_output=True, text=True, timeout=300)
    if proc.returncode != expect:
        raise AssertionError(f"{script} {args}: exit {proc.returncode}, wanted {expect}\n{proc.stderr}\n{proc.stdout[:500]}")
    return proc


def put(path, text):
    with open(path, "w") as f:
        f.write(text)


def write_edges(path, edges, header="source\ttarget\tweight", sep="\t"):
    with open(path, "w") as f:
        f.write(header + "\n")
        for e in edges:
            f.write(sep.join(str(x) for x in e) + "\n")


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def path(self, name):
        return os.path.join(self.dir, name)


class GraphAudit(Base):
    def test_example_is_clean_and_notes_the_isolate_gap(self):
        out = json.loads(run("graph_audit.py", os.path.join(EXAMPLE, "edges.tsv"), "--nodes", os.path.join(EXAMPLE, "nodes.txt"),
                             "--weight-meaning", "similarity").stdout)
        self.assertEqual(out["nodes"], 80)
        self.assertEqual(out["isolates"], 1)           # one node exists only in the node table
        self.assertEqual(out["problems"], [])

    def test_repeats_loops_and_bad_weights(self):
        p = self.path("e.tsv")
        write_edges(p, [("a", "b", 1), ("b", "a", 2), ("c", "c", 1), ("c", "d", ""), ("d", "e", "x"), ("e", "f", "-1")])
        out = json.loads(run("graph_audit.py", p, "--weight-meaning", "distance").stdout)
        self.assertEqual(out["repeated_rows"], 1)
        self.assertEqual(out["self_loop_rows"], 1)
        self.assertEqual(out["weights"]["bad"]["missing"], 1)
        self.assertEqual(out["weights"]["bad"]["not a number"], 1)
        self.assertTrue(any("negative" in x for x in out["problems"]))
        run("graph_audit.py", p, "--weight-meaning", "distance", "--fail-on-problems", expect=1)

    def test_weight_without_meaning_is_a_note(self):
        p = self.path("e.tsv")
        write_edges(p, [("a", "b", 1), ("b", "c", 2)])
        out = json.loads(run("graph_audit.py", p).stdout)
        self.assertTrue(any("not a distance" in n for n in out["notes"]))

    def test_directed_reciprocal_pairs(self):
        p = self.path("e.tsv")
        write_edges(p, [("a", "b", 1), ("b", "a", 1), ("b", "c", 1)])
        out = json.loads(run("graph_audit.py", p, "--directed").stdout)
        self.assertEqual(out["reciprocal_pairs"], 1)
        self.assertEqual(out["edges"], 3)

    def test_node_missing_from_table_is_a_problem(self):
        p, n = self.path("e.tsv"), self.path("n.txt")
        write_edges(p, [("a", "b", 1)])
        put(n, "a\n")
        out = json.loads(run("graph_audit.py", p, "--nodes", n).stdout)
        self.assertTrue(any("absent from the node table" in x for x in out["problems"]))

    def test_refusals(self):
        p = self.path("bad.tsv")
        put(p, "x\ty\n1\t2\n")
        self.assertIn("no recognised source and target", run("graph_audit.py", p, expect=2).stderr)
        write_edges(self.path("many.tsv"), [(i, i + 1, 1) for i in range(20)])
        self.assertIn("more than 5 edge rows", run("graph_audit.py", self.path("many.tsv"), "--max-edges", "5", expect=2).stderr)
        self.assertIn("not a regular file", run("graph_audit.py", self.dir, expect=2).stderr)

    def test_will_not_overwrite_output(self):
        out = self.path("o.json")
        args = (os.path.join(EXAMPLE, "edges.tsv"), "--out", out)
        run("graph_audit.py", *args)
        self.assertIn("exists", run("graph_audit.py", *args, expect=2).stderr)
        run("graph_audit.py", *args, "--force")


class Communities(Base):
    def test_leiden_uses_modularity_not_cpm(self):
        # NetworkX 3.7 leiden_communities defaults to the Constant Potts Model, which on this graph
        # returns one community per node. The script must ask for modularity.
        out = json.loads(run("community_stability.py", os.path.join(EXAMPLE, "edges.tsv"), "--seeds", "4").stdout)
        block = out["resolutions"][0]
        self.assertLessEqual(block["communities"]["max"], 8)
        self.assertGreater(block["modularity"]["median"], 0.4)

    def test_planted_is_more_stable_than_random(self):
        planted = os.path.join(EXAMPLE, "edges.tsv")
        er = nx.gnm_random_graph(79, 252, seed=3)
        p = self.path("er.tsv")
        write_edges(p, [(f"G{u:03d}", f"G{v:03d}", 1) for u, v in er.edges()])
        a = json.loads(run("community_stability.py", planted, "--seeds", "8").stdout)["resolutions"][0]
        b = json.loads(run("community_stability.py", p, "--seeds", "8").stdout)["resolutions"][0]
        self.assertGreater(a["adjusted_rand_between_runs"]["median"], b["adjusted_rand_between_runs"]["median"])
        self.assertGreater(a["node_stability"]["median"], b["node_stability"]["median"])

    def test_null_comparison_flags_planted_structure(self):
        out = json.loads(run("community_stability.py", os.path.join(EXAMPLE, "edges.tsv"), "--seeds", "4", "--null", "12").stdout)
        nc = out["null_comparison"]
        self.assertGreater(nc["observed"], nc["null_mean"] + 5 * nc["null_sd"])
        self.assertLess(nc["empirical_p_one_sided"], 0.1)

    def test_adjusted_rand_known_values(self):
        self.assertAlmostEqual(community_stability.adjusted_rand([0, 0, 1, 1], [5, 5, 7, 7]), 1.0)
        self.assertLess(community_stability.adjusted_rand([0, 0, 1, 1], [0, 1, 0, 1]), 0.01)

    def test_bad_arguments(self):
        e = os.path.join(EXAMPLE, "edges.tsv")
        self.assertIn("at least 2", run("community_stability.py", e, "--seeds", "1", expect=2).stderr)
        self.assertIn("positive", run("community_stability.py", e, "--resolutions", "0", expect=2).stderr)
        self.assertIn("comma-separated", run("community_stability.py", e, "--resolutions", "a", expect=2).stderr)


class NullModels(Base):
    def test_swaps_keep_degrees(self):
        import null_models
        G = nx.gnm_random_graph(60, 200, seed=2)
        before = sorted(d for _, d in G.degree())
        H = G.copy()
        null_models.swap(nx, H, False, 2000, 5)
        self.assertEqual(sorted(d for _, d in H.degree()), before)
        self.assertNotEqual(set(map(frozenset, G.edges())), set(map(frozenset, H.edges())))
        D = nx.gnm_random_graph(40, 150, seed=2, directed=True)
        ins, outs = sorted(d for _, d in D.in_degree()), sorted(d for _, d in D.out_degree())
        null_models.swap(nx, D, True, 1000, 5)
        self.assertEqual(sorted(d for _, d in D.in_degree()), ins)
        self.assertEqual(sorted(d for _, d in D.out_degree()), outs)

    def test_planted_clustering_exceeds_null_and_is_reproducible(self):
        e = os.path.join(EXAMPLE, "edges.tsv")
        a = json.loads(run("null_models.py", e, "--n", "30", "--seed", "4", "--mixing-check").stdout)
        b = json.loads(run("null_models.py", e, "--n", "30", "--seed", "4").stdout)
        self.assertGreater(a["z"], 5)
        self.assertEqual(a["p_greater"], b["p_greater"])
        self.assertEqual(a["null_mean"], b["null_mean"])
        self.assertAlmostEqual(a["smallest_possible_p"], 1 / 31, places=4)
        self.assertEqual(a["mixing_check"]["one_chain"][-1]["swaps_per_edge"], 20)

    def test_directed_run_and_small_graph_refusal(self):
        g = nx.gnm_random_graph(50, 200, seed=1, directed=True)
        p = self.path("d.tsv")
        write_edges(p, [(f"n{u}", f"n{v}", 1) for u, v in g.edges()])
        out = json.loads(run("null_models.py", p, "--directed", "--n", "20", "--statistic", "largest_component_fraction").stdout)
        self.assertEqual(out["graphs_used"], 20)
        tiny = self.path("t.tsv")
        write_edges(tiny, [("a", "b", 1), ("b", "c", 1)])
        self.assertIn("at least 4 edges", run("null_models.py", tiny, expect=2).stderr)
        self.assertIn("at least 10", run("null_models.py", p, "--n", "3", expect=2).stderr)


class NetworkMedicine(Base):
    e = os.path.join(EXAMPLE, "edges.tsv")
    seeds = os.path.join(EXAMPLE, "seeds.txt")
    targets = os.path.join(EXAMPLE, "targets.txt")

    def nm(self, *args, expect=0):
        return run("network_medicine.py", *args, expect=expect)

    def test_rwr_excludes_seeds_converges_and_is_reproducible(self):
        a = json.loads(self.nm("rwr", self.e, "--seeds", self.seeds, "--top", "10", "--n", "30").stdout)
        b = json.loads(self.nm("rwr", self.e, "--seeds", self.seeds, "--top", "10", "--n", "30").stdout)
        seeds = {"G001", "G004", "G006", "G009", "G012", "G015"}
        self.assertEqual(a, b)
        self.assertTrue(seeds.isdisjoint({r["node"] for r in a["top"]}))
        scores = [r["score"] for r in a["top"]]
        self.assertEqual(scores, sorted(scores, reverse=True))
        # most of the top ranks fall in the seeds' own planted module (nodes G001 to G020)
        in_module = sum(1 for r in a["top"] if int(r["node"][1:]) <= 20)
        self.assertGreaterEqual(in_module, 6)

    def test_rwr_leave_one_out_beats_degree_on_planted_module(self):
        out = json.loads(self.nm("rwr", self.e, "--seeds", self.seeds, "--top", "3", "--n", "0", "--loo").stdout)
        loo = out["leave_one_out"]
        self.assertEqual(len(loo["per_seed"]), 6)
        self.assertLess(loo["median_percentile"], loo["median_percentile_by_degree_alone"])
        self.assertLess(loo["median_percentile"], 30)

    def test_rwr_scores_sum_to_one(self):
        import numpy as np
        import scipy.sparse as sp
        G = nx.karate_club_graph()
        nodes = sorted(G)
        A = nx.to_scipy_sparse_array(G, nodelist=nodes, format="csr", dtype=float)
        W = (A @ sp.diags(1.0 / np.asarray(A.sum(axis=1)).ravel())).tocsr()
        p0 = np.zeros(len(nodes)); p0[[0, 33]] = 0.5
        p, it = network_medicine.rwr_scores(np, sp, W, p0, 0.5, 1e-12, 10000)
        self.assertAlmostEqual(float(p.sum()), 1.0, places=9)
        self.assertLess(it, 10000)

    def test_rwr_reports_absent_seeds_and_refuses_too_few(self):
        s = self.path("s.txt")
        put(s, "G001\nG002\nZZZ9\n")
        out = json.loads(self.nm("rwr", self.e, "--seeds", s, "--top", "3", "--n", "0").stdout)
        self.assertEqual(out["seeds_not_in_network"], ["ZZZ9"])
        self.assertIsNone(out["top"][0]["empirical_p"])
        put(s, "G001\nZZZ9\n")
        self.assertIn("need at least 2", self.nm("rwr", self.e, "--seeds", s, expect=2).stderr)
        self.assertIn("strictly between", self.nm("rwr", self.e, "--seeds", self.seeds, "--restart", "1", expect=2).stderr)

    def test_module_separates_connected_from_scattered(self):
        connected = self.path("c.txt")
        # nodes of one planted module that touch each other (found from the graph itself)
        Gx, _ = _netio.load_simple_graph(self.e)
        comp = [n for n in Gx if 1 <= int(n[1:]) <= 20]
        sub = Gx.subgraph(comp)
        core = sorted(max(nx.connected_components(sub), key=len))[:8]
        put(connected, "\n".join(core))
        scattered = self.path("x.txt")
        put(scattered, "\n".join(["G001", "G021", "G041", "G061", "G002", "G022", "G042", "G062"]))
        c = json.loads(self.nm("module", self.e, "--seeds", connected, "--n", "300").stdout)
        s = json.loads(self.nm("module", self.e, "--seeds", scattered, "--n", "300").stdout)
        self.assertGreater(c["observed_largest_component"], s["observed_largest_component"])
        self.assertLess(c["empirical_p_greater"], 0.05)
        self.assertGreater(s["empirical_p_greater"], 0.05)

    def test_proximity_near_is_smaller_than_far(self):
        near, far = self.path("n.txt"), self.path("f.txt")
        put(near, "\n".join(["G002", "G003", "G006"]))
        put(far, "\n".join(["G062", "G063", "G070"]))
        seeds = self.path("s.txt")
        put(seeds, "\n".join(["G001", "G004", "G005", "G007"]))
        a = json.loads(self.nm("proximity", self.e, "--seeds", seeds, "--targets", near, "--n", "200").stdout)
        b = json.loads(self.nm("proximity", self.e, "--seeds", seeds, "--targets", far, "--n", "200").stdout)
        self.assertLess(a["closest_distance"], b["closest_distance"])
        self.assertLess(a["empirical_p_less"], b["empirical_p_less"])

    def test_proximity_drops_nodes_outside_the_largest_component(self):
        p = self.path("two.tsv")
        edges = [(f"a{i}", f"a{i+1}", 1) for i in range(30)] + [(f"a{i}", f"a{i+2}", 1) for i in range(0, 28, 3)]
        edges += [("x1", "x2", 1), ("x2", "x3", 1)]
        write_edges(p, edges)
        s, t = self.path("s.txt"), self.path("t.txt")
        put(s, "a1\na2\na3\nx1\n")
        put(t, "a20\na25\na28\nx3\n")
        out = json.loads(self.nm("proximity", p, "--seeds", s, "--targets", t, "--n", "30", "--min-bin", "3").stdout)
        self.assertEqual(out["network"]["nodes_dropped_outside_largest_component"], 3)
        self.assertEqual(out["seeds_not_in_network"], ["x1"])
        self.assertEqual(out["targets_not_in_network"], ["x3"])

    def test_degree_bins_have_minimum_size_and_matched_draws_stay_in_bin(self):
        G = nx.barabasi_albert_graph(300, 3, seed=1)
        bins, where = network_medicine.degree_bins(G, 20)
        self.assertTrue(all(len(b) >= 20 for b in bins))
        rng = random.Random(1)
        nodes = [0, 1, 2, 3, 4]
        drawn = network_medicine.draw_matched(rng, bins, where, nodes)
        self.assertEqual(len(set(drawn)), len(drawn))
        self.assertTrue(all(where[a] == where[b] for a, b in zip(nodes, drawn)))

    def test_refuses_empty_network_and_few_null_sets(self):
        p = self.path("e.tsv")
        write_edges(p, [])
        self.assertIn("no edges", self.nm("module", p, "--seeds", self.seeds, expect=2).stderr)
        self.assertIn("at least 20", self.nm("module", self.e, "--seeds", self.seeds, "--n", "5", expect=2).stderr)


class Hygiene(unittest.TestCase):
    FORBIDDEN = ("import socket", "urllib", "requests", "http.client", "subprocess", "pickle", "marshal",
                 "eval(", "exec(", "os.system", "__import__(\"subprocess", "ftplib", "smtplib")

    def test_scripts_make_no_network_calls_and_run_no_code(self):
        for name in sorted(os.listdir(SCRIPTS)):
            if not name.endswith(".py"):
                continue
            with open(os.path.join(SCRIPTS, name), encoding="utf-8") as fh:
                text = fh.read()
            for bad in self.FORBIDDEN:
                self.assertNotIn(bad, text, f"{name} contains {bad!r}")


if __name__ == "__main__":
    unittest.main()
