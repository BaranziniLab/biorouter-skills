# Defacing, identifiers and consent

> Rewritten in Biorouter's words from the K-Dense `bids` skill (Yaroslav Halchenko, CC BY 4.0, https://creativecommons.org/licenses/by/4.0/); see `LICENSE-UPSTREAM` and `PROVENANCE.md` for the statement of changes. This page is guidance for preparing a research dataset, not legal advice. Decisions about what may be shared belong to the study's consent terms, data-use agreements, ethics board and the institution's privacy office.

BIDS validity says nothing about privacy. A dataset that passes the validator can still carry a participant's face, name, birth date or scanner serial number.

## Where identifiers hide

| Place | What can be there | What to do |
|---|---|---|
| Anatomical images (T1w, T2w, FLAIR, some angiography) | the face, reconstructable from the surface of the head | deface before sharing; check the result by looking at it |
| NIfTI headers | free-text description fields and extensions | inspect with a header reader; clear text that is not needed |
| JSON sidecars | protocol names, device serial numbers, station names, institution names, acquisition times; with some converter settings, patient fields | open a sample of each datatype's sidecars; delete or generalise fields you do not need; confirm what your converter writes by default |
| `scans.tsv`, `sessions.tsv` | acquisition dates and times | shift all dates by a per-participant offset, or replace them; keep within-participant intervals if the analysis needs them |
| `participants.tsv` and `participants.json` | exact ages, birth dates, free-text notes, rare diagnoses | give age in years; group ages at the top end (for example 90 and above) as your privacy rules require; remove free text; beware small cells |
| File and folder names | subject names or hospital numbers used as labels | use new random participant labels and keep the key outside the dataset |
| `sourcedata/` and `code/` | original DICOM with identifiers, scripts with paths and usernames | never publish `sourcedata/`; review `code/` |
| Event files and stimulus files | participant speech, photos, identifiable stimuli | review against consent; strip or replace |
| Electrophysiology recordings | recording dates and times in file headers (EDF, FIF, and others), participant names in header fields | check the header of the format you deposit |

## Defacing

Common tools remove or distort the face region of an anatomical image: pydeface, mri_deface and the AFNI refacer, among others. They differ in method, speed and effect. Rules:

- Deface the raw anatomical images that will be shared, not just a copy used for a figure. Keep the original in controlled storage only if the consent and agreement allow it.
- Deface before any derived image that retains the face (a skull-stripped brain avoids the face, a bias-corrected whole head does not).
- Inspect every output, or a random sample plus every failure flag. A tool can leave a nose or an ear.
- Defacing can degrade some downstream steps (registration, skull stripping, certain segmentations). Decide whether pipelines run before or after defacing and say so in the README; if you share face-bearing images to controlled-access users only, state that instead.
- Record the tool, version and settings in the dataset's description or derivatives provenance.
- Defacing reduces the risk of face recognition. It does not make an image anonymous in every sense, and it does nothing for the other places in the table above.

## Consent and agreement checks before any share

1. Does the consent form allow sharing de-identified data, and with whom (a public archive, controlled access, collaborators)?
2. Does it permit the licence you plan to use? A public-domain dedication is not implied by consent to share.
3. Does a data-use agreement with the site, a funder or a collaborator restrict sharing, or require review before release?
4. Are there participants who withdrew, or minors, or people from small identifiable groups? Handle each according to your ethics board's rules.
5. Who signs off? Get it in writing before deposit.

When any answer is unknown, the dataset is not ready to share, and the right output is the list of questions.

## What this skill will not do

It does not decide that a dataset is de-identified in the legal sense, and it will not upload anything. It prepares, checks structure and lists what a human must review.
