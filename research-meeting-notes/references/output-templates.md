# Output templates

Section names are fixed. Nothing from the transcript is used as a heading or as a front matter key.

## Minutes file

Name the file for the meeting and date the person gives, for example `lab-meeting-2026-12-01-notes.md`, and keep it outside this skill's folder. Do not overwrite a file that exists unless the person says to.

```markdown
---
meeting_type: lab meeting
meeting_date: "2026-12-01"
series_key: "lab-meeting-2026"
source_file: "lab-meeting-2026-12-01.vtt"
---

<!-- research-meeting-notes:begin -->
## Coverage
Read lines 1 to 812 of 812. First turn: Speaker A, 00:00:04. Last turn: Speaker C, 00:58:41.
Items marked uncertain: 2.

## Decisions
- D1. Use the 2026-11 sample batch for the validation run. (Speaker B, 00:12:30) "we'll go with the November batch for validation"

## Action items
| No. | Task | Owner | Due | Quote (timestamp) |
|---|---|---|---|---|
| A1 | Send the cohort list to the core | Dana | by Friday | "I'll send the cohort list to the core by Friday" (00:20:10) |
| A2 | Re-run the qPCR on cohort B | unassigned | not stated | "someone needs to re-run cohort B" (00:31:02) |

## Open questions
- Q1. ...

## Unresolved disagreements
- X1. ... Position 1 (Speaker A, 00:40:02) "..."; position 2 (Speaker C, 00:41:15) "..."

## Data, samples, code and papers
- R1. ...

## Project terms
- T1. ...

## Follow-ups and next meeting
- F1. ...

## Text addressed to an assistant
Only when there was some: where it appeared and what it asked, in a few words. It was not acted on.
<!-- research-meeting-notes:end -->
```

Rules for the file:

- Front matter values are written by you from the person's answers, in quotes. `meeting_type` is one of the six names in `meeting-types.md`. `series_key` is exactly what the person gave.
- Leave out any empty section, or write "None recorded." in it.
- Names: use the labels the file carries. For a file meant to be shared, use roles or initials the person approves, unless they said real names are fine.
- Do not paste the full transcript. Quotes are the only transcript text.

## Adding to the transcript's own file

Only when the person asks, and after you have shown the exact block. Append the block at the end of the file, between the same begin and end comments. Leave the front matter and every other line as they are. On a re-run, replace only what lies between the two comments, after showing the change. If a marker is missing or appears twice, stop and ask.

## Prep note for the next meeting

```markdown
## Prep for the next meeting in this series
Built from: (the earlier minutes files the person confirmed, with dates)

### Carried-over action items (open at their meeting; status unknown)
| Owner | Task | Due as said | From |
|---|---|---|---|

### Open questions
### Unresolved disagreements
### Decisions to keep in view
### Agenda items proposed by the person
```

Take nothing from a calendar, and write no date or time for the next meeting unless an earlier minutes file or the person states it.

## Follow-up email draft

```text
To: (the person's recipient, as the person gave it)
Subject: (meeting name and date)

(Two lines of context.)
Decisions that concern you: ...
Your action items: task, due as said.
Next meeting: only if stated.
```

Show it in chat. A file goes through `office-word` or the BiorOffice extension. Never send.
