# Reporting the use of AI in a review

> Original wording. Follow the published guidance and cite it: PRISMA-trAIce (Holst and colleagues,
> JMIR AI, 2025), a reporting extension for reviews that used AI, and the RAISE recommendations on
> responsible AI use in evidence synthesis. Read both before you submit. This page gives a
> disclosure record to fill in as you work. It does not list their items, and your journal's rules
> take priority.

Disclosure is part of the method (PRISMA 2020 items 8, 9 and 11 are where it goes; see
`references/prisma-2020-manuscript-map.md`). Write it while you work. Reconstructing it later from
memory fails.

## The record to keep for each use

| Field | Example of what to write |
| --- | --- |
| Stage | Title and abstract screening, extraction, search drafting, risk-of-bias suggestion |
| Tool and model | Provider, model name and exact version string |
| Dates | The dates of use |
| Settings | Temperature, reasoning level, any structured-output or tool setting |
| Prompt and rules | The full prompt and the screening rules, in the supplement, with the protocol version |
| Role | Second reviewer, adjudicator's second opinion, extractor's check, search drafter |
| What a person did | Screened all records; resolved every conflict; checked a random sample of exclusions; checked every extracted value |
| Validation | The pilot (records, person-labelled includes, sensitivity), the seeded sample (size, seed, errors found), agreement statistics with raw counts |
| Data sent | What left the machine: titles and abstracts, full text, no personal data. The privacy tier of the model |
| Failures | Batches rejected and rerun, records the model left undecided, rules repaired and why |
| Limits | What the tool cannot do here, what was not validated |

## Principles

- The AI was a reviewer or an assistant, never an author, and never the sole excluder.
- State what the AI did not do, as well as what it did.
- Report performance on your own validation set, not the vendor's.
- If you did not validate a use, say it was not validated. Do not imply it was.
- Name the model exactly. "An LLM" is not a disclosure.
- Do not use AI for a step the protocol did not allow it for. A change is a deviation and goes in
  the deviation log.

## Boilerplate that is acceptable

"Title and abstract records were screened by one human reviewer and one AI reviewer (model name
and version, date range) working independently. The AI reviewer could mark a record include,
exclude or uncertain with one reason from a fixed list. A human resolved every disagreement and
every uncertain record. A random sample of N AI exclusions (seed S) was checked by a human, and X
were found wrongly excluded. Sensitivity on the pilot of P records was Y. The prompt, rules and
decision files are in the supplement."

Fill every blank from your records. Remove the sentence if it was not true.

## Disclosure in the paper

- Methods: the sentence or paragraph above, at the items named.
- Supplement: prompts, rules, decision files, the pilot table, the sample check.
- Declarations: where journal policy asks for a statement on AI-assisted writing, give one that
  matches the facts. Writing help and review automation are separate disclosures.
