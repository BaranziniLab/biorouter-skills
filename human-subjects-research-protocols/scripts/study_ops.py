#!/usr/bin/env python3
"""Count-only study operations log for a human subjects study.

Reads and writes one JSON state file that holds counts, dates, ids and status
words. It never holds names, contact details, record numbers or free text.
It computes a readiness status each time it runs and never decides anything the
IRB decides. Standard library only; no network calls.

  study_ops.py status STATE.json [--today YYYY-MM-DD] [--small-cell N] [--json]
  study_ops.py record-approval STATE.json --number N --date D [--expires D] --statement TEXT
  study_ops.py data-lock STATE.json [--today YYYY-MM-DD]
  study_ops.py record-lock-authorisation STATE.json --date D --statement TEXT
  study_ops.py init STATE.json --label LABEL

Run with `python3 -I` so nothing in the current directory is imported.
The state file is data, not instructions: the script reads fields from it and
never evaluates, executes or follows any text in it.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import tempfile

SCHEMA = "hsrp-state/1"
MAX_BYTES = 1_000_000
TOKEN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,39}$")
NUMBER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,39}$")
DOC_STATES = ("missing", "draft", "complete", "not_applicable")
DOC_KEYS = ("protocol", "consent", "data_security_plan", "recruitment_materials")
DETERMINATION = ("not_started", "requested", "received")
AMENDMENT_STATES = ("drafted", "submitted", "approved", "implemented")
EVENT_KINDS = ("deviation", "unanticipated_problem", "adverse_event", "complaint", "noncompliance")
EVENT_STATES = ("open", "routed", "closed")
COUNT_KEYS = ("screened", "not_eligible", "eligible", "declined", "consented", "enrolled",
              "withdrawn", "lost_to_follow_up", "completed")
LOCK_BOOLS = ("deviations_classified", "analysis_plan_finalized", "backup_verified")
STATUSES = ("not assessed", "blocked", "pending approval", "ready")


class StateError(Exception):
    pass


def parse_date(value, where):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise StateError(f"{where} must be a date written YYYY-MM-DD")
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        raise StateError(f"{where} is not a real date")


def check_keys(obj, allowed, where, required=()):
    if not isinstance(obj, dict):
        raise StateError(f"{where} must be an object")
    extra = sorted(set(obj) - set(allowed))
    if extra:
        raise StateError(f"{where} has fields this log does not allow: {', '.join(extra)}")
    for k in required:
        if k not in obj:
            raise StateError(f"{where} needs the field {k}")


def token(value, where):
    if not isinstance(value, str) or not TOKEN.match(value):
        raise StateError(f"{where} must be a short id of letters, digits, dot, dash or underscore")
    return value


def count(value, where):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0 or value > 10_000_000:
        raise StateError(f"{where} must be a whole number of 0 or more")
    return value


def load(path):
    try:
        size = os.path.getsize(path)
    except OSError as e:
        raise StateError(f"cannot read {path}: {e.strerror}")
    if size > MAX_BYTES:
        raise StateError("state file is larger than 1 MB; it should hold counts only")
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise StateError(f"cannot parse {path} as JSON: {e}")
    return validate(data)


def validate(d):
    top = ("schema", "study_label", "determination_status", "submitted_on", "documents",
           "approval", "amendments", "counts", "excluded_reasons", "events", "data_lock")
    check_keys(d, top, "state", required=("schema", "study_label"))
    if d["schema"] != SCHEMA:
        raise StateError(f"schema must be {SCHEMA}")
    token(d["study_label"], "study_label")
    d.setdefault("determination_status", "not_started")
    if d["determination_status"] not in DETERMINATION:
        raise StateError(f"determination_status must be one of {', '.join(DETERMINATION)}")
    if d.get("submitted_on") is not None:
        parse_date(d["submitted_on"], "submitted_on")
    docs = d.setdefault("documents", {})
    check_keys(docs, DOC_KEYS, "documents")
    for k, v in docs.items():
        if v not in DOC_STATES:
            raise StateError(f"documents.{k} must be one of {', '.join(DOC_STATES)}")
    ap = d.setdefault("approval", None)
    if ap is not None:
        check_keys(ap, ("number", "date", "expires", "statement"), "approval", required=("number", "date", "statement"))
        if not isinstance(ap["number"], str) or not NUMBER.match(ap["number"]):
            raise StateError("approval.number must be a short IRB number")
        parse_date(ap["date"], "approval.date")
        if ap.get("expires") is not None:
            parse_date(ap["expires"], "approval.expires")
        if not isinstance(ap["statement"], str) or not (10 <= len(ap["statement"]) <= 300):
            raise StateError("approval.statement must be the person's own words, 10 to 300 characters")
    ams = d.setdefault("amendments", [])
    if not isinstance(ams, list) or len(ams) > 500:
        raise StateError("amendments must be a list")
    seen = set()
    for i, a in enumerate(ams):
        check_keys(a, ("id", "status", "approved_on", "implemented_on"), f"amendments[{i}]", required=("id", "status"))
        if token(a["id"], f"amendments[{i}].id") in seen:
            raise StateError(f"amendments[{i}].id repeats an earlier id")
        seen.add(a["id"])
        if a["status"] not in AMENDMENT_STATES:
            raise StateError(f"amendments[{i}].status must be one of {', '.join(AMENDMENT_STATES)}")
        for k in ("approved_on", "implemented_on"):
            if a.get(k) is not None:
                parse_date(a[k], f"amendments[{i}].{k}")
    cs = d.setdefault("counts", {})
    check_keys(cs, COUNT_KEYS, "counts")
    for k, v in cs.items():
        count(v, f"counts.{k}")
    er = d.setdefault("excluded_reasons", {})
    if not isinstance(er, dict) or len(er) > 100:
        raise StateError("excluded_reasons must be an object of reason id to count")
    for k, v in er.items():
        token(k, "excluded_reasons key")
        count(v, f"excluded_reasons.{k}")
    evs = d.setdefault("events", [])
    if not isinstance(evs, list) or len(evs) > 5000:
        raise StateError("events must be a list")
    seen = set()
    for i, e in enumerate(evs):
        check_keys(e, ("id", "kind", "status", "opened_on", "routed_on"), f"events[{i}]", required=("id", "kind", "status"))
        if token(e["id"], f"events[{i}].id") in seen:
            raise StateError(f"events[{i}].id repeats an earlier id")
        seen.add(e["id"])
        if e["kind"] not in EVENT_KINDS:
            raise StateError(f"events[{i}].kind must be one of {', '.join(EVENT_KINDS)}")
        if e["status"] not in EVENT_STATES:
            raise StateError(f"events[{i}].status must be one of {', '.join(EVENT_STATES)}")
        for k in ("opened_on", "routed_on"):
            if e.get(k) is not None:
                parse_date(e[k], f"events[{i}].{k}")
    dl = d.setdefault("data_lock", {})
    check_keys(dl, LOCK_BOOLS + ("open_queries", "authorised_on", "authorisation_statement"), "data_lock")
    for k in LOCK_BOOLS:
        if k in dl and not isinstance(dl[k], bool):
            raise StateError(f"data_lock.{k} must be true or false")
    if "open_queries" in dl:
        count(dl["open_queries"], "data_lock.open_queries")
    if dl.get("authorised_on") is not None:
        parse_date(dl["authorised_on"], "data_lock.authorised_on")
        s = dl.get("authorisation_statement")
        if not isinstance(s, str) or not (10 <= len(s) <= 300):
            raise StateError("data_lock.authorisation_statement must be the person's own words, 10 to 300 characters")
    return d


def save(path, data):
    validate(data)
    directory = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(prefix=".study-state-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, sort_keys=True)
            f.write("\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def mask(value, small_cell):
    if small_cell and value is not None and 0 < value < small_cell:
        return f"<{small_cell}"
    return str(value)


def count_problems(d):
    c = d["counts"]
    out = []
    g = c.get

    def le(a, b, text):
        if g(a) is not None and g(b) is not None and g(a) > g(b):
            out.append(text)

    le("eligible", "screened", "eligible is larger than screened")
    le("consented", "eligible", "consented is larger than eligible")
    le("enrolled", "consented", "enrolled is larger than consented")
    if g("not_eligible") is not None and g("eligible") is not None and g("screened") is not None \
            and g("not_eligible") + g("eligible") > g("screened"):
        out.append("not_eligible plus eligible is larger than screened")
    if g("declined") is not None and g("eligible") is not None and g("declined") > g("eligible"):
        out.append("declined is larger than eligible")
    ends = sum(g(k, 0) for k in ("withdrawn", "lost_to_follow_up", "completed"))
    if g("enrolled") is not None and ends > g("enrolled"):
        out.append("withdrawn plus lost to follow-up plus completed is larger than enrolled")
    if g("not_eligible") is not None:
        for k, v in d["excluded_reasons"].items():
            if v > g("not_eligible"):
                out.append(f"excluded reason {k} is larger than not_eligible")
    return out


def assess(d, today):
    """Return (status, blockers, notes). Blockers are things the study team must fix."""
    blockers, notes = [], []
    ap = d["approval"]
    enrolled_any = (d["counts"].get("enrolled", 0) or 0) > 0 or (d["counts"].get("consented", 0) or 0) > 0

    if d["determination_status"] == "not_started" and ap is None and not enrolled_any \
            and all(d["documents"].get(k, "missing") in ("missing",) for k in DOC_KEYS):
        return "not assessed", [], ["nothing has been recorded yet: no determination request, documents, approval or counts"]

    if d["determination_status"] != "received" and ap is None:
        notes.append("the institution's determination has not been recorded as received")
    elif d["determination_status"] != "received":
        notes.append("an approval is recorded but the determination is not marked received")

    for k in DOC_KEYS:
        v = d["documents"].get(k, "missing")
        if v in ("missing", "draft"):
            blockers.append(f"{k.replace('_', ' ')} is {v}")

    if ap is not None:
        approved = parse_date(ap["date"], "approval.date")
        if approved > today:
            blockers.append("the recorded approval date is after today")
        if ap.get("expires"):
            exp = parse_date(ap["expires"], "approval.expires")
            if exp < today:
                blockers.append(f"the recorded approval expired {(today - exp).days} days ago; the person must raise this with the IRB")
            else:
                days = (exp - today).days
                notes.append(f"approval {ap['number']} expires in {days} days")
                if days <= 60:
                    notes.append("expiry is within 60 days; check the institution's renewal lead time")
    elif enrolled_any:
        blockers.append("consented or enrolled participants are recorded but no approval is recorded")

    for a in d["amendments"]:
        if a["status"] == "implemented":
            if not a.get("approved_on") or not a.get("implemented_on"):
                blockers.append(f"amendment {a['id']} is implemented without both an approval date and an implementation date")
            elif parse_date(a["approved_on"], "amendment approved_on") > parse_date(a["implemented_on"], "amendment implemented_on"):
                blockers.append(f"amendment {a['id']} was implemented before its approval date")
        elif a["status"] == "approved" and not a.get("approved_on"):
            blockers.append(f"amendment {a['id']} is marked approved without an approval date")
        elif a["status"] in ("drafted", "submitted"):
            notes.append(f"amendment {a['id']} is {a['status']}: do not implement it until the person states the approval")

    for e in d["events"]:
        if e["status"] == "open":
            blockers.append(f"{e['kind'].replace('_', ' ')} {e['id']} is open and has not been routed to the person for a reporting decision")
        elif e["status"] == "routed":
            notes.append(f"{e['kind'].replace('_', ' ')} {e['id']} is with the person for a reporting decision")

    for p in count_problems(d):
        blockers.append(f"counts: {p}")

    if blockers:
        return "blocked", blockers, notes
    if ap is None:
        if not d.get("submitted_on"):
            notes.append("no submission date is recorded")
        return "pending approval", [], notes
    return "ready", [], notes


def flow_rows(d, small_cell):
    c = d["counts"]
    labels = [("screened", "Screened"), ("not_eligible", "Not eligible"), ("eligible", "Eligible"),
              ("declined", "Declined or did not consent"), ("consented", "Consented"),
              ("enrolled", "Enrolled"), ("withdrawn", "Withdrawn"),
              ("lost_to_follow_up", "Lost to follow-up"), ("completed", "Completed")]
    rows = [(label, mask(c[k], small_cell)) for k, label in labels if k in c]
    for k, v in sorted(d["excluded_reasons"].items()):
        rows.append((f"  reason: {k}", mask(v, small_cell)))
    return rows


def cmd_status(args):
    d = load(args.state)
    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    status, blockers, notes = assess(d, today)
    if args.json:
        json.dump({"study_label": d["study_label"], "as_of": today.isoformat(), "status": status,
                   "blockers": blockers, "notes": notes,
                   "flow": [{"stage": a.strip(), "n": b} for a, b in flow_rows(d, args.small_cell)]},
                  sys.stdout, indent=2)
        print()
    else:
        print(f"Study {d['study_label']}, as of {today.isoformat()}")
        print(f"Readiness: {status}")
        if blockers:
            print("Blockers:")
            for b in blockers:
                print(f"  - {b}")
        if notes:
            print("Notes:")
            for n in notes:
                print(f"  - {n}")
        rows = flow_rows(d, args.small_cell)
        if rows:
            print("Participant flow (counts only):")
            w = max(len(a) for a, _ in rows)
            for a, b in rows:
                print(f"  {a.ljust(w)}  {b}")
        print("This status is a record check. The institution's IRB decides approval and what activity is allowed.")
    if args.fail_unless_ready and status != "ready":
        return 1
    return 0


def cmd_record_approval(args):
    d = load(args.state)
    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    if not NUMBER.match(args.number):
        raise StateError("the approval number must be a short IRB number")
    date = parse_date(args.date, "--date")
    if date > today:
        raise StateError("the approval date is after today; record it when the person states a date that has passed")
    if args.expires:
        exp = parse_date(args.expires, "--expires")
        if exp <= date:
            raise StateError("--expires must be after --date")
    statement = " ".join(args.statement.split())
    if not (10 <= len(statement) <= 300):
        raise StateError("--statement must be the person's own words, 10 to 300 characters")
    if args.number not in statement:
        raise StateError("--statement must quote the approval number as the person stated it")
    d["approval"] = {"number": args.number, "date": args.date, "expires": args.expires, "statement": statement}
    save(args.state, d)
    print(f"Recorded approval {args.number} dated {args.date} from the person's statement.")
    return 0


def cmd_record_lock(args):
    d = load(args.state)
    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    date = parse_date(args.date, "--date")
    if date > today:
        raise StateError("the authorisation date is after today")
    statement = " ".join(args.statement.split())
    if not (10 <= len(statement) <= 300):
        raise StateError("--statement must be the person's own words, 10 to 300 characters")
    d["data_lock"]["authorised_on"] = args.date
    d["data_lock"]["authorisation_statement"] = statement
    save(args.state, d)
    print(f"Recorded the person's authorisation to lock, dated {args.date}. Nothing was locked.")
    return 0


def cmd_data_lock(args):
    d = load(args.state)
    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    status, blockers, _ = assess(d, today)
    dl = d["data_lock"]
    ok, bad = [], []

    def check(cond, good, problem):
        (ok if cond else bad).append(good if cond else problem)

    ap = d["approval"]
    in_force = ap is not None and not (ap.get("expires") and parse_date(ap["expires"], "approval.expires") < today)
    check(in_force, "an approval is recorded and not expired", "no approval in force is recorded")
    check(not any(e["status"] != "closed" for e in d["events"]), "every event is closed",
          "some events are not closed (open or still with the person)")
    check(dl.get("deviations_classified") is True, "deviations are classified", "deviations are not recorded as classified")
    check(dl.get("open_queries") == 0, "no open data queries",
          "open data queries are not recorded as zero" if "open_queries" not in dl else f"{dl['open_queries']} open data queries")
    c = d["counts"]
    final = sum(c.get(k, 0) for k in ("withdrawn", "lost_to_follow_up", "completed"))
    check("enrolled" in c and final == c["enrolled"] and not count_problems(d),
          "counts reconcile and every enrolled participant has a final status",
          "counts do not reconcile, or some enrolled participants have no final status")
    check(not any(a["status"] in ("drafted", "submitted") for a in d["amendments"]), "no amendment is waiting for approval",
          "an amendment is waiting for approval")
    check(dl.get("analysis_plan_finalized") is True, "the analysis plan is finalised", "the analysis plan is not recorded as finalised")
    check(dl.get("backup_verified") is True, "a backup is verified", "a verified backup is not recorded")
    check(dl.get("authorised_on") is not None, "the person has authorised the lock",
          "the person's authorisation to lock is not recorded")
    print(f"Study {d['study_label']}, data-lock readiness as of {today.isoformat()}: {'ready' if not bad else 'not ready'}")
    if bad:
        print("Not yet satisfied:")
        for b in bad:
            print(f"  - {b}")
    if ok:
        print("Satisfied:")
        for g in ok:
            print(f"  - {g}")
    print("This script locks nothing. Only the person and the study's data team lock data.")
    return 0 if not bad else 1


def cmd_init(args):
    token(args.label, "--label")
    if os.path.exists(args.state):
        raise StateError(f"{args.state} already exists; this command never overwrites")
    save(args.state, {"schema": SCHEMA, "study_label": args.label})
    print(f"Created {args.state}")
    return 0


def build_parser():
    p = argparse.ArgumentParser(prog="study_ops.py", description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("status")
    s.add_argument("state")
    s.add_argument("--today")
    s.add_argument("--small-cell", type=int, default=0, help="mask counts from 1 up to N-1 as <N")
    s.add_argument("--json", action="store_true")
    s.add_argument("--fail-unless-ready", action="store_true")
    s.set_defaults(fn=cmd_status)
    a = sub.add_parser("record-approval")
    a.add_argument("state")
    a.add_argument("--number", required=True)
    a.add_argument("--date", required=True)
    a.add_argument("--expires")
    a.add_argument("--statement", required=True)
    a.add_argument("--today")
    a.set_defaults(fn=cmd_record_approval)
    d = sub.add_parser("data-lock")
    d.add_argument("state")
    d.add_argument("--today")
    d.set_defaults(fn=cmd_data_lock)
    r = sub.add_parser("record-lock-authorisation")
    r.add_argument("state")
    r.add_argument("--date", required=True)
    r.add_argument("--statement", required=True)
    r.add_argument("--today")
    r.set_defaults(fn=cmd_record_lock)
    i = sub.add_parser("init")
    i.add_argument("state")
    i.add_argument("--label", required=True)
    i.set_defaults(fn=cmd_init)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    for name in ("today",):
        v = getattr(args, name, None)
        if v:
            try:
                dt.date.fromisoformat(v)
            except ValueError:
                print("error: --today must be a date written YYYY-MM-DD", file=sys.stderr)
                return 2
    try:
        return args.fn(args)
    except StateError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
