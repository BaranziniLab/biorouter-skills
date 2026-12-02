#!/usr/bin/env python3
"""Check named OMERO_* variables locally, without contacting an OMERO server.

Adapted for Biorouter from skills/omero-integration (scripts/validate_config.py
and scripts/omero_common.py) in K-Dense-AI/scientific-agent-skills, commit
c21d13b3cc2894680229ba9959a53281acb9200e, MIT, Copyright (c) 2025 K-Dense Inc.
Changes: the two files are merged into one standard-library script; only the
configuration check is kept; the output wording is rewritten. See
LICENSE-UPSTREAM.

It reads only the variables named below, never a .env file, and never prints a
credential value. DNS is resolved only with --resolve-host.
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import sys
from collections.abc import Mapping

NAMED = ("OMERO_HOST", "OMERO_PORT", "OMERO_USER", "OMERO_PASSWORD", "OMERO_SESSION_KEY", "OMERO_SECURE")
TRUE = {"1", "true", "yes", "on"}
FALSE = {"0", "false", "no", "off"}


class ConfigError(ValueError):
    pass


def parse_bool(value: str, variable: str) -> bool:
    v = value.strip().lower()
    if v in TRUE:
        return True
    if v in FALSE:
        return False
    raise ConfigError(f"{variable} must be one of: {', '.join(sorted(TRUE | FALSE))}")


def validate_host(value: str) -> str:
    host = value.strip()
    if not host:
        raise ConfigError("OMERO_HOST is required")
    if "\x00" in host or any(c.isspace() for c in host):
        raise ConfigError("OMERO_HOST must not contain whitespace or NUL")
    if "://" in host:
        raise ConfigError("OMERO_HOST must be a hostname, not a URL")
    if "/" in host or "\\" in host:
        raise ConfigError("OMERO_HOST must not contain a path")
    if host.startswith("-"):
        raise ConfigError("OMERO_HOST must not begin with '-'")
    if len(host) > 255:
        raise ConfigError("OMERO_HOST is too long")
    return host


def parse_port(value: str | None) -> int:
    raw = "4064" if value is None or not value.strip() else value.strip()
    try:
        port = int(raw, 10)
    except ValueError as exc:
        raise ConfigError("OMERO_PORT must be an integer") from exc
    if not 1 <= port <= 65535:
        raise ConfigError("OMERO_PORT must be between 1 and 65535")
    return port


def summarize(environ: Mapping[str, str], require_auth: bool) -> dict:
    host = validate_host(environ.get("OMERO_HOST") or "")
    port = parse_port(environ.get("OMERO_PORT"))
    secure_raw = environ.get("OMERO_SECURE")
    secure = True if secure_raw is None else parse_bool(secure_raw, "OMERO_SECURE")
    user = (environ.get("OMERO_USER") or "").strip() or None
    password = environ.get("OMERO_PASSWORD") or None
    session = (environ.get("OMERO_SESSION_KEY") or "").strip() or None
    if session:
        mode = "session_key"  # a session key is the sole credential; stale passwords are ignored
    elif bool(user) != bool(password):
        raise ConfigError("OMERO_USER and OMERO_PASSWORD must be set together, or use OMERO_SESSION_KEY")
    elif user and password:
        mode = "username_password"
    else:
        mode = "missing"
    if require_auth and mode == "missing":
        raise ConfigError("authentication requires OMERO_SESSION_KEY or both OMERO_USER and OMERO_PASSWORD")
    warnings = []
    if not secure:
        warnings.append("OMERO_SECURE is false: post-login traffic may be unencrypted")
    if mode == "missing":
        warnings.append("no complete credential is configured")
    return {
        "status": "valid",
        "server_contacted": False,
        "endpoint": {"host": host, "port": port, "secure_transport": secure},
        "authentication_mode": mode,
        "named_variables_present": {name: bool(environ.get(name)) for name in NAMED},
        "credential_values_included": False,
        "warnings": warnings,
    }


def resolve(host: str, port: int, limit: int = 10) -> list[str]:
    seen: list[str] = []
    for result in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM):
        addr = result[4][0]
        if addr not in seen:
            seen.append(addr)
        if len(seen) >= limit:
            break
    return seen


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--require-auth", action="store_true", help="require a session key or a user and password")
    ap.add_argument("--resolve-host", action="store_true", help="also resolve OMERO_HOST through DNS (no OMERO connection)")
    ap.add_argument("--json", action="store_true", help="print JSON")
    args = ap.parse_args(argv)
    try:
        payload = summarize(os.environ, args.require_auth)
        payload["dns_resolution_performed"] = args.resolve_host
        if args.resolve_host:
            payload["resolved_addresses"] = resolve(payload["endpoint"]["host"], payload["endpoint"]["port"])
    except (ConfigError, OSError) as error:
        # Never echo the error text of an OS call: it can carry the host name or a value.
        msg = str(error) if isinstance(error, ConfigError) else f"{type(error).__name__}: operation failed"
        print(json.dumps({"status": "invalid", "server_contacted": False, "error": msg}) if args.json else msg, file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        ep = payload["endpoint"]
        print("OMERO configuration is valid.")
        print(f"Endpoint: {ep['host']}:{ep['port']}  secure transport requested: {ep['secure_transport']}")
        print(f"Authentication mode: {payload['authentication_mode']}  (credential values are never shown)")
        for w in payload["warnings"]:
            print(f"Warning: {w}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
