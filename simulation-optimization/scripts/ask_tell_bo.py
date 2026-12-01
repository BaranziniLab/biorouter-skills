#!/usr/bin/env python3
"""Ask and tell Bayesian optimisation with a person's approval before anything physical is run.

A deliberately small loop (Gaussian process with a squared-exponential kernel, expected
improvement over a random candidate pool, continuous box only, minimisation) that shows the
shape of a closed loop around a real experiment:

  ask      writes proposals to the state file as "awaiting_approval". It runs nothing.
  approve  is run by the PERSON, who reads the proposed settings and the physical step first.
           An agent must not run it, and the lab step is not started until it is done.
  tell     records a measured value, and only for an approved proposal.
  fail     records that an approved run failed or was invalid (contamination, instrument fault),
           with its reason. The proposal is kept, never deleted and never given an imputed value,
           and it is left out of the model fit.
  withdraw drops a proposal that was never run (awaiting approval, or approved but not started),
           with its reason, so that a new ask is possible. It is kept in the file as withdrawn.

For integer or categorical inputs, constraints, noise models, batches or many dimensions use
BoTorch or Ax (references/bayesian-optimization.md); keep the same ask, approve, tell gate.
Needs numpy. No network.

Usage:
  python3 -I ask_tell_bo.py ask     state.json [--n 2] [--bounds-file bounds.json] [--seed 0]
  python3 -I ask_tell_bo.py approve state.json --ids 1,2 --by "Name"
  python3 -I ask_tell_bo.py tell    state.json --id 1 --value 0.83
  python3 -I ask_tell_bo.py fail    state.json --id 1 --reason "sample contaminated"
  python3 -I ask_tell_bo.py withdraw state.json --ids 2,3 --reason "step cancelled"
  python3 -I ask_tell_bo.py status  state.json
  python3 -I ask_tell_bo.py selftest

bounds.json: {"names": ["temp_C", "ph"], "bounds": [[20, 40], [6.5, 8.0]], "initial": 4}
"""
import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _save(path, state):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
    tmp.replace(path)


def _kernel(a, b, ls):
    d2 = ((a[:, None, :] - b[None, :, :]) / ls) ** 2
    return np.exp(-0.5 * d2.sum(-1))


def _fit(X, y):
    """Pick a length scale by marginal likelihood from a small grid. Returns (ls, L, alpha, mu, sd)."""
    mu, sd = y.mean(), y.std() or 1.0
    z = (y - mu) / sd
    best = None
    for ls in (0.1, 0.2, 0.4, 0.8, 1.6):
        K = _kernel(X, X, ls) + 1e-4 * np.eye(len(X))
        try:
            L = np.linalg.cholesky(K)
        except np.linalg.LinAlgError:
            continue
        alpha = np.linalg.solve(L.T, np.linalg.solve(L, z))
        ll = -0.5 * z @ alpha - np.log(np.diag(L)).sum()
        if best is None or ll > best[0]:
            best = (ll, ls, L, alpha)
    if best is None:
        raise RuntimeError("the kernel matrix was not positive definite for any length scale")
    return best[1], best[2], best[3], mu, sd


def _expected_improvement(Xc, X, y, fit):
    from math import erf, pi, sqrt
    ls, L, alpha, mu, sd = fit
    Ks = _kernel(Xc, X, ls)
    mean = Ks @ alpha
    v = np.linalg.solve(L, Ks.T)
    var = np.clip(1.0 - (v ** 2).sum(0), 1e-12, None)
    s = np.sqrt(var)
    best = (y.min() - mu) / sd
    gap = best - mean
    z = gap / s
    cdf = 0.5 * (1 + np.vectorize(erf)(z / sqrt(2)))
    pdf = np.exp(-0.5 * z ** 2) / sqrt(2 * pi)
    return gap * cdf + s * pdf


