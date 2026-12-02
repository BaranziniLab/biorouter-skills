# Hand-offs and boundaries

> **What this is.** Where this skill stops and which skill takes over, in both directions.
> **Status:** Current.
> **Audience:** the agent.

| Neighbour | This skill | The neighbour |
|---|---|---|
| `clinical-biostatistics` | Writes the structure of section 9 and states the person's assumptions; sends the brief and takes back the calculation, with its caveats | Owns sample size and power, multiplicity, the statistical analysis plan, estimands and trial reporting items |
| `human-subjects-research-protocols` | Drafts the interventional protocol on the NIH and FDA template | Prepares the IRB submission, consent and assent text with a readability check, the data security plan, IRB replies and the study operations log; never decides exemption or approval |
| `target-trial-emulation` (when installed) | Drafts protocols for interventional trials in which the investigators assign the intervention | Designs the analysis of observational treatment comparisons in existing data |
| `animal-research-protocols` (when installed) | Human interventional trials only | Animal study protocols and the committee's questions |
| `data-management-sharing-plan` (when installed) | States in section 10 what the sponsor decides about data handling and sharing | Writes the NIH data management and sharing plan and picks repositories |
| `phi-deidentification` | Never reads participant-level data | De-identifies tables the study produces |
| `clinical-decision-support-review` | Drafts a study protocol | Reviews governance documents for decision support tools |

## Passing work both ways

Passing work to a neighbour: give a short brief, say what you need back, and say that you will
carry the output into the draft as returned. Passing work back from a neighbour: take what the
neighbour produced, name it, and do not edit its numbers or its conclusions. If the neighbour's
output conflicts with the draft, report the conflict and ask the person.

## Never in this skill

Consent forms, assent text and readability checks, the IRB application and its replies, the data
security plan, recruitment materials for the IRB, adverse event narratives about real people,
and any statistics. Send each to the skill named above.
