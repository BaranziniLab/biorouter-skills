# Labels, boxed warnings, recalls, shortages and approvals

> **What this is.** How to report FDA label text, recalls, shortages and approval records so a reader can tell what was read, from which version and when.
> **Status:** Current.
> **Audience:** an agent using the drug-safety-pharmacovigilance skill.

None of this is advice for a patient. It is a dated record of what a public FDA source said when you read it.

## Labels

- **Identify the label by its set id and version.** A structured product label has a set id that stays the same across versions and an effective date that changes with each. Record both, the product name and the labeler. If the tool does not return them, say the version is unknown.
- **Many labels, one drug.** A drug has a label per labeler and per product, and generics differ from the brand. State which one you read and, if the answer might differ between them, say so instead of picking one.
- **Sections.** Newer labels have a boxed warning, indications and usage, contraindications, warnings and precautions, adverse reactions and drug interactions. Older labels use a plain warnings section. Do not search for one heading only and then conclude a warning is absent. "No boxed warning section was returned" is the claim the evidence supports; "the drug has no boxed warning" needs the full current label from the FDA's label pages.
- **Truncation.** A tool may cut a long section. Say when a section was cut and give the label address it points to.
- **Quote sparingly and exactly.** When label text matters, give the short statement with its section name, set id and date. Do not paraphrase a warning into a softer or stronger one. Do not summarise dosing and do not state a dose for a person; if asked, say that is outside this skill and point to the current label.
- **The label can change.** A label read today may be superseded tomorrow. Give the retrieval date.

## Recalls

- Record the recall number, the product, the reason, the classification (Class I up to Class III), the status (ongoing, completed, terminated), the recalling firm and the dates. The classes are the FDA's: Class I is a reasonable probability of serious health consequences or death, Class II a temporary or medically reversible consequence or a remote chance of a serious one, Class III a use unlikely to cause adverse health consequences. Do not reword the class into a risk statement.
- Say which date is shown (report date, initiation date) and the retrieval date. A recall list is a point in time; a recall can be later reclassified or terminated.
- A product not found in the recall list is "not found in the records retrieved", not "never recalled".

## Shortages

- Record the product, the status (current, resolved, to be discontinued), the dosage forms the record covers and the retrieval date. A shortage entry is a statement by the FDA list at one moment, and availability differs by supplier and place, so it says nothing about what a clinic can obtain.
- Never suggest a substitute for a patient. For research, name the entry and stop.

## Approvals and applications

- An approval record gives the application number (NDA, ANDA or BLA), the sponsor, the products with dosage form and route, and the submission history with dates. Give the application number and the dates, not a paraphrase.
- A designation (orphan, breakthrough, fast track) is not an approval. A tentative approval is not an approval to market. An older application may lack harmonised names, so a name search can miss it; try the application number.

## Devices and others

Device events, 510(k) clearances and approvals follow the same rules: identifiers, dates, retrieval date, and a claim no stronger than "a record exists". A clearance is not a statement of clinical effectiveness.

## Related documentation

- `openfda-access.md`, `faers-caveats-and-design.md`, `untrusted-content.md`
