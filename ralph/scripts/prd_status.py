#!/usr/bin/env python3
"""Report where a Ralph run stands, from prd.json alone.

    python3 prd_status.py [prd.json]

Exit status:
    0   a story is ready; its id is printed (the highest priority story with
        passes false and blocked not true)
    10  every story has passes true: the loop is finished
    11  no story is ready and at least one is blocked: stop and report them
    2   the file is missing, unreadable or not a Ralph prd.json

The script only reads the file. It never edits prd.json, runs a command or
opens the network.
"""
import json
import sys


def load(path):
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except OSError as error:
        raise SystemExit(f"cannot read {path}: {error.strerror}") from None
    except json.JSONDecodeError as error:
        raise SystemExit(f"{path} is not valid JSON: {error}") from None
    stories = data.get("userStories") if isinstance(data, dict) else None
    if not isinstance(stories, list) or not stories:
        raise SystemExit(f"{path} has no userStories list")
    for story in stories:
        if not isinstance(story, dict) or "id" not in story or "passes" not in story:
            raise SystemExit(f"{path}: every story needs an id and a passes field")
        if not isinstance(story["passes"], bool):
            raise SystemExit(f"{path}: {story['id']} has a passes value that is not true or false")
        if not isinstance(story.get("blocked", False), bool):
            raise SystemExit(f"{path}: {story['id']} has a blocked value that is not true or false")
        if not isinstance(story.get("priority", 0), (int, float)) or isinstance(story.get("priority"), bool):
            raise SystemExit(f"{path}: {story['id']} has a priority that is not a number")
    return stories


def decide(stories):
    """Return (code, ready story or None, blocked stories)."""
    blocked = [s for s in stories if not s["passes"] and s.get("blocked", False)]
    ready = [s for s in stories if not s["passes"] and not s.get("blocked", False)]
    if ready:
        return 0, min(ready, key=lambda s: s.get("priority", 0)), blocked
    if blocked:
        return 11, None, blocked
    return 10, None, blocked


def main(argv):
    path = argv[1] if len(argv) > 1 else "prd.json"
    try:
        stories = load(path)
    except SystemExit as error:
        print(error, file=sys.stderr)
        return 2
    code, story, blocked = decide(stories)
    if code == 0:
        print(story["id"])
    elif code == 10:
        print("all stories pass")
    else:
        for item in blocked:
            note = str(item.get("notes", "")).strip() or "no note"
            print(f"blocked: {item['id']}: {note}")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