def _validate_spec(spec):
    """Refuse a malformed bounds file with a plain message before any state is written."""
    for key in ("names", "bounds"):
        if key not in spec:
            raise SystemExit(f"bounds file error: missing '{key}'")
    names, bounds = spec["names"], spec["bounds"]
    if not isinstance(names, list) or not names or not all(isinstance(x, str) and x for x in names):
        raise SystemExit("bounds file error: names must be a non-empty list of non-empty strings")
    if len(set(names)) != len(names):
        raise SystemExit("bounds file error: names must be unique")
    if not isinstance(bounds, list) or len(bounds) != len(names):
        raise SystemExit(f"bounds file error: {len(names)} names but "
                         f"{len(bounds) if isinstance(bounds, list) else 'no'} bounds rows; give one [low, high] pair per name")
    for nm, pair in zip(names, bounds):
        ok = (isinstance(pair, list) and len(pair) == 2
              and all(isinstance(v, (int, float)) and not isinstance(v, bool) and np.isfinite(v) for v in pair))
        if not ok:
            raise SystemExit(f"bounds file error: bounds for '{nm}' must be a finite [low, high] pair, got {pair!r}")
        if not pair[0] < pair[1]:
            raise SystemExit(f"bounds file error: bounds for '{nm}' need low < high, got {pair!r}")
    initial = spec.get("initial", 4)
    if isinstance(initial, bool) or not isinstance(initial, int) or initial < 1:
        raise SystemExit(f"bounds file error: initial must be an integer of at least 1, got {initial!r}")
    return initial


def ask(state_path, n, bounds_file, seed):
    p = Path(state_path)
    if p.exists():
        st = _load(p)
    else:
        if not bounds_file:
            raise SystemExit("a new state file needs --bounds-file")
        spec = _load(bounds_file)
        initial = _validate_spec(spec)
        st = {"names": spec["names"], "bounds": spec["bounds"], "initial": initial, "proposals": [], "asks": 0}
    names, bounds = st["names"], np.array(st["bounds"], float)
    d = len(names)
    unfinished = [q for q in st["proposals"] if q["status"] in ("awaiting_approval", "approved")]
    if unfinished:
        raise SystemExit(f"{len(unfinished)} proposal(s) are not finished (ids {[q['id'] for q in unfinished]}); tell their results, record them as failed, or "
                         "withdraw them before asking for more")
    rng = np.random.default_rng(seed + st["asks"])
    done = [q for q in st["proposals"] if q["status"] == "measured"]
    if len(done) < st["initial"]:
        # stratified random starting design
        u = (np.argsort(rng.random((n, d)), axis=0) + rng.random((n, d))) / n
        U = u
    else:
        X = np.array([q["unit"] for q in done])
        y = np.array([q["value"] for q in done], float)
        fit = _fit(X, y)
        pool = rng.random((4000, d))
        ei = _expected_improvement(pool, X, y, fit)
        chosen = []
        for _ in range(n):
            j = int(np.argmax(ei))
            chosen.append(pool[j])
            # push-away so a batch is not n copies of one point
            ei = ei * (1 - np.exp(-0.5 * (((pool - pool[j]) / 0.15) ** 2).sum(1)))
        U = np.array(chosen)
    for u in U:
        x = bounds[:, 0] + u * (bounds[:, 1] - bounds[:, 0])
        st["proposals"].append({"id": len(st["proposals"]) + 1, "status": "awaiting_approval",
                                "unit": [float(t) for t in u], "settings": {k: float(v) for k, v in zip(names, x)},
                                "asked_at": time.strftime("%Y-%m-%dT%H:%M:%S")})
    st["asks"] += 1
    _save(p, st)
    print(f"{len(U)} proposal(s) written, status awaiting_approval. NOTHING HAS BEEN RUN.")
    for q in st["proposals"][-len(U):]:
        print(f"  id {q['id']}: {q['settings']}")


def approve(state_path, ids, by):
    if not by.strip():
        raise SystemExit("--by must name the person approving")
    st = _load(state_path)
    for q in st["proposals"]:
        if q["id"] in ids:
            if q["status"] != "awaiting_approval":
                raise SystemExit(f"id {q['id']} is {q['status']}, not awaiting_approval")
            q.update(status="approved", approved_by=by, approved_at=time.strftime("%Y-%m-%dT%H:%M:%S"))
    missing = set(ids) - {q["id"] for q in st["proposals"]}
    if missing:
        raise SystemExit(f"no proposal with id {sorted(missing)}")
    _save(state_path, st)
    print(f"approved {sorted(ids)} by {by}")


