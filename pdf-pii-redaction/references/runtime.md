# The runtime, the pins and the sandbox

The redaction runs only in a runtime that Biorouter owns, made once with the person's agreement. The script refuses any other Python, any other pypdfium2, any other Tesseract program and any other OCR model, and never falls back to a program found on `PATH`.

## Where it lives

`<Biorouter data folder>/skill-runtimes/pdf-pii-redaction/`, where the data folder is `<BIOROUTER_PATH_ROOT>/data` when that variable is set, `%APPDATA%\UCSF\biorouter\data` on Windows, and `$XDG_DATA_HOME/biorouter` (by default `~/.local/share/biorouter`) elsewhere.

| Path | What it holds |
|---|---|
| `venv/` | The Python environment, with pypdfium2 only |
| `tessdata/eng.traineddata` | The pinned English OCR model |
| `runtime.json` | The Tesseract program the person approved (resolved path, SHA-256, version), the model's SHA-256 and the SHA-256 of `requirements.lock` (mode 600) |
| `runs/<time>-<random>/` | One private folder per run (mode 700): `manifest.json`, `withheld/`, `review/` |

## What is installed, and how

- **pypdfium2 5.12.1** (Apache-2.0 or BSD-3-Clause; it ships the PDFium library) from [requirements.lock](../scripts/requirements.lock), which lists the SHA-256 of every published wheel. `setup_runtime.py install --yes` runs `python -I -m venv`, then `pip install --isolated --no-input --no-cache-dir --require-hashes --only-binary :all: --no-deps --index-url https://pypi.org/simple -r requirements.lock`. `--isolated` ignores the person's pip configuration and `PIP_*` variables; `--only-binary :all:` means nothing is built and no build backend runs. Nothing else is installed into the environment.
- **Tesseract** is the person's own install. Nothing here runs a package manager or `sudo`. On macOS the person runs `HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_NO_ANALYTICS=1 brew install tesseract`; on Debian or Ubuntu `sudo apt-get install tesseract-ocr tesseract-ocr-eng`. `setup_runtime.py` looks for the program only at fixed places (`/opt/homebrew/bin`, `/usr/local/bin`, `/usr/bin` and the Windows installer's folder), or at the absolute path the person gives with `--tesseract`.
- **The English model** is `eng.traineddata` of tesseract-ocr/tessdata_fast at tag 4.1.0 (commit 65727574dfcd264acbb0c3e07860e4e9e9b22185, Apache-2.0), 4,113,088 bytes, SHA-256 `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2`. Homebrew's Tesseract 5.5.4 ships this exact file. If the system's copy differs, the person downloads it from `https://github.com/tesseract-ocr/tessdata_fast/raw/4.1.0/eng.traineddata` into `tessdata/`. `pin-tesseract --yes` copies a matching file into the runtime and refuses any other.

## What each run checks first

1. The Python running the script is the runtime's own (`sys.prefix` is `venv/`), and the environment does not see the system's site-packages.
2. pypdfium2 is the version `requirements.lock` pins, loaded from inside the runtime, and every file its install record (`RECORD`) lists still has its recorded SHA-256.
3. The Tesseract program still has the SHA-256 the person approved, the model still has the pinned SHA-256, and `requirements.lock` has not changed since the install.

A failed check is exit 3 and a stop. It is never fixed by editing a pin or a record: the person sets the runtime up again.

## The sandbox

`plan` and `run` read untrusted PDFs, so they run inside an operating-system sandbox with networking denied. The script starts itself again under `/usr/bin/sandbox-exec` with the profile `(version 1)(allow default)(deny network*)` on macOS, or under `unshare --net --map-root-user` (else bubblewrap with `--unshare-net`) on Linux, with a reduced environment (the search path, the home folder, the locale and the Biorouter and temporary folder variables only). Inside, before reading anything, it opens a UDP socket to a documentation address (192.0.2.1, which sends no packet) and refuses to go on if the kernel allows it. Tesseract runs as a child of that process, inside the same sandbox. Before anything else, the script also replaces Python's socket entry points with a function that refuses; that is a guard against accidents, not the sandbox.

Where no sandbox exists (Windows, or a Linux without user namespaces), the script refuses. The person may allow a run without one with `--allow-no-os-sandbox`; the run's records then say `none`. Pass it only on the person's word in the chat.

## Limits

| Limit | Default | Allowed |
|---|---|---|
| File size (`--max-file-mb`) | 100 MB | 1 to 500 |
| Pages per file (`--max-pages`) | 300 | 1 to 2,000 |
| Pages per run (`--max-total-pages`) | 2,000 | 1 to 20,000 |
| Resolution (`--dpi`) | 300 | 150 to 400 |
| Pixels per rendered page | 80 million | fixed |
| OCR time per page | 180 seconds | fixed |

A file over a limit is refused, never cut. A page takes about 3 to 4 seconds at 300 dpi on an Apple silicon laptop, both OCR passes included (once to find, once to check), measured on invented pages.

## Files the run writes

- The output folder (mode 700): one PDF per written file, mode 600, named `redacted-0001.pdf` and so on, or after its source with `--keep-names` (in subfolders of mode 700 when the sources were in subfolders). It holds nothing else: no manifest, no evidence, no review copy. A file that is refused, withheld or fails leaves nothing there, not even a folder named after its source. With `--keep-names`, two sources that would get the same output name (one file name in two folders, names that differ only in letter case, or a file named like a folder of other outputs) stop the run before anything is written, and the refusal names their positions only.
- The run folder (mode 700, outside the output and input folders): `manifest.json` (mode 600) maps each position to its source file and records the settings, the runtime pins and each file's counts; it holds no input hash, no attachment name and no found value. `withheld/` holds files the leak check stopped, and `review/` the outlined copies made with `--review-copy`; both hold original content and are for the person alone. Each file's record names its withheld file and review copy; a file that fails with an error leaves neither.
- Nothing else: no temporary image files (pages reach Tesseract on its standard input), no cache, no log.

## Removing it

Delete the folder `<Biorouter data folder>/skill-runtimes/pdf-pii-redaction/`. That removes the environment, the model copy, the pins and every run folder with its manifests, withheld files and review copies. Tesseract stays installed; the person removes it with the package manager they used.

## Related documentation

- [coverage.md](coverage.md)
- [verification.md](verification.md)
