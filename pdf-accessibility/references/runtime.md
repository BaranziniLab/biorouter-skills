# The runtime and the limits

> **What this is.** How to set up the one package the scripts need, what each run checks, the limits, and how to remove it.
> **Status:** Current.
> **Audience:** the agent and the person setting the skill up.

The scripts need pypdf 7.2.0 and nothing else. They never use the system Python's packages, and the skill never installs pypdf into the system Python.

## Set it up once, after the person agrees

Pick a task folder the person approves (for example under Biorouter's data folder), then:

```sh
python3 -I -m venv "<folder>/venv"
"<folder>/venv/bin/python" -I -m pip install --isolated --no-input --no-cache-dir \
  --require-hashes --only-binary :all: --no-deps --index-url https://pypi.org/simple \
  -r "$SKILL_DIR/scripts/requirements.lock"
```

`RT_PY` is then `<folder>/venv/bin/python` (`venv\Scripts\python.exe` on Windows). This is the only step that uses the network.

- `--require-hashes` accepts the wheel only if its SHA-256 is the one in [requirements.lock](../scripts/requirements.lock).
- `--only-binary :all:` builds nothing, so no build backend runs.
- `--isolated` ignores the person's pip configuration and `PIP_*` variables.
- pypdf 7.2.0 is the first release after two advisories published on 2026-11-26 that affect earlier ones (resource exhaustion on crafted files). A recheck against pypdf's advisory list belongs in every skill update. The scripts refuse an older pypdf.
- On Python 3.10, pypdf needs `typing_extensions` as well; use Python 3.11 or later instead of adding a package.
- A file encrypted with AES needs a crypto package that this runtime does not install, so such a file is refused with a message. That is the safe outcome here, because encrypted files are refused anyway.

## What every run does first

1. Checks the pypdf version.
2. Refuses a symbolic link, a name with a control character, a file that is not a regular file, a file over the size limit and a file over the page limit.
3. Sets a wall-clock limit (a signal alarm) and, where the system honours it, a memory limit.

## Limits

| Limit | Default | Flag |
|---|---|---|
| File size | 100 MB | `--max-mb` |
| Pages | 300 | `--max-pages` |
| Time | 120 seconds | `--seconds` |
| Strings printed from the PDF | 200 characters each | fixed |
| Figures and flagged items listed | 200 | fixed |
| Structure tree nodes walked | 200,000, depth 60 | fixed |

A file over a limit is refused, never cut. Raise a flag only on the person's word.

## What the scripts write

`audit_pdf.py` writes nothing. `apply_fixes.py` creates the one output file the person named, with exclusive create, and nothing else: no log, no cache, no temporary file. A refused or failed run leaves no output behind, except exit 4, which keeps a file whose other steps were confirmed and says which step failed. The fixes file the agent writes holds alt text and metadata, so it goes in a private folder that is deleted after the run.

## Removing it

Delete the task folder. pypdf has no other trace.

## Related documentation

- [verification.md](verification.md)
