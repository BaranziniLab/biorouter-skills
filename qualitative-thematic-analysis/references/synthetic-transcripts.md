# Synthetic pilot transcripts

> **What this is.** How to make invented interview or encounter transcripts to test a codebook, a coding
> workflow or a de-identification step before real data are touched, and how to keep them from being mistaken for data.
> **Status:** Current.
> **Audience:** The agent and the researcher it works with.

The idea of persona-driven synthetic sessions for pilots comes from the synthetic-session-generator skill in
glebis/claude-skills (MIT, Copyright (c) 2025-2026 Gleb Kalinin). The rules and `scripts/synthetic_pilot.py` here are
written for Biorouter and take no code or text from it. See `PROVENANCE.md`.

## What they are for

- Trying a draft codebook on text with known, planted themes before the real transcripts arrive.
- Rehearsing the coding pass, memo habit and AI-assisted coding log.
- Testing de-identification tooling on text that holds invented identifiers.
- Training coders and writing the procedure up.

## What they are never for

- They are not data. Never analyse them as findings, count them toward a sample, or cite them as evidence of how people
  talk or think. If a pilot of invented text shaped the codebook, the methods say so in one sentence.
- They are not based on a real participant. No real name, story, rare detail or quoted phrase goes in.
- Crisis, self-harm or abuse content is written only when the person states a red-team or safety-testing purpose, and never
  with operational detail.

## Rules for the chat

1. **Generate in a chat with no real transcript in view.** A real transcript in the same chat can leak names, phrases and rare
   details into "fictional" dialogue. Do not accept a real transcript as a style reference. If a style must be learned from
   real material, a person writes an abstract description from de-identified text (see `phi-deidentification`) in a private chat,
   and anything generated there keeps that chat's classification.
2. **The synthetic label never declassifies.** A file marked synthetic is not cleared for a public model, a shared folder or
   publication because of the label.
3. **Invented personas only.** A persona id is a short invented label (`nurse-a`, `caregiver-2`), lowercase letters, digits and
   hyphens, up to 32 characters. Write personas and outputs in the project folder, never in the installed skill folder.
4. **No portraits, images, web pages or outside services.** Text only, produced in the chat.
5. **Write the persona first**: role, setting, how they talk, what they care about, two or three things they will avoid saying
   plainly. Give the interviewer's questions, then the participant's replies, with hesitation, digressions and a few off-topic
   turns, which real transcripts contain.
6. **Plant ground truth**: decide which segments carry which codes, and write them into the spec. The model that writes the
   transcript also writes the key, so recall of a model coder against it is circular. Use it to find mechanical faults and
   vague definitions, not to claim accuracy.
7. **Keep the key out of the coders' shared folder.**

## Making the files

Write a spec in the project folder (not inside the output folder), for example `synthetic-spec.json`:

```json
{"persona_id": "nurse-a", "stage": "interview",
 "turns": [{"speaker": "Interviewer", "text": "Tell me about a usual shift."},
           {"speaker": "P01", "text": "Honestly the paperwork eats the time I would spend with people."}],
 "ground_truth": [{"segment": 2, "code": "workload"}]}
```

Then run, from the project folder:

```text
python3 -I scripts/synthetic_pilot.py scaffold --spec synthetic-spec.json --out-dir synthetic
python3 -I scripts/synthetic_pilot.py check --dir synthetic
```

`scaffold` writes four files into `synthetic/`: the transcript (`SYNTH_<run>_<persona>.md`, with a visible watermark at the top and
bottom and an id `SYN-<run>-<nnn>` on every turn), a session record, a separate key file, and a manifest with a SHA-256 for each.
It stops if the output folder is outside the project, if the spec sits inside the output folder, if a file would be overwritten
(use `--force` only when asked), if the persona id is not a valid label, or if a turn contains an obvious email address, phone
number, nine-digit identifier or record number. That last screen is coarse: it does not find names or places. `--wpm` (60 to 260,
default 140) sets the pace of the invented timestamps. `check` refuses a folder with no manifest, which includes any folder of real
transcripts, and reports changed or missing files and a missing watermark. A passing check means the files are as written; it does
not show that the text is invented. Say so when handing files over.

Keep synthetic files in their own folder, apart from real data, and do not strip the watermark or the ids to make them read
cleaner. There is no clean-body variant.

## Related skills

- `qualitative-thematic-analysis` (this skill) for the coding workflow the pilot rehearses.
- `phi-deidentification` for tables, and the de-identification of real transcripts before any coding.
