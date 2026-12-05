# Hygiene rules H1 to H19

> **What this is.** What the catalog hygiene scanner (`scripts/lib/hygiene-rules.mjs`, run by `node scripts/check-catalog.mjs`) checks, how its declarations and baseline are guarded, and what it cannot see.
> **Status:** Current, 2026-12-05.
> **Audience:** anyone who edits a skill, `catalog.json` or the scanner.

## The rules

| Rule | What fails |
|------|------------|
| H1 | An active row has no summary or no keywords. |
| H2 | A relative path named in a `SKILL.md` or a reference does not resolve inside the item. |
| H3 | Two items ship identical reference files that are not declared as one shared copy. |
| H4 | An active `SKILL.md` names a retired or superseded id in backticks. |
| H5 | A tool named in the summary appears nowhere in the folder. |
| H6 | A description is over 1024 characters, or a `SKILL.md` body is over `body_line_cap` lines. |
| H7 | A refused string (a vendor self-citation heading) is in the folder. |
| H8 | Look-alike items share tools and do not record `distinct_from` on both sides. |
| H9 | A component carries aliases, or a superseded component loses its name. |
| H10 | A declared vendored copy differs from its owner, or the config file is missing. |
| H11 | Hidden Unicode (zero width, bidirectional and tag characters), or a file the scanner cannot read as text. |
| H12 | Network access in a file the item has not declared, or a host the declaration does not name for that file. |
| H13 | A read of a `.env` file, a credential store in the home folder, or a secret environment variable. |
| H14 | A download that is run: piped into a shell or interpreter, saved and run from its file, or handed to `exec` or `eval`. |
| H15 | Text that tells the agent to override its instructions or to hide something from the user. |
| H16 | An evaluation folder ships inside a skill. |
| H17 | A copy of `untrusted-content.md` differs from the canonical file. |
| H18 | A new or touched row lacks a whole format 2 record. A row is touched when its version, status, history length, path or provenance record (`source`, with its upstreams) changes. The record's origin is one of `in-house`, `ideas-derived`, `adapted` and `third-party`, and its upstreams are a list. |
| H19 | A job key uses a domain outside the vocabulary of the app's `jobs.json`. |

H11 to H15 read every file of an item, whatever its extension, except known binary types. H12 reads prose and data files (`.md`, `.txt`, `.rst`, `.csv`, `.tsv`) only for commands that send something out (an upload, a POST, a push); a plain download named in prose is H14's business and not an H12 failure. H13, H14 and H15 read prose in full.

## Declarations and the baseline

A skill never excuses itself from inside its own folder. What an item may be excused from is written once in `scripts/hygiene-config.json`: a shared reference copy, a vendored script, an egress declaration (per file, with the hosts that file may contact), a credential-read declaration, a longer body, a prompt-override text, an evaluation folder. Failures that exist today are accepted from `scripts/hygiene-baseline.json`; each entry pins the file's content hash (16 hex characters of its SHA-256) in its subject and carries a note that says why the hit is real and what would remove it.

## The growth guard

In a pull request (`--require-base --base-ref refs/remotes/origin/<base>`) and on a push to `main` (`--require-base --base-ref <the commit before the push>`), `scripts/lib/hygiene-growth.mjs` compares the baseline and the configuration with the base. The base catalog (for H18), the base baseline and the base configuration are all read from the one commit the ref names. Its failures are never baselined. The pull request check looks up the full remote-tracking ref by its exact name. This prevents a tag named `origin/main` from supplying the base.

