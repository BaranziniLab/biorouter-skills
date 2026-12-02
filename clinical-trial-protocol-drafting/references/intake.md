# Intake and design inputs

> **What this is.** The questions that start a protocol draft, and the six design inputs every
> draft needs.
> **Status:** Current.
> **Audience:** the agent.

Ask only what you need, in short messages, and accept "not known yet". Do not infer an answer the
person can give. Write what they say in `intake.md`, with a line for each unknown.

## The intervention

For a drug or biologic: official or working name, class and mechanism in the person's own words,
formulation and route as stated in their documents, the indication, and what is already known from
earlier studies. For a device: name, what it does and how, intended use, the technology's novel
features, and its current regulatory status as the person states it. For both: the target
population, any special safety concern the person already knows, and the phase they plan.

Ask whether the person has an investigator brochure, device description or earlier protocol, and
whether the chat may read it. If they paste long material, save it as a separate file in the
project folder and refer to it by name. Do not copy it into the state file.

## Clarifying questions

Ask at most five, only when the answer changes the draft and cannot be reasonably inferred. Useful
ones: the setting (hospital, clinic, home), first-in-human or prior human data, the comparator
(placebo, standard of care, active control, none), blinding that is feasible, and the study's
purpose (safety, dose finding, efficacy, confirmation). Do not ask for endpoints or sample sizes
in this step.

## The six design inputs

Each input has a value, a source and a status. The status is one of `stated by the person`,
`found in a document the person gave`, `from a retrieved record (identifier)` or `unknown`.

| Input | What to record |
|---|---|
| Primary endpoint | The measure, when it is measured, how it is summarised |
| Population | Who is in, who is out, the disease stage and prior treatments |
| Comparator | What the control arm receives, or why there is none |
| Expected effect | The assumed difference or rate and where it comes from. Never fill from memory |
| Duration | Screening, treatment and follow-up lengths |
| Regulatory route | The route the person's regulatory lead has chosen or `unknown`; see `regulatory-pathways.md` |

If the person asks for a feasibility judgement or a ranking of endpoints, say that a feasibility
review needs the sponsor's clinical and statistical team, and offer a research-only summary of
how similar trials chose theirs, with the evidence cited. Do not score feasibility yourself.

## Unknown is a valid answer

For every input that stays unknown, create an `open-items.md` row with the input, why it matters
and who can answer it. The draft will carry a `[TBD]` where the input would go.
