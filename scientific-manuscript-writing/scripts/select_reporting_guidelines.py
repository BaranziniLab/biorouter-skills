"""Select reporting guidance and check non-scoring coverage metadata.

This is the one reporting-guideline catalog and selector for the manuscript
skills. scientific-manuscript-writing owns it; manuscript-peer-review and
replication-package-audit call it by its installed path.
"""

from __future__ import annotations

import argparse
import re
from collections import Counter
from typing import Any

import sys
from pathlib import Path

# Run as `python3 -I`, which leaves this folder off sys.path: import the
# bundled helpers from the script's own folder, never the working folder,
# and write no bytecode cache into the installed skill.
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _common import (  # noqa: E402
    InputError,
    Issue,
    emit_report,
    is_nonempty_string,
    issue,
    read_csv,
    read_json,
    require_list,
    require_object,
    run,
)

TOOL = "select_reporting_guidelines"
REGISTRY_PATH = (
    Path(__file__).resolve().parents[1] / "assets" / "reporting_guidelines.json"
)
DISCLAIMER = (
    "Selection and coverage are non-scoring aids. They do not reproduce an official "
    "checklist, appraise study quality, certify compliance, or replace the current "
    "guideline and target-journal instructions."
)


PROFILE_REPORT_KINDS = {"results", "protocol", "abstract", "data_release"}
ITEM_STATUSES = {
    "reported",
    "partly_reported",
    "not_reported",
    "not_applicable",
    "not_assessed",
}
COVERAGE_FIELDS = ["guideline_id", "item_id", "status", "location", "rationale"]
ITEM_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$")


def load_registry() -> dict[str, dict[str, Any]]:
    root = require_object(read_json(REGISTRY_PATH), "registry")
    if root.get("schema_version") != "3.0":
        raise InputError("unsupported reporting-guideline registry version")
    raw_items = require_list(root.get("guidelines"), "guidelines")
    registry: dict[str, dict[str, Any]] = {}
    seen_names: set[str] = set()
    for raw_item in raw_items:
        item = require_object(raw_item, "guideline")
        guideline_id = item.get("id")
        if not is_nonempty_string(guideline_id) or guideline_id != guideline_id.lower():
            raise InputError("registry guideline IDs must be non-empty and lower-case")
        names = [guideline_id] + [
            str(alias).lower() for alias in require_list(item.get("aliases", []), "aliases")
        ]
        if guideline_id in registry or any(name in seen_names for name in names):
            raise InputError("registry guideline IDs and aliases must be unique")
        seen_names.update(names)
        registry[guideline_id] = item
    return registry


def resolve_id(registry: dict[str, dict[str, Any]], value: Any) -> str | None:
    """Return the catalog id for an id or an alias, ignoring case."""
    if not isinstance(value, str):
        return None
    wanted = value.strip().lower()
    for guideline_id, item in registry.items():
        if wanted == guideline_id or wanted in {
            str(alias).lower() for alias in item.get("aliases", [])
        }:
            return guideline_id
    return None


def _condition_matches(item: dict[str, Any], args: argparse.Namespace) -> bool:
    conditions = require_object(item.get("conditions", {}), "conditions")
    for flag in ("ai", "llm", "routinely_collected", "qualitative_component"):
        required = conditions.get(flag)
        if required is True and not getattr(args, flag):
            return False
    return True


def select_guidelines(
    registry: dict[str, dict[str, Any]],
    args: argparse.Namespace,
) -> tuple[list[str], list[str], list[Issue]]:
    primary: list[str] = []
    extensions: list[str] = []
    issues: list[Issue] = []
    for guideline_id, item in registry.items():
        designs = require_list(
            item.get("study_designs"), f"{guideline_id}.study_designs"
        )
        if args.study_design not in designs:
            continue
        if bool(item.get("protocol")) != bool(args.protocol):
            continue
        if not _condition_matches(item, args):
            continue
        if item.get("role") == "primary":
            primary.append(guideline_id)
        elif item.get("role") == "extension":
            extensions.append(guideline_id)

    if not primary:
        issues.append(
            issue("warning", "NO_PRIMARY_LOCAL_MATCH", item_id=args.study_design)
        )
    if args.llm and not args.ai:
        issues.append(issue("error", "LLM_REQUIRES_AI_FLAG", location="arguments"))
    return sorted(primary), sorted(extensions), issues