def tell(state_path, pid, value):
    st = _load(state_path)
    for q in st["proposals"]:
        if q["id"] == pid:
            if q["status"] != "approved":
                raise SystemExit(f"id {pid} is {q['status']}; a result is accepted only for an approved proposal")
            if not np.isfinite(value):
                raise SystemExit("the value must be a finite number")
            q.update(status="measured", value=float(value), told_at=time.strftime("%Y-%m-%dT%H:%M:%S"))
            _save(state_path, st)
            print(f"recorded {value} for id {pid}")
            return
    raise SystemExit(f"no proposal with id {pid}")


def fail(state_path, pid, reason):
    if not reason.strip():
        raise SystemExit("--reason must say what went wrong")
    st = _load(state_path)
    for q in st["proposals"]:
        if q["id"] == pid:
            if q["status"] != "approved":
                raise SystemExit(f"id {pid} is {q['status']}; only an approved (run) proposal can be recorded as failed")
            q.update(status="failed", reason=reason, failed_at=time.strftime("%Y-%m-%dT%H:%M:%S"))
            _save(state_path, st)
            print(f"recorded id {pid} as failed: {reason}")
            return
    raise SystemExit(f"no proposal with id {pid}")


def withdraw(state_path, ids, reason):
    if not reason.strip():
        raise SystemExit("--reason must say why the proposal is withdrawn")
    st = _load(state_path)
    missing = set(ids) - {q["id"] for q in st["proposals"]}
    if missing:
        raise SystemExit(f"no proposal with id {sorted(missing)}")
    for q in st["proposals"]:
        if q["id"] in ids and q["status"] not in ("awaiting_approval", "approved"):
            raise SystemExit(f"id {q['id']} is {q['status']}; only a proposal that was not run can be withdrawn "
                             "(a run that failed is recorded with fail)")
    for q in st["proposals"]:
        if q["id"] in ids:
            q.update(status="withdrawn", reason=reason, withdrawn_at=time.strftime("%Y-%m-%dT%H:%M:%S"))
    _save(state_path, st)
    print(f"withdrew {sorted(ids)}: {reason}")


def status(state_path):
    st = _load(state_path)
    done = [q for q in st["proposals"] if q["status"] == "measured"]
    for q in st["proposals"]:
        print(q["id"], q["status"], q["settings"], q.get("value", q.get("reason", "")))
    if done:
        b = min(done, key=lambda q: q["value"])
        print("best so far:", b["value"], b["settings"])


