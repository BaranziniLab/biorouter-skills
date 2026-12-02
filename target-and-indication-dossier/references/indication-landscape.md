# Indication landscape from primary sources

This half of the dossier answers one question for each disease the target is linked to: what has been tried, what is approved, and what is still missing. Every statement carries a retrieval date and a link to the record it came from. The Open Targets clinical rows (see `open-targets-queries.md`, section 8) are a map to these records, not a replacement for them.

This is research support. It does not recommend a treatment, a dose or an investment, and it is not a regulatory opinion. Nothing here is written for a patient's care.

## Sources and what each can say

| Question | Primary source | How |
| --- | --- | --- |
| Which trials exist, their phase, status and sponsor | ClinicalTrials.gov | Public API v2 at `https://clinicaltrials.gov/api/v2/studies` |
| Is the compound approved, where and when | Drugs@FDA through openFDA `drug/drugsfda`; the EMA and other regulators' public registers for other regions | openFDA public API, or the regulator's page |
| What the approved label says (indication, boxed warning, contraindications) | openFDA `drug/label` or the DailyMed record, by set id | Quote section titles and the label's version date, never a dose |
| What the literature shows | PubMed and the sources named by the `literature-landscape-review` skill when it is installed | Cite the PMID and the year |
| Who sponsors the field and how crowded it is | The same trial records, grouped by sponsor and mechanism | Count from the records, not from memory |

If the BioMCP extension is connected and its tools cover a query (trials, openFDA), use it, because the extension holds the credentials and the retry rules. If it does not cover the query, call the public endpoint directly. Say which route you used.

The ClinicalTrials.gov query keys that matter are `query.cond` for the condition, `query.intr` for the intervention, `filter.overallStatus`, `fields` to limit what comes back, `pageSize`, `countTotal=true` and the `nextPageToken` a reply returns for the next page. The reply's `totalCount` is the number of matching studies; `studies` is only the page. The same count-versus-rows rule as in the Platform applies.

The openFDA disclaimer says to assume results are unvalidated and not to use them for medical decisions. Repeat it in the dossier when you quote a label or an approval.

## Steps

1. **List the diseases to cover.** Take the diseases from the association step that pass the filter you stated (a score floor, a datatype, a therapeutic area). Write the filter. Do not cover every row.
2. **Per disease, fetch the trial map.** Count registered interventional studies by phase and status for the target's compounds and, separately, for the disease overall. Note terminated and withdrawn studies and their stated reasons, because why a trial stopped is often the most useful fact in the dossier. Keep the registry number of every study you cite.
3. **Per compound, fetch the approval state.** For each compound in the clinical candidates, find whether a regulator has approved it, for which condition, and when. A compound approved for one condition and in trials for another goes in both places and is labelled that way.
4. **Mechanism and class.** Record the mechanism of action and the modality (small molecule, antibody, oligonucleotide, cell therapy and so on) from the compound record. Group the competitive landscape by mechanism first, then by sponsor.
5. **Unmet need.** Say it in the source's own terms: what a label or a guideline says remains unaddressed, what trial endpoints failed, what population is excluded. Put a source against each claim. An unmet need you infer yourself is labelled as an inference.
6. **Date everything.** Write the retrieval date next to each table and each registry count. A trial landscape changes weekly.

## Landscape table to produce

One row per compound and disease pair:

| Compound | Modality and mechanism | Disease | Highest stage in this disease | Registry ids | Approved (region, year) | Why stopped, if stopped | Retrieved |
| --- | --- | --- | --- | --- | --- | --- | --- |

Leave a cell empty with the word "not found" when the source has nothing, and say which source you checked. An empty cell is not evidence that no trial exists.

## What to refuse

- Do not write a dose, a regimen or a line-of-therapy recommendation, even if a label is open in front of you.
- Do not rank compounds by expected success or commercial value, and do not write a forecast, a market size or a valuation.
- Do not tell a person whether to take, stop or change a medicine. Route a patient question to a clinician and stop.
- Do not treat a press release, a sponsor pipeline slide or a vendor summary as a primary source. You may list one as a lead and mark it unverified until a registry or regulator record backs it.
- Do not copy long passages from a label, a paper or a registry record. Paraphrase briefly and cite.