def check_coverage(
    registry: dict[str, dict[str, Any]],
    coverage_path: str,
) -> tuple[list[Issue], dict[str, Any]]:
    data = require_object(read_json(coverage_path), "coverage")
    if data.get("schema_version") != "1.0":
        raise InputError("unsupported reporting-coverage schema version")
    guideline_id = resolve_id(registry, data.get("guideline_id"))
    if guideline_id is None:
        raise InputError("coverage guideline_id is not in the bundled registry")
    guideline = registry[guideline_id]
    if not guideline.get("coverage_topics"):
        raise InputError(
            "this guideline has no bundled topic list; use the profile command "
            "with an item-level coverage CSV"
        )
    expected = {
        item["id"]: item
        for item in (
            require_object(raw, "coverage_topic")
            for raw in require_list(guideline.get("coverage_topics"), "coverage_topics")
        )
    }

    issues: list[Issue] = []
    observed: dict[str, dict[str, Any]] = {}
    for index, raw_item in enumerate(require_list(data.get("items"), "items")):
        item = require_object(raw_item, f"items[{index}]")
        topic_id = item.get("topic_id")
        if topic_id not in expected:
            issues.append(
                issue("error", "UNKNOWN_COVERAGE_TOPIC", location=f"items[{index}]")
            )
            continue
        if topic_id in observed:
            issues.append(
                issue("error", "DUPLICATE_COVERAGE_TOPIC", item_id=str(topic_id))
            )
            continue
        observed[str(topic_id)] = item
        status = item.get("status")
        if status not in {"addressed", "not_applicable", "missing"}:
            issues.append(
                issue("error", "INVALID_COVERAGE_STATUS", item_id=str(topic_id))
            )
        if status == "addressed":
            locations = item.get("locations")
            if (
                not isinstance(locations, list)
                or not locations
                or not all(is_nonempty_string(value) for value in locations)
            ):
                issues.append(
                    issue(
                        "error",
                        "ADDRESSED_TOPIC_WITHOUT_LOCATION",
                        item_id=str(topic_id),
                    )
                )
        if status == "not_applicable" and not is_nonempty_string(item.get("rationale")):
            issues.append(
                issue(
                    "error", "NOT_APPLICABLE_WITHOUT_RATIONALE", item_id=str(topic_id)
                )
            )
        if status == "missing":
            issues.append(
                issue("error", "COVERAGE_TOPIC_MISSING", item_id=str(topic_id))
            )

    for topic_id in sorted(set(expected) - set(observed)):
        issues.append(issue("error", "COVERAGE_TOPIC_NOT_RECORDED", item_id=topic_id))

    summary = {
        "guideline_id": guideline_id,
        "topics_expected": len(expected),
        "topics_recorded": len(observed),
        "coverage_status": (
            "incomplete"
            if any(item.severity == "error" for item in issues)
            else "all_bundled_topics_addressed"
        ),
        "disclaimer": DISCLAIMER,
    }
    return issues, summary


def load_profile(path: str) -> dict[str, Any]:
    profile = require_object(read_json(path), "profile")
    expected = {
        "schema_version",
        "profile_id",
        "study_types",
        "report_kind",
        "features",
        "domains",
    }
    if set(profile) != expected:
        raise InputError("profile keys must be exactly: " + ", ".join(sorted(expected)))
    if profile["schema_version"] != "2.0":
        raise InputError("unsupported study-profile schema version")
    if profile["report_kind"] not in PROFILE_REPORT_KINDS:
        raise InputError("profile report_kind is not recognized")
    for key in ("study_types", "features", "domains"):
        values = require_list(profile[key], key)
        if not all(is_nonempty_string(value) for value in values):
            raise InputError(f"profile {key} must hold non-empty strings")
    if not profile["study_types"] or not profile["domains"]:
        raise InputError("profile study_types and domains must not be empty")
    if not is_nonempty_string(profile["profile_id"]):
        raise InputError("profile_id must be a non-empty string")
    return profile


def select_for_profile(
    registry: dict[str, dict[str, Any]], profile: dict[str, Any]
) -> list[str]:
    study_types = set(profile["study_types"])
    features = set(profile["features"])
    domains = set(profile["domains"])
    chosen: list[tuple[bool, str]] = []
    for guideline_id, item in registry.items():
        if not study_types.intersection(item.get("study_designs", [])):
            continue
        if profile["report_kind"] not in item.get("report_kinds", []):
            continue
        if not set(item.get("required_features", [])).issubset(features):
            continue
        item_domains = item.get("domains", [])
        if "all" not in item_domains and not domains.intersection(item_domains):
            continue
        chosen.append((item.get("category") != "reporting_guideline", guideline_id))
    return [guideline_id for _, guideline_id in sorted(chosen)]