def selftest():
    def lab(s):  # stands in for the instrument; smooth with a ripple, minimum near (0.3, 0.7) in unit scale
        x, y = (s["a"] - 10) / 10, (s["b"] - 0) / 5
        return (x - 0.3) ** 2 + (y - 0.7) ** 2 + 0.03 * np.sin(12 * x)

    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "b.json").write_text(json.dumps({"names": ["a", "b"], "bounds": [[10, 20], [0, 5]], "initial": 4}))
        sp = d / "state.json"
        ask(sp, 4, d / "b.json", 0)
        # tell before approve is refused
        try:
            tell(sp, 1, 0.5)
        except SystemExit as e:
            assert "approved" in str(e)
        else:
            raise AssertionError("a result was accepted for an unapproved proposal")
        # a second ask while proposals are unfinished is refused
        try:
            ask(sp, 1, None, 0)
        except SystemExit as e:
            assert "not finished" in str(e)
        else:
            raise AssertionError("asked again with unfinished proposals")
        for rnd in range(9):
            st = _load(sp)
            pending = [q for q in st["proposals"] if q["status"] == "awaiting_approval"]
            approve(sp, [q["id"] for q in pending], "selftest person")
            for q in pending:
                tell(sp, q["id"], lab(q["settings"]))
            if len([q for q in _load(sp)["proposals"] if q["status"] == "measured"]) >= 16:
                break
            ask(sp, 1, None, 0)
        # a failed run and a withdrawn proposal both unblock ask, stay in the file and stay out of the fit
        pend = [q for q in _load(sp)["proposals"] if q["status"] == "awaiting_approval"]
        assert len(pend) == 1, "the loop should leave one open proposal"
        ask_again = pend[0]
        try:
            fail(sp, ask_again["id"], "x")
        except SystemExit as e:
            assert "approved" in str(e)
        else:
            raise AssertionError("an unapproved proposal was recorded as failed")
        approve(sp, [ask_again["id"]], "selftest person")
        fail(sp, ask_again["id"], "sample contaminated")
        ask(sp, 1, None, 0)
        w = _load(sp)["proposals"][-1]
        withdraw(sp, [w["id"]], "step cancelled")
        recs = {q["id"]: q for q in _load(sp)["proposals"]}
        assert recs[ask_again["id"]]["status"] == "failed" and "value" not in recs[ask_again["id"]]
        assert recs[w["id"]]["status"] == "withdrawn"
        ask(sp, 1, None, 0)
        last = _load(sp)["proposals"][-1]
        approve(sp, [last["id"]], "selftest person")
        tell(sp, last["id"], lab(last["settings"]))
        done = [q for q in _load(sp)["proposals"] if q["status"] == "measured"]
        best = min(q["value"] for q in done)
        assert best < 0.02, f"BO did not get close in {len(done)} evaluations: best {best}"
        rng = np.random.default_rng(1)
        rand = [lab({"a": 10 + 10 * u, "b": 5 * v}) for u, v in rng.random((len(done), 2))]
        print(f"best after {len(done)} evaluations: BO {best:.4f}, random search {min(rand):.4f}")
    # a malformed bounds file is refused, and no state file is written
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        good = {"names": ["t", "ph"], "bounds": [[20, 40], [6.5, 8.0]], "initial": 2}
        cases = {
            "rows": dict(good, bounds=[[40, 20]]),
            "inverted": dict(good, bounds=[[40, 20], [6.5, 8.0]]),
            "equal": dict(good, bounds=[[1, 1], [6.5, 8.0]]),
            "nonfinite": dict(good, bounds=[[0, 1e999], [6.5, 8.0]]),
            "shape": dict(good, bounds=[[1, 2, 3], [6.5, 8.0]]),
            "duplicate": dict(good, names=["t", "t"]),
            "initial0": dict(good, initial=0),
            "initialfloat": dict(good, initial=1.5),
        }
        for label, spec in cases.items():
            (d / f"{label}.json").write_text(json.dumps(spec))
            try:
                ask(d / f"s_{label}.json", 1, str(d / f"{label}.json"), 0)
            except SystemExit as e:
                assert "bounds file error" in str(e), (label, str(e))
            else:
                raise AssertionError(f"malformed bounds file accepted: {label}")
            assert not (d / f"s_{label}.json").exists(), f"state written for {label}"
        (d / "good.json").write_text(json.dumps(good))
        ask(d / "s_good.json", 1, str(d / "good.json"), 0)
    print("selftest: 8 checks passed")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("state", nargs="?")
    ap.add_argument("--n", type=int, default=2)
    ap.add_argument("--bounds-file")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--ids", default="")
    ap.add_argument("--by", default="")
    ap.add_argument("--id", type=int)
    ap.add_argument("--value", type=float)
    ap.add_argument("--reason", default="")
    a = ap.parse_args()
    if a.cmd == "selftest":
        selftest()
    elif a.cmd == "ask" and a.state:
        ask(a.state, a.n, a.bounds_file, a.seed)
    elif a.cmd == "approve" and a.state and a.ids:
        approve(a.state, {int(t) for t in a.ids.split(",")}, a.by)
    elif a.cmd == "tell" and a.state and a.id is not None and a.value is not None:
        tell(a.state, a.id, a.value)
    elif a.cmd == "fail" and a.state and a.id is not None:
        fail(a.state, a.id, a.reason)
    elif a.cmd == "withdraw" and a.state and a.ids:
        withdraw(a.state, {int(t) for t in a.ids.split(",")}, a.reason)
    elif a.cmd == "status" and a.state:
        status(a.state)
    else:
        print(__doc__)
        sys.exit(2)
