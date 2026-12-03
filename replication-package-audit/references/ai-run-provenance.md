# AI-run provenance record

When a model wrote, ran or interpreted part of an analysis, a reader cannot reproduce the result from the code alone: the model, its instructions and the data it saw are part of the method. This record goes next to the run log and in the package's README or methods supplement. It does not replace the run log.

## Fields

| Field | What to write |
|---|---|
| `model` | the model's published name and the provider, as the interface shows it |
| `model_date` | the date of the session (a model's behaviour changes over time) |
| `role` | what the model did: wrote code, ran code, chose a method, cleaned data, summarised results, drafted text |
| `instructions` | the skill, prompt or agent configuration used, by name and version, or a SHA-256 of the prompt text if it is not published |
| `input_manifest_sha256` | the SHA-256 of the manifest listing every input file with its own hash |
| `external_services` | every service the model or its tools called (a provider, a search, a database), or `none` |
| `data_shared` | what data left the machine and went to a model provider, or `none`; patient-level data stays local, so this must say `none` for it |
| `stochasticity` | an honest statement: for example "a different session may choose a different method; the code, not the model, is the reproducible artefact", plus any temperature or seed the interface let you set |
| `human_review` | who checked the output, and how |

A field with no value is written as `null` with a reason (`"instructions": null, "reason": "interactive session, no saved prompt"`). A placeholder such as `TBD`, `n/a` or an empty string is not an answer, and the audit lists it as missing.

## Checks

- The record exists when any step was model-assisted. If the paper's methods say AI helped and there is no record, that is a disclosure gap.
- `input_manifest_sha256` matches the manifest as it is now.
- The model name and date are specific (not "an LLM").
- Nothing in `data_shared` contradicts the data-use terms. A package whose model saw restricted or patient data on a service the terms do not allow is `Not ready` and goes to the person responsible for the data.
- The statement about stochasticity does not claim determinism the setup cannot give.

A small file is enough:

```json
{
  "model": "<name as shown>", "provider": "<provider>", "model_date": "YYYY-MM-DD",
  "role": ["wrote code", "ran code"],
  "instructions": {"skill": "replication-package-audit", "version": "1.2.0"},
  "input_manifest_sha256": "<64 hex>",
  "external_services": [], "data_shared": "none",
  "stochasticity": "A repeat session may take a different route; the scripts in code/ are the reproducible record.",
  "human_review": "<name, date>"
}
```
