# Trial registries

Registries hold what was planned and what was reported, which journals often do not. Use them when the question is about trials, when Novelty mode needs to know what is underway, and when a paper's trial may have changed its outcomes. Reach them through BioMCPAgent (ClinicalTrials.gov) or a LiteratureAgent route; other registries are named to the person unless an extension route exists. Check the registry's own guidance for field names and rules: they change.

## ClinicalTrials.gov

Look for these in a record and report them:

- **Status and why stopped.** A trial that ended early carries a reason for stopping in its status module. Read it: a trial stopped for slow recruitment, a business decision, a safety signal or futility means something different each time, and a withdrawn or terminated trial is evidence about the question.
- **Results posted.** A completed trial may have results in the registry that no paper reports. Say whether results are posted and whether a publication is linked.
- **Outcome changes.** Compare the outcomes in the earliest registered version with the current ones, and with the paper's. A primary outcome added, dropped or swapped after the trial began is a reason for caution about the paper. The record's history is where to look.
- **Dates.** Registration date against start date: prospective registration matters when judging outcome reporting.
- **Identifiers.** The NCT number links the registry record, papers and other registries. Gate it with `scripts/id_gate.py` first.

## Search ladder with a stop rule

Registry search is picky about wording. Work down this ladder and stop at the first rung that returns a usable number of records (a handful to a few dozen):

1. The condition and the intervention, as the registry names them.
2. The condition alone, then screen by intervention.
3. The intervention alone, then screen by condition.
4. Synonyms and broader terms for either (drug class, parent condition).
5. A different registry (below).

Stop when a rung returns usable records, or when the rungs run out. If nothing is found, report "no registered trial located within the documented search" with the rungs tried; an empty registry search does not mean no trial exists, because many trials are registered elsewhere or not at all.

## A dead record

If an NCT number returns nothing, an error or a withdrawn notice, report it as unresolved. Do not rebuild the record from memory or from a paper's description of it. A number cited in a paper that does not resolve in the registry is worth stating, not guessing about.

## Other registries

| Registry | Region or scope | Note |
|---|---|---|
| EU Clinical Trials Register and the EU Clinical Trials Information System (CTIS) | European Union | The older register holds earlier trials; newer trials sit in CTIS. Check which one holds the trial you need |
| ISRCTN | International, UK origin | Accepts many study types, including non-drug |
| ANZCTR | Australia and New Zealand | |
| ChiCTR | China | |
| WHO International Clinical Trials Registry Platform (ICTRP) | Aggregates many national registries | Useful as a cross-check; a trial may be in several |

None of these has a route unless an extension lists one. Name the registry and the search terms to the person so they can run it themselves, and record in the log that it was not searched here.

## What not to do

- Do not give clinical, dosing or eligibility advice from a record. Eligibility criteria are for the trial team; a patient-matching question goes to the person's clinician and to the registry's own contact.
- Do not treat a registry record as a result. A registered trial is a plan.
