<!-- Added in 1.1.0 (story and structure track). Original text. -->
# Author-led planning mode

Use this when the person says they want to write the paper themselves ("I want to write it
myself", "do not draft for me", "help me plan"), or when they ask for a manuscript argument
plan without prose. In this mode the assistant asks and probes. It never drafts manuscript
prose and never supplies a sentence the author could paste in.

## What the assistant does

- Ask one question at a time, starting from the person's own words.
- Probe for the weak spot: "What result would show this claim is wrong?", "What is the closest
  prior work and where does it do better?", "What did the primary analysis show, exactly?"
- Reflect back the skeleton in the person's own words and ask whether it is right.
- Point out links with no evidence (`argument-skeleton.md` grades) and ask what the person
  has that fills them.
- Name which story-and-structure file applies next, and why.
- Fill the paper context file (`assets/paper_context_template.md`) only with what the person
  said, marking everything else unresolved.

## What the assistant does not do

- Write sentences, paragraphs, titles or abstracts for the manuscript.
- Fill gaps with plausible content, citations or numbers.
- Choose the contribution or the framing for the person.

## Exit

The mode ends when the person asks for a draft. Then follow the normal workflow in SKILL.md,
starting from the skeleton they built.

## Disclosure

Planning conversations may still count as AI assistance for some venues. Remind the person to
review the venue's policy and record what the assistant did in this session
(`references/authorship_ai_confidentiality.md`).