def check_item_coverage(
    registry: dict[str, dict[str, Any]],
    selected: list[str],
    coverage_path: str,
) -> tuple[list[Issue], list[dict[str, Any]]]:
    fields, rows = read_csv(coverage_path)
    if fields != COVERAGE_FIELDS:
        raise InputError("coverage CSV headers must be: " + ",".join(COVERAGE_FIELDS))
    issues: list[Issue] = []
    by_guideline: dict[str, list[dict[str, str]]] = {}
    seen: set[tuple[str, str]] = set()
    for number, row in enumerate(rows, start=2):
        guideline_id = resolve_id(registry, row["guideline_id"])
        subject = f"row:{number}"
        if guideline_id is None:
            issues.append(issue("error", "UNKNOWN_COVERAGE_GUIDELINE", location=subject))
            continue
        item_id = row["item_id"].strip()
        if not ITEM_ID_RE.fullmatch(item_id):
            issues.append(issue("error", "INVALID_COVERAGE_ITEM_ID", location=subject))
            continue
        if (guideline_id, item_id) in seen:
            issues.append(issue("error", "DUPLICATE_COVERAGE_ITEM", location=subject))
            continue
        seen.add((guideline_id, item_id))
        if row["status"] not in ITEM_STATUSES:
            issues.append(issue("error", "INVALID_COVERAGE_STATUS", location=subject))
            continue
        if row["status"] in {"reported", "partly_reported"} and not row["location"].strip():
            issues.append(issue("error", "COVERAGE_LOCATION_REQUIRED", location=subject))
        if row["status"] == "not_applicable" and not row["rationale"].strip():
            issues.append(issue("error", "NOT_APPLICABLE_RATIONALE_REQUIRED", location=subject))
        if guideline_id not in selected:
            issues.append(issue("warning", "COVERAGE_FOR_UNSELECTED_GUIDELINE", location=subject))
        by_guideline.setdefault(guideline_id, []).append(row)

    coverage: list[dict[str, Any]] = []
    for guideline_id in selected:
        recorded = by_guideline.get(guideline_id, [])
        count = registry[guideline_id].get("main_item_count")
        observed = {row["item_id"].strip() for row in recorded}
        entry: dict[str, Any] = {
            "guideline_id": guideline_id,
            "main_item_count": count,
            "recorded_item_count": len(recorded),
            "status_counts": dict(sorted(Counter(r["status"] for r in recorded).items())),
            "reporting_gap_item_ids": sorted(
                r["item_id"].strip()
                for r in recorded
                if r["status"] in {"partly_reported", "not_reported", "not_assessed"}
            ),
        }
        if count is not None:
            expected = {str(number) for number in range(1, count + 1)}
            entry["unrecorded_main_item_ids"] = sorted(expected - observed, key=int)
            entry["unexpected_item_ids"] = sorted(observed - expected)
            entry["coverage_record_complete"] = observed == expected
        elif recorded:
            issues.append(
                issue("warning", "OFFICIAL_ITEM_SET_MUST_BE_VERIFIED", item_id=guideline_id)
            )
        coverage.append(entry)
    return issues, coverage


def load_reviewed_on() -> str:
    root = require_object(read_json(REGISTRY_PATH), "registry")
    return str(root.get("reviewed_on", root.get("as_of", "")))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Use the bundled offline registry to select candidate reporting guidance "
            "or validate a non-scoring coverage record."
        )
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    select_parser = subparsers.add_parser(
        "select",
        help="select candidate guidelines from study metadata",
    )
    select_parser.add_argument("--study-design", required=True)
    select_parser.add_argument("--protocol", action="store_true")
    select_parser.add_argument("--ai", action="store_true")
    select_parser.add_argument("--llm", action="store_true")
    select_parser.add_argument("--routinely-collected", action="store_true")
    select_parser.add_argument("--qualitative-component", action="store_true")

    profile_parser = subparsers.add_parser(
        "profile",
        help="select guidance from a study-profile JSON and audit item-level coverage",
    )
    profile_parser.add_argument("profile", help="UTF-8 JSON study profile")
    profile_parser.add_argument(
        "--coverage",
        help="optional item-level coverage CSV (guideline_id,item_id,status,location,rationale)",
    )

    check_parser = subparsers.add_parser(
        "check",
        help="validate high-level coverage metadata",
    )
    check_parser.add_argument("coverage", help="UTF-8 JSON coverage record")
    return parser


def cli() -> int:
    args = build_parser().parse_args()
    registry = load_registry()
    if args.command == "select":
        primary, extensions, issues = select_guidelines(registry, args)
        summary = {
            "study_design": args.study_design,
            "primary": primary,
            "extensions": extensions,
            "disclaimer": DISCLAIMER,
        }
    elif args.command == "profile":
        profile = load_profile(args.profile)
        selected = select_for_profile(registry, profile)
        issues = []
        if not selected:
            issues.append(issue("warning", "NO_BUNDLED_GUIDELINE_MATCH", location="profile"))
        summary = {
            "profile_id": profile["profile_id"],
            "selected": [
                {
                    "id": guideline_id,
                    "name": registry[guideline_id]["name"],
                    "version": registry[guideline_id]["version"],
                    "category": registry[guideline_id]["category"],
                    "url": registry[guideline_id]["official_url"],
                }
                for guideline_id in selected
            ],
            "catalog_reviewed_on": load_reviewed_on(),
            "disclaimer": DISCLAIMER,
        }
        if args.coverage:
            more, coverage = check_item_coverage(registry, selected, args.coverage)
            issues.extend(more)
            summary["coverage"] = coverage
    else:
        issues, summary = check_coverage(registry, args.coverage)
    return emit_report(TOOL, issues, summary=summary)


if __name__ == "__main__":
    run(TOOL, cli)
