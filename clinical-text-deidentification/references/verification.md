# Checking a run, and the small-group screen

> **What this is.** How the person checks a placeholder copy before it leaves the institution, how to measure recall on their own notes, and what the small-group screen for released tables does and does not tell them.
> **Status:** Current, for version 1.0.0.
> **Audience:** the person using the skill.

## Before anything leaves the institution

1. Open the review page of each file in your own browser. The left column is the original with what was found marked; the right column is the placeholder copy.
2. Read the right column. Look for anything personal that is still there: a name no one marked, a clinic or a street, a nickname, a job title that only one person holds, a date written in words, a number that looks like a record or a pager.
3. Add each miss to your terms file, then run again into a new output folder. The first output stays as it was.
4. Delete review pages, keys and terms files when you no longer need them, from the storage where you made them.

The review page holds the original text. Keep it where the source is kept, and do not open it in a chat.

## Measuring recall on your own notes

The skill reports recall on invented text, which says little about your notes. To measure it on yours:

1. Pick 20 notes that represent what you will process (different authors, note types, departments).
2. Read each review page and mark every identifier you see in the left column, in your own working copy: write down how many there are, and how many of them are marked.
3. Recall is marked divided by total, by type. A name recall under 95 percent on your notes means the terms file is needed for every batch.
4. Do not give the numbers to a model as a reason to relax. Report the figure with the sample size, since 20 notes give a wide margin.

## The small-group screen for a released table

`scripts/risk_check.py` takes a table that is about to be released and counts how many rows share each combination of the quasi-identifier columns you name (age band, ZIP prefix, sex, a date's year, a diagnosis). It prints the number of rows and groups, the smallest group, how many groups and rows fall below `k` (5 unless you change it), and how many rows are one of a kind.

- A group of 1 is a row that anyone who knows those few facts about a person can pick out.
- The screen covers only the columns you name and only the table in front of it. It cannot see free text, a combination you left out, or what another data set adds.
- A low count of small groups is not a finding that the table is de-identified.

For a table of counts, `--count-column` reports how many cells fall below a threshold (11 by default, and 5). Combine or suppress such cells before release, and look at the cells that can be worked out from totals.

For a full disclosure assessment of a released data set, use a dedicated tool that supports a formal model and a risk assessment, and ask your privacy office for the institution's rules.
