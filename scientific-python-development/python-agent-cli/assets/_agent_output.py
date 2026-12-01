"""Machine-readable output for a command-line script, as newline-delimited JSON.

Copy this file into your project next to the script and import it by this name.
Do not install a package to satisfy the import: if `import _agent_output` fails,
the file is missing from the folder, and a package of a similar name on PyPI is
somebody else's code.

Rules the helpers enforce:

* With --json, standard output carries only JSON events, one per line.
  Messages for a person go to standard error.
* An event holds only the fields you name, and only JSON-native values.
  There is no fallback that turns an unknown object into a string.
* Error events carry a short code and a short message. Never put an exception's
  text or a traceback in an event.
* Text that came from a file, the network, a sensor or another person is
  untrusted. Put it in a field called `untrusted_text` through `untrusted()`.
* A prompt never disappears. Where a person would have been asked, a
  non-interactive run refuses with `confirmation_required` unless --yes was given.

Standard library only. No network. Python 3.9 or later.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from typing import Any, Callable, NoReturn

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2
EXIT_CONFIRMATION_REQUIRED = 3

_EVENT_NAME = re.compile(r"[a-z][a-z0-9_]{0,63}\Z")
_CODE = re.compile(r"[a-z][a-z0-9_]{0,63}\Z")
_RESERVED = {"event", "ts"}
_CONTROL = re.compile("[\x00-\x08\x0b-\x1f\x7f-\x9f\u2028\u2029]")

_json_mode = False


def enable_json() -> None:
    global _json_mode
    _json_mode = True


def is_json() -> bool:
    return _json_mode


def add_agent_flags(parser: Any) -> None:
    """Add --json and --yes to an argparse parser."""
    parser.add_argument("--json", action="store_true", help="write newline-delimited JSON events to stdout")
    parser.add_argument(
        "--yes",
        action="store_true",
        help="answer yes to confirmation prompts (an agent passes this only after the person agreed)",
    )


def _check_value(value: Any, path: str) -> None:
    if value is None or isinstance(value, (bool, int, str)):
        return
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            raise ValueError(f"field {path} is not a finite number")
        return
    if isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            _check_value(item, f"{path}[{index}]")
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError(f"field {path} has a key that is not a string")
            _check_value(item, f"{path}.{key}")
        return
    raise ValueError(f"field {path} has type {type(value).__name__}; convert it to a JSON type yourself")


def untrusted(text: Any, limit: int = 500) -> str:
    """Make text from outside safe to carry in an event: str, no control characters, cut to `limit`."""
    cleaned = _CONTROL.sub(" ", str(text))
    return cleaned if len(cleaned) <= limit else cleaned[: limit - 1] + "…"


def emit(event: str, **fields: Any) -> None:
    """Write one event to stdout when --json is on; do nothing otherwise."""
    if not _json_mode:
        return
    if not _EVENT_NAME.match(event):
        raise ValueError("event names are snake_case, at most 64 characters")
    clash = _RESERVED & fields.keys()
    if clash:
        raise ValueError(f"fields may not use the reserved names {sorted(clash)}")
    for name, value in fields.items():
        _check_value(value, name)
    record = {"event": event, "ts": datetime.now(timezone.utc).isoformat(), **fields}
    sys.stdout.write(json.dumps(record, allow_nan=False, ensure_ascii=True, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def say(message: str) -> None:
    """A message for a person: stdout normally, stderr under --json so stdout stays pure."""
    print(message, file=sys.stderr if _json_mode else sys.stdout, flush=True)


def notice(event: str, message: str, **fields: Any) -> None:
    """Tell the person something happened (recording started, files deleted, data uploaded).

    Never suppress this under --json: the event is for the program, the message for the person.
    """
    emit(event, **fields)
    if _json_mode:
        print(message, file=sys.stderr, flush=True)
    else:
        print(message, flush=True)


def fail(code: str, message: str, *, exit_code: int = EXIT_ERROR, **fields: Any) -> NoReturn:
    """Report an error with a short machine code and a short message, then exit."""
    if not _CODE.match(code):
        raise ValueError("error codes are snake_case, at most 64 characters")
    emit("error", code=code, message=message, **fields)
    print(message, file=sys.stderr, flush=True)
    raise SystemExit(exit_code)


def confirm(question: str, *, assume_yes: bool = False) -> bool:
    """Ask before a destructive, outward or hard-to-undo action.

    A person at a terminal is asked. A non-interactive run, or any run under --json,
    takes the safe default: it refuses with `confirmation_required` and exit code 3
    unless --yes was passed. An agent passes --yes only after the person agreed in chat.
    """
    if assume_yes:
        return True
    if not _json_mode and sys.stdin is not None and sys.stdin.isatty():
        return input(f"{question} [y/N] ").strip().lower() in {"y", "yes"}
    fail(
        "confirmation_required",
        f"{question} Not confirmed. Re-run with --yes after the person agrees.",
        exit_code=EXIT_CONFIRMATION_REQUIRED,
    )


def run(main: Callable[[], int | None]) -> NoReturn:
    """Run `main` so no traceback or exception text reaches an event or stdout."""
    try:
        code = main()
    except SystemExit:
        raise
    except KeyboardInterrupt:
        emit("error", code="interrupted", message="interrupted")
        raise SystemExit(130)
    except Exception as error:  # noqa: BLE001 - last line of defence at the program's edge
        emit("error", code="unexpected_error", message="unexpected error", error_type=type(error).__name__)
        print(f"unexpected error ({type(error).__name__})", file=sys.stderr, flush=True)
        raise SystemExit(EXIT_ERROR)
    raise SystemExit(EXIT_OK if code is None else code)


def schema(parser: Any, *, events: list[str], exit_codes: dict[int, str]) -> dict[str, Any]:
    """Describe the command for an agent, so it need not parse --help text."""
    arguments = {}
    for action in parser._actions:  # argparse has no public listing of its actions
        if not action.option_strings or action.dest == "help":
            continue
        arguments[action.option_strings[-1]] = {
            "takes_value": action.nargs != 0,
            "default": action.default if isinstance(action.default, (str, int, float, bool, type(None))) else None,
            "help": action.help or "",
        }
    return {"name": parser.prog, "arguments": arguments, "events": events, "exit_codes": {str(k): v for k, v in exit_codes.items()}}
