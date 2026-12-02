# Sandboxed builds

> **What this is.** Why and how every TeX, latexdiff and Typst run in this skill goes through an OS sandbox.
> **Status:** Current.
> **Audience:** the agent building a paper, and the person who asked.

## Why the flag is not enough

A `.tex` file is a program. With `\write18` it can run commands, with `\openout` it can write files, and
with `\input` or `\openin` it can read any file the build user can read and put it in the PDF. TeX has
switches for each: `-no-shell-escape` for commands, `openout_any=p` and `openin_any=p` for paranoid
file access. They help and they are set here, but on macOS `openin_any=p` did not stop a read of a file
in the home folder (checked on 2026-12-01 on macOS: with `-no-shell-escape`, `openin_any=p` and `shell_escape=f` all set, an
unsandboxed build printed the contents of a private file into the PDF). The boundary that held was the operating system's.

A paper may come from a collaborator, a template site, a preprint server or a student. Treat it as
untrusted input to a program, the same way you treat a downloaded archive.

## What `tex_sandbox.py` does

| Control | macOS | Linux |
|---|---|---|
| Tool | `sandbox-exec` with a generated profile | `bwrap` (bubblewrap) |
| Network | denied | `--unshare-net` |
| Writes | only the build folder, any folder named with `--writable`, and a private scratch folder | the same, as bind mounts; everything else read-only |
| Reads | home folders, `/Volumes` and `/private/etc` denied except the project, build, `--read-dir` and scratch | only system folders, the project and named folders are visible at all |
| Environment | `PATH`, locale and time zone only; `HOME`, `TMPDIR` and TeX's cache folders point at the scratch folder | the same |
| TeX flags | `latexmk -no-shell-escape -interaction=nonstopmode -halt-on-error -file-line-error`, `shell_escape=f` | the same |
| Time | `--timeout` (600 s default), then the build is stopped | the same |

Windows has no sandbox here: the script answers `NOT_RUN`. Build in a Linux container or on a Mac.

If no sandbox exists the script exits 3 and prints `NOT_RUN`. **Do not fall back to a bare `latexmk`.**
Tell the person what is missing (on Linux, `bubblewrap`) and stop.

## What it costs

- **Packages come from the system TeX tree.** The sandbox hides the person's `~/texmf`. A package the
  system tree lacks must be copied into the project folder (class and style files next to `main.tex`), or
  installed system-wide by the person. The sandbox never installs packages.
- **A build that needs the network fails.** `\includegraphics` of a URL, `minted` fetching a lexer, a Typst
  `@preview` package not already local: all fail on purpose.
- **Shell escape is off.** Packages that need it (`minted`, `gnuplottex`, `pythontex`, `svg`) will not build. Use
  `listings`, pre-render the figure to PDF, or ask the person to build that paper on their own machine
  after reading its source.
- **Reads outside the project.** If a paper `\input`s a shared preamble from a sibling folder, pass that
  folder with `--read-dir` after reading what is in it.

## Other tools

`tex_sandbox.py exec --project P --read-dir OLD -- latexdiff ...` runs any other tool under the same
rules. The tool must read only the named folders and write only inside the project or the folders named
with `--writable`. See `revision-diff.md`.

## Checking it yourself

`tests/test_scripts.py` includes a hostile paper (a shell escape, a write outside the build folder, a read of
a file in the home folder) and checks that none of the three succeeds. Run it after changing the script.
`tex_sandbox.py profile --project P` prints the profile or the `bwrap` command without running anything.

## Related documentation

- `build-and-logs.md`
- `build-gate-and-render-check.md`
