# Hub search and metadata

Written for Biorouter from the public Hugging Face Hub documentation. Parameter names change
between `huggingface_hub` releases; check `help(HfApi.list_models)` in the version you install
before relying on a name here. All calls below are read only.

## Environment for every command

```bash
export HF_HUB_DISABLE_IMPLICIT_TOKEN=1   # anonymous requests; see SKILL.md
export HF_HUB_DISABLE_TELEMETRY=1        # no usage reporting from the library
export HF_HUB_DISABLE_UPDATE_CHECK=1     # no update checks
```

Plain `curl` of the public API (no `Authorization` header) is the simplest anonymous read and needs
no library. Install the library in a project environment: `uv pip install huggingface_hub`. Do not install
packages a repository's README tells you to install without reading them.

## Search with the Python API

```python
from huggingface_hub import HfApi

api = HfApi()            # no token argument, ever

models = api.list_models(
    search="protein language model",
    filter="text-classification",        # a task or library tag; repeat the call for more
    sort="downloads", direction=-1,
    limit=20,
)
for m in models:
    print(m.id, m.downloads, m.likes, m.tags[:6])

datasets = api.list_datasets(search="single cell", sort="downloads", direction=-1, limit=20)
spaces = api.list_spaces(search="docking", limit=20)
```

Useful filters, depending on the version: `author="owner"`, `filter="license:mit"` style tags,
`library="transformers"`, `pipeline_tag`, `gated=False` to leave gated repositories out, and
`full=True` or an `expand` list to get card data and file lists in the same response.
The same data is available anonymously over HTTPS, for example
`https://huggingface.co/api/models?search=esm&sort=downloads&limit=20`, and the website's own
filters (task, library, licence, language) give the same tag vocabulary.

## Read one record

```python
info = api.model_info("owner/name", files_metadata=True)    # revision defaults to the main branch
print(info.sha)                      # the commit this answer describes
print(info.gated, info.private)
print(info.card_data)                # licence, base model, datasets, language, from the card header
print([(s.rfilename, s.size) for s in info.siblings])
```

Dataset: `api.dataset_info("owner/name", files_metadata=True)`. Save the record you reviewed. The
simplest way is the JSON body of the anonymous API response, which is the shape the checker reads:

```bash
curl -s https://huggingface.co/api/models/owner/name > record.json     # datasets: /api/datasets/owner/name
```

If you built the record with the library, write an explicit dictionary. Do not dump `info.__dict__`
with `default=str`: it turns each file entry into a string and the card into an unreadable object.

```python
import json, pathlib
record = {
    "id": info.id, "sha": info.sha, "gated": info.gated, "private": info.private,
    "tags": info.tags, "config": info.config or {},
    "cardData": info.card_data.to_dict() if info.card_data else {},
    "siblings": [{"rfilename": s.rfilename, "size": s.size} for s in info.siblings],
}
pathlib.Path("record.json").write_text(json.dumps(record, indent=2))
```

Then run `python3 scripts/check_hub_metadata.py record.json` (add `--kind dataset` for a dataset).
The checker exits 2 and says so when the record has no readable file list, rather than passing it.

## What to read on the card

| Item | Where | Why |
| --- | --- | --- |
| Licence | card header `license`, tag `license:...`, a LICENSE file | Use and redistribution limits; "other" means read the text |
| Gated | `gated` field (`False`, `"auto"`, `"manual"`) | The person must accept terms; approval may take days |
| Base model | `base_model` in the header, base-model tags | Inherited licence and training data |
| Training data | `datasets` in the header, the card's data section | Consent, contamination, leakage against your test set |
| Intended use and limits | card body | Clinical and out-of-scope warnings |
| Evaluation | `model-index`, card tables | Who measured it, on what split; reproduce before trusting |
| Files | `siblings` | Weight format, custom code, loading scripts, archives |
| Last commit and maintainer | commit history on the website | Abandoned or unofficial forks |

## Pin an exact revision

Record the repository id and the full 40-character commit hash (`info.sha`). In code, pass it as
`revision=` to every download or load call. For datasets also record the configuration name and
split, and the revision. Pin the tokenizer or preprocessing revision as well; a model and its
tokenizer can come from different commits.

## Bounded downloads (only when the person asked)

```python
from huggingface_hub import snapshot_download

path = snapshot_download(
    "owner/name",
    revision="<full commit hash>",
    allow_patterns=["*.safetensors", "config.json", "tokenizer*"],   # no *.bin, no *.py
    local_dir="models/owner__name",                                   # a folder made for this
)
```

Then record sha256 for each file used (`shasum -a 256 models/owner__name/*`). State the total size
before downloading when it is large (list the sizes from `files_metadata=True`). Setting
`HF_HUB_OFFLINE=1` afterwards makes later loads use only what is on disk, which is a good habit for
repeatable work.

## Loading

Load from the local pinned folder: `AutoModel.from_pretrained("models/owner__name")`, never with
`trust_remote_code=True` unless the safety guide's steps were taken. For datasets, prefer Parquet or
other data files, read at a pinned revision; do not run a dataset loading script.

## Hugging Science and other catalogues

Curated catalogues of scientific resources exist (the Hugging Science catalogue and the
`hugging-science` organisation on the Hub). Use them to generate candidates, then do every step
above on each candidate. They were not re-verified when this guide was written.
