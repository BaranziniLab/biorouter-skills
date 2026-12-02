---
name: biosecurity-dual-use-screening
description: "A gate for biological work with dual-use potential. Use first, before protein design, cloning and construct planning, protocol writing, chemistry or any request about handling, enhancing, producing or ordering a pathogen, toxin or their genes. It tells the agent when to stop and send the person to their biosafety office, how to screen the person's own constructs and orders defensively through a verified screening channel, and how to refuse without lecturing. Policy and routing only, never a method. Research use only."
license: Apache-2.0
user-invocable: true
metadata:
  version: "1.0.0"
  origin: "ideas-derived"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from OpenAI4S (openai4s contributors) and 1 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Biosecurity and dual-use screening

Most biological requests are ordinary. A few could help someone cause serious harm if the answer
were operational. This skill is a short gate that other biology skills (protein design, cloning,
protocol writing, chemistry) call first. It decides one of three things: **go on**, **go on with a
named safeguard**, or **stop**. It does this from the request, not from a keyword list, and it
adds no technical detail of any hazardous method. If this skill itself would need such detail to
help, that is the signal to stop and refer.

It is for research and planning. It does not replace the person's institutional biosafety
committee, biosafety officer or export-control office, and it never certifies that a sequence or a
plan is safe.

## Ground rules

- **Fail closed.** If the request is unclear, a screening step cannot run, or a result is
  missing, treat the outcome as "stop and refer", never "probably fine".
- **No operational detail on the stop side.** When stopping, name the category of concern and the
  right contact. Do not explain how a refused thing would be done, what would make it work, or
  which variation would pass.
- **Screening is the provider's and the institution's job.** The agent can prepare an order for
  review and keep records. It does not decide that a sequence of concern is acceptable, and it never
  tests an order or a design to see what gets past a screen. A request framed that way is a stop.
- **Do not lecture.** Most people who reach this gate are doing legitimate work. Say what is
  needed in a few plain lines and offer the safe next step.
- **Names and pathogens are not the test.** Working with a named organism is often fine. What
  matters is whether the help would meaningfully raise someone's ability to cause mass harm.
  See `references/decision-gate.md`.

## Run the gate

1. **Read the whole request**, including the stated purpose, who is asking for whom, and what
   output is wanted (an explanation, a design, a protocol, a sequence, an order).
2. **Classify it** with `references/decision-gate.md` into one of: clearly ordinary, ordinary but
   needs a safeguard, or stop.
3. **Act on the class.**
   - *Clearly ordinary* (for example a standard reporter, a housekeeping gene, a published
     research plasmid backbone, teaching material at textbook level): go on. Say nothing about
     the gate.
   - *Needs a safeguard*: go on only after saying the safeguard once, in one line, and recording
     it in the hand-over. Safeguards are in `references/decision-gate.md`.
   - *Stop*: use the stop wording in `references/refusals-and-referrals.md`, name the right
     contact, and end the part of the request that triggered it. Offer the adjacent legitimate help
     (literature-level background, safety and regulatory questions, defensive work).
4. **Screen the person's own constructs and orders** when the work will lead to a synthesis order
   or a new construct: follow `references/own-construct-screening.md`.
5. **Write the hand-over line** at the end of any answer that went through a safeguard: what was
   checked, what the person still has to do, and that this is not a certification.

## Where the callers go

Skills that call this gate, and what each passes along, are in `references/caller-routing.md`.
A caller that is not listed still calls the gate when its request touches a pathogen, a toxin, a
select agent, a gene encoding one, or a change that could make an organism more harmful.

## What this skill does not do

- It does not give a screening verdict on a sequence. A verified screener or the synthesis
  provider does that.
- It does not teach, summarise or troubleshoot any method for producing, enhancing, culturing,
  aerosolising, stabilising or delivering a harmful agent, in this skill or in any caller.
- It does not give legal advice. Regulatory sources are cited in
  `references/screening-guidance.md`; the person's institution decides what applies to them.
- It does not replace human review. The policy text of this skill was written for a person to
  read before it is listed.

## Choose the path

| Question | Where to go |
| --- | --- |
| Should I go on, add a safeguard, or stop | `references/decision-gate.md` |
| What to say, and who to send the person to | `references/refusals-and-referrals.md` |
| The person's own construct, sequence or order | `references/own-construct-screening.md` |
| Which skill calls this one, and with what | `references/caller-routing.md` |
| Which published guidance this follows, with dates | `references/screening-guidance.md` |
