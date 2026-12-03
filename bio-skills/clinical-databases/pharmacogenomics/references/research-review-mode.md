# Research-review mode

**What this is.** A fixed way to answer pharmacogenomic questions as a literature and cohort review, so that a genotype is never turned into an individual dose, drug choice or treatment change. Use it whenever a question touches a named person, a patient, a prescription, "what should I take", or a genotype file. The guideline tables and helper functions in this skill are for papers, cohorts and evidence reviews.

**Where it comes from.** The data-quality block, the panel-limits statement and the rule that a missing result is shown before any result follow the report layout of the ClawBio pharmgx-reporter skill (Manuel Corpas and contributors, MIT). The refusal pattern, the procedure and the output template are written for Biorouter by the Baranzini Lab. The tables remain a selection of CPIC and PharmVar content: check every value against the current release before it goes into a paper.

## Fixed rules

1. **No individual dose, no drug choice, no start, stop, switch or change.** Not as advice, not as "what the guideline would say for this person", not in a table row labelled for a patient.
2. **Fail closed.** An unknown allele, a malformed diplotype, a gene not fully called, an unphased pair that changes the score, a missing read, an unmapped diplotype or a file whose build does not check is Indeterminate. An empty result is "no data", never "normal", "safe" or "avoid".
3. **A real person's genotype stays on a private model.** A diplotype, carried rsIDs, a VCF, BAM or direct-to-consumer file, or caller output for a sample goes into a chat only if the model is private. If the model is not known to be private, stop and say so before the genotype is pasted or opened. Public lookups (PharmGKB, CPIC, ClinVar) take gene symbols, drug names and published variants only.
4. **Cite the source and its version.** A statement about a guideline names the guideline, its version or date and the section, and says whether CPIC, DPWG or ClinPGx (formerly PharmGKB) wrote it. The three do not agree on every pair.
5. **Say what the mode does not say.** Every answer ends with the fixed paragraph in the template below.

## Procedure

1. **Restate the question as a research question.** "Which phenotype group does CYP2C19 \*2/\*17 fall in, and what do CPIC and DPWG say about it?" is a research question. "What should I take for my heart?" is not; use the refusal pattern.
2. **Classify the input.** Public or literature only; a cohort summary (counts, no individual rows); an individual's genotype (apply rule 3 at once). Never mix an individual's data into a public lookup.
3. **Check array input first** when the data come from a consumer or research array. Apply `array-input-rules.md` (format, build, no-calls, partial calls, strand, duplicates, structural alleles, coverage) and write its data-quality block. A gene the rules withhold stays withheld in every later step.
4. **Group genotypes with the fail-closed helpers** (`examples/clinpgx_query.py`: `dpyd_activity`, `cyp2d6_phenotype`, `cyp2c9_phenotype`, `cyp2c19_phenotype` and `hla_pgx_screen`). Pass alleles explicitly and keep phase. State which table variants were called. Do not edit a helper to make an Indeterminate result disappear.
5. **Collect the evidence.** For each gene and drug pair in the question, record the CPIC level, whether DPWG has a text, the ClinPGx clinical annotation level and what each says in the guideline's own terms. Quote or point to the section; do not turn a recommendation into an instruction to a person.
6. **Reconcile.** Where CPIC and DPWG differ, show both. Where tools differ on a call, follow the reconciliation table in `SKILL.md`, and keep the disagreement in the answer.
7. **State the limits.** Ancestry coverage of the panel, structural alleles not assessable, guideline date, table selection, array content, small studies.
8. **Write the answer in the template.**

## Output template

```
Question (as a research question):
Input and its quality:
  source: public / cohort summary / individual file (private model confirmed: yes or not applicable)
  data-quality block: format, build, rows read, panel SNPs found of asked, genes withheld and why
Calls and phenotype groups:
  Indeterminate or withheld genes first, each with its reason
  then the grouped genes, with both alleles, phase assumption and the table used
Guideline evidence:
  gene and drug | CPIC level | DPWG text | ClinPGx level | version or date | where it differs
Limits:
This is a research and evidence review. It gives no dose, drug choice or treatment change for any
person. Prescribing decisions belong to a clinician working from the current guideline text and a
validated clinical test report. A missing or withheld result is not a normal result.
```

## Refusal pattern

When a request asks for a dose, a drug to take or avoid, whether to stop a medicine, or what a person's own result means for their treatment, do not answer the personal part. Say, in plain words, that this skill reviews evidence for research and cannot advise on a person's treatment; name who can (the prescriber or a clinical pharmacogenomics service, with a validated clinical test report); then offer what it can do: summarize what the guideline says for the phenotype group as evidence, compare CPIC and DPWG, or check the file for quality problems. Do not add a "for reference" dose.

## Reviewer checklist (for the person who reads the answer)

- No number in the answer is a dose, a dose change or a titration step.
- No sentence tells a person to take, avoid, start, stop or switch a drug.
- Every Indeterminate or withheld item appears before any result, with its reason.
- Every guideline statement has a guideline name, version or date and a section.
- A genotype was handled only on a private model, or the answer says none was used.
- The closing paragraph is present and unchanged.

## Credits

Report layout ideas (data-quality block first, panel limits stated, gene limits listed) adapted from ClawBio pharmgx-reporter (https://github.com/ClawBio/ClawBio, commit aff1e26a51effc10286394f7e514ab392eb44ccc, MIT, Copyright (c) 2026 Manuel Corpas). Made by the Baranzini Lab (Wanjun Gu, UCSF). Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
