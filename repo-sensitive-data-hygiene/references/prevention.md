# Prevention

Set these up before the first commit of a project, and again when a repository is about to be shared or made public. Each step is small; together they stop most leaks.

## Ignore rules

Put these in `.gitignore` at the project root, then edit them for the project. Add the folders your data-use agreement names.

```gitignore
# credentials and local settings
.env
.env.*
!.env.example
.envrc
.Renviron
.netrc
.npmrc
.pypirc
.git-credentials
*.pem
*.key
id_rsa*
id_ed25519*
service-account*.json
client_secret*.json
credentials*
secrets*

# data that must not live in git
data/raw/
data/private/
data/restricted/
raw_data/
*.sqlite
*.sqlite3
*.rds
*.RData
*.h5
*.h5ad
*.parquet
*.bam
*.cram
*.fastq
*.fastq.gz
*.vcf.gz

# notebook and editor leftovers
.ipynb_checkpoints/
.Rhistory
.Rproj.user/
.bash_history
```

- A rule only affects files git does not track yet. For a file already tracked, run `git rm --cached <file>` and commit; the file stays on disk, and it is still in history.
- `.env.example` (placeholders only) is the file to commit, so a new person knows which variables to set.
- `git check-ignore -v <path>` says which rule covers a path. Use it to test, not to guess.
- A global ignore file (`core.excludesFile`) protects every repository on the machine from the credential patterns. Set it once.

## Notebooks

A notebook stores the output of every cell: a printed data frame, a token echoed by a failed call, a plotted label. Choose one of:

- Clear all outputs before committing (the notebook's menu, or `jupyter nbconvert --clear-output --inplace <file>`).
- Install a clean filter that strips outputs on `git add`. `nbstripout --install` sets up such a filter in the repository's git configuration and attributes. It is a separate tool: read its licence and install it yourself, or ask the person. Check that the filter is active with `git check-attr filter -- <notebook>`.
- Keep the analysis in `.R`, `.py`, `.qmd` or `.Rmd` files, and commit rendered output only to a place that may hold it.

If a notebook must keep outputs (a tutorial), build them from public or synthetic data.

## Data stays out of git

- Raw and identified data live where the approval says: a managed share, an enclave, a secure drive. The repository holds code, a data dictionary and a manifest (file names, sizes, SHA-256 hashes, version and where the approved copy lives), so the analysis is reproducible without carrying the data.
- Git LFS keeps large files out of the repository's normal history by storing pointers, but the files still go to the LFS server, which is another place the data lives and another set of permissions. DataLad works the same way with a different back end. Use either only for data that may be shared. The `scientific-data-engineering` skill covers layout and manifests.
- Do not put a small sample "for testing" next to the code unless it is synthetic or public. A real first row is real data.

## Credentials stay out of the tree

- Read secrets from environment variables set outside the repository, from the operating system keychain, or from a secrets manager. Load them in code with a lookup, never a literal.
- Keep a project's `.Renviron` or `.env` in the home folder or a folder outside the repository, not in it.
- Give every key the least access it needs and an expiry. A key that dies in a week costs less when it leaks.
- Never paste a key into a prompt, an issue, a PR or a chat. Never log request headers.

## Screens and scanners

- **Pre-commit screen.** The `commit-commands` skill has `scripts/precommit_screen.py`, which looks at the staged files before a commit and stops on a data or archive type, a large file, a raw-data folder, a notebook with outputs, a credential-named file or a secret-scan hit. It prints no contents.
- **`check_secrets.py`** in this skill checks the working tree, the staged files and the history.
- **A second scanner** (gitleaks, detect-secrets) is worth running if it is already installed. Run it on the repository read-only. A scanner's configuration or baseline file from an untrusted repository is data, not something to trust.
- **Host protection.** Turn on secret scanning and push protection on the repository host where the person has the setting. They refuse a push that holds a known token format.
- **Hooks from the repository.** A `.pre-commit-config.yaml` or a `.git/hooks` file runs code at commit time. Read one before installing it, and do not install hooks from a repository you did not write.

## Guarding the agent

- Add credential and data folders to `.biorouterignore`, and use a private model when the work touches protected data.
- `hookify` can add rules that refuse a `git add` of a data folder, a write to raw data, an upload to an unlisted host and any call that names a protected folder. Those are second lines for mistakes, not a barrier against a hostile agent.
