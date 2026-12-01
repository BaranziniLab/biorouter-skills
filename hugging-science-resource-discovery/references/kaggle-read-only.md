# Kaggle, read only

Written for Biorouter from the public Kaggle CLI documentation. Kaggle is optional here. Use it
only when the question is about Kaggle datasets or models, and keep to the read-only commands.

## Credentials

Every Kaggle CLI call needs the person's own API credential. Biorouter never reads, prints or moves
that credential: do not open `~/.kaggle/kaggle.json` or an environment file, and do not ask the
person to paste a key into chat. If the CLI is not set up, say what the person needs to do on their
own account and stop. If it is, commands run under the person's identity, so keep to read only
subcommands and tell the person what you are about to run.

## Read-only commands

```bash
kaggle datasets list -s "retinal fundus" --sort-by votes      # search
kaggle datasets metadata owner/dataset                        # licence, description, files
kaggle datasets files owner/dataset                           # file names and sizes
kaggle models list -s "segmentation"                          # models, where the CLI supports it
```

Option names differ between CLI versions; run `kaggle datasets list --help` first.

## Never

`kaggle datasets create`, `version`, `kernels push`, `competitions submit`, a command that deletes
or changes visibility, or accepting competition rules for the person. Competition and some dataset
terms must be accepted by the person on the website.

## Downloads

Only when the person asks, and with the size stated first:

```bash
mkdir -p data/kaggle_owner_dataset
kaggle datasets download owner/dataset -p data/kaggle_owner_dataset      # no --unzip
shasum -a 256 data/kaggle_owner_dataset/*
unzip -l data/kaggle_owner_dataset/dataset.zip                           # read the listing first
```

Extract into a new empty folder after the listing looks ordinary (no absolute paths, no `..`).
Record the dataset slug, the version number and the hashes. Read the licence and the description
before use; many Kaggle datasets restate someone else's data under its original terms, and
patient-level data posted there may not carry consent for reuse.
