#!/usr/bin/env python3
"""Summarise a saved PyPI JSON response for a package-name check.

    python3 -I package_facts.py facts.json [--name requested-name] [--today YYYY-MM-DD]

Save the response first, for example:
    curl -s https://pypi.org/pypi/<name>/json -o facts.json

The script only reads that file. It prints the facts a person needs to decide
whether a package is the one they mean, and lists warnings. It does not decide
for you: a package with no warnings can still be wrong, and one with warnings
can be fine. Exit status is 0 when the file was read, 2 when it was not.
"""
import argparse
import datetime
import json
import re
import sys

YOUNG_DAYS = 90


def normalise(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def parse_time(text):
    try:
        return datetime.datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except (ValueError, AttributeError):
        return None


def facts(data, requested=None, today=None):
    info = data.get("info") if isinstance(data, dict) else None
    if not isinstance(info, dict) or not info.get("name"):
        raise ValueError("this is not a PyPI package response (no info.name)")
    releases = data.get("releases")
    if not isinstance(releases, dict):
        releases = {}
    dates = []
    for files in releases.values():
        for item in files if isinstance(files, list) else []:
            when = parse_time(item.get("upload_time_iso_8601", "")) if isinstance(item, dict) else None
            if when:
                dates.append(when)
    first, last = (min(dates), max(dates)) if dates else (None, None)
    urls = info.get("project_urls") if isinstance(info.get("project_urls"), dict) else {}
    links = dict(urls)
    if info.get("home_page"):
        links.setdefault("Homepage", info["home_page"])
    warnings = []
    if requested and normalise(requested) != normalise(info["name"]):
        warnings.append(f"asked for '{requested}' but the registry answered '{info['name']}'")
    if not links:
        warnings.append("no project links, so there is no repository to compare")
    if not dates:
        warnings.append("no upload dates found")
    elif today and (today - first).days < YOUNG_DAYS:
        warnings.append(f"first release is under {YOUNG_DAYS} days old ({first.isoformat()})")
    if len(releases) <= 1:
        warnings.append("one release or none")
    return {
        "name": info["name"],
        "latest_version": info.get("version"),
        "summary": info.get("summary"),
        "releases": len(releases),
        "first_upload": first.isoformat() if first else None,
        "latest_upload": last.isoformat() if last else None,
        "project_links": links,
        "author": info.get("author") or info.get("maintainer"),
        "warnings": warnings,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Summarise a saved PyPI JSON response.")
    parser.add_argument("file")
    parser.add_argument("--name", help="the name you asked for")
    parser.add_argument("--today", help="a date, YYYY-MM-DD (default: today)")
    args = parser.parse_args(argv)
    try:
        today = datetime.date.fromisoformat(args.today) if args.today else datetime.date.today()
        with open(args.file, encoding="utf-8") as handle:
            data = json.load(handle)
        report = facts(data, args.name, today)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