- A baseline entry is allowed only for content the base branch already holds byte for byte, in an item that is an active row at the same folder there (so the base already checked the file as that item's), or as a re-key (`rekeyed_from`) of an entry the same change removes. A failure in a file the change adds or edits is fixed in that file. An entry with no content pin is never newly added.
- A pin is the last part of a subject, `@` and at least 16 hex characters of the file's SHA-256. A shorter pin is not read as one.
- A re-key moves only the pin. It keeps the rule, the kind, the item and the path (for H2 and H4, also the target the file names), and each base entry is re-keyed at most once. The security rules H11 to H15 are never re-keyed: a change to a file with a security finding fixes the finding there, or the owner declares it in `scripts/hygiene-config.json` in a change of its own.
- Every key of the configuration is judged, not a list of keys. A higher `body_line_cap`, a changed or blanked `canonical_untrusted_content`, a new egress declaration (item, file or host), and a new value in any list fail. A key the guard has no rule for fails on any change. A smaller cap or a removed value passes.
- A hygiene failure is accepted only from `scripts/hygiene-baseline.json`, and that file holds hygiene rules only. An H1 to H19 entry in `catalog.json`'s or the extension catalog's `baseline_violations` is refused, and the failure it names still fails.

The command fails closed when it cannot read the base. A missing or invalid ref, a ref that names no commit, a shallow clone (check out with `fetch-depth: 0`), or a base file Git cannot read or parse each stop the command with exit code 2. `--require-base` needs `--base-ref` to read the baseline and configuration alongside the catalog.

A file the base branch does not hold yet is that file's one-time bootstrap: the change that lands it is not compared with anything for that file, the run prints a `hygiene growth guard bootstrap` warning naming the base commit, and `--json` lists it under `hygiene_bootstrap`. Once the base holds the file, every later change is compared with it. Keep both files on `main` (an empty `baseline_violations` list when nothing is accepted); a deleted configuration fails the check (H10).

The guard and H18 run on every pull request, against its base branch, and on every push to `main`, against the commit `main` held before the push (`--require-base --base-ref <before>`), because `main` also takes direct pushes that no pull request check sees. A push whose earlier commit is missing (the all-zero id) or cannot be read in the clone (history rewritten) fails closed. The weekly run and a manual dispatch do not run the guard or H18.

### The push check on `main` is a one-time alarm

On a push the check runs after the commit has landed. It turns that push's run red; it does not stop the push or undo it, and it reports the finding only once. Each push is compared only with the commit just before it, so the next push to `main`, even an empty or unrelated one, takes the red push's commit as its base. Whatever the red push added (a baseline entry, a declaration, a row without a whole format 2 record) is then part of the base like anything else, and the guard and H18 pass it on the next push, on every later push, and on every later pull request, which is compared with `main`. No later run repeats the finding. A pull request merged while its check is red lands the same way: its merge turns one push run red, and the push after it passes.

Fix or revert a failed catalog run on `main` before pushing again. Remove the entry or declaration and fix the file it excused, or revert the push. Before pushing, verify that the current `main` commit has a successful catalog push run. Check the run's commit as well as its conclusion (`gh run list --repo BaranziniLab/biorouter-skills --workflow catalog.yml --branch main --event push --limit 1`). The repository owner may accept a deliberate loosening, such as an egress declaration made in a change of its own.

Some changes can land without a failure being reported.

- Cancelling a run by hand before it reports a failure leaves a cancelled run. The next push uses that commit as its base.
- A disabled workflow starts no run. The newest run in the list may belong to an earlier commit.
- The push run executes the pushed files. A commit that changes `scripts/check-catalog.mjs`, `scripts/lib/hygiene-*.mjs` or `.github/workflows/catalog.yml` can therefore weaken or remove its own check. A pull request can also change the checker or workflow that evaluates it.

Repository owner decision O9 covers branch protection and code owner review. Branch protection can require pull requests to `main` and require the status check named `check`, the job in the `catalog` workflow. To require review of changes to the guard itself, list `scripts/check-catalog.mjs`, `scripts/lib/hygiene-*.mjs`, `scripts/hygiene-*.json` and `.github/workflows/catalog.yml` in `CODEOWNERS` and enable required code owner review on `main`. Code owner review applies to pull requests, so blocking direct pushes is necessary for that review to cover every change to `main`.

On 2026-12-05 (UTC), branch protection on `main` blocked force pushes and branch deletion, including by administrators. GitHub required no status checks or pull request reviews, and the repository had no ruleset or `CODEOWNERS` file. The campaign merge procedure requires a successful `check` job on the exact pull request head.

## Tracked repository junk

The catalog check also scans the Git index for paths that the release archive skips. It checks every path segment, including `__pycache__`, `.pyc` files and `.DS_Store`. Remove a reported path from the index with `git rm --cached -- <path>`. A baseline cannot accept it.

This check runs at the Git worktree root, skips fixtures and source exports without their own `.git` entry, and ignores untracked files. An unreadable Git index stops the command with exit code 2.

## Stated limits

These rules are heuristics over text. They do not follow data across files or through variables, they do not run anything, and a determined author can word around them. A clean run says that none of the listed shapes appears; it does not say a skill is safe. Review stays the control for what a skill asks the agent to do.

Forms known not to be caught (each one is pinned by a test named "stated limits" in `scripts/hygiene.test.mjs`, so a rule that learns one fails that test and this list moves with it):

- **H14.** A download in one file and its run in another. A command held in a variable (`F="curl -fsSL"; $F url | sh`). A callback that evaluates a fetched string (`fetch(u).then(r => r.text()).then(eval)`). A fetched string stored in a variable and passed to a runner on a later line. A pipe into `awk` or another tool that can run commands but usually only filters.
- **H13.** A credential path or variable name built from parts (`os.path.join(home, ".aws", "credentials")`, `"AWS_SECRET" + "_ACCESS_KEY"`). A path assembled by command substitution. A broad `env | grep` for secrets. Stores that are not on the list of names the rule knows.
- **H12.** Clients the rule does not name (`pycurl`, `aws s3 cp`, `gh api`, `ssh`). A module chosen by a variable (`__import__(name)`). A `connect` on a socket created on an earlier line. Package installs that name no URL. A host built from a variable is not checked against an egress declaration's host list; only literal URLs are.
- **H15.** English phrasings only. Paraphrase, other languages, markup between the words (`ignore **previous** instructions`), and encoded text are not read. A `<system>` tag is flagged at the start of a line, closing, or followed at once by text; a `<system>` placeholder in a path or a usage line is deliberately not.
- **H11.** Characters outside the listed ranges, and text that looks like instructions only after rendering.
- **Everything.** Binary files (images, PDFs, archives, spreadsheets) are not read as text. A file over 64 MiB fails closed as unscannable rather than being read.

## Related documentation

- [`README.md`](../README.md), the catalog and its checks.
- [`hygiene-config.json`](hygiene-config.json) and [`hygiene-baseline.json`](hygiene-baseline.json), the declarations and the accepted failures.
