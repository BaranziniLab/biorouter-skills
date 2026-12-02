# The reading note

One Markdown file per paper, `paper-note.md` by default. It is built to be checked: every claim
from the paper has a place, every number can be recomputed, and what the authors said stays apart
from what you think.

## Header (all lines required)

```text
> Source coverage: Full paper | Partial paper | Abstract only | Metadata only
> Locator mode: page-grounded | structure-grounded | source-limited
> Pages: <number of PDF pages>            (page-grounded only)
> Extraction confidence: High | Mixed | Low
> Source scan: clean | flagged | incomplete | not run   (what source_scan.py said, and what you did about it)
> Context verification: Paper only | Targeted external check | Externally verified
> Design lens: <the design you named, and one secondary lens at most>
> Language: <the person's language>
```

`Complete` is never a coverage value: coverage describes the input you had, not the paper's truth.

## Locator modes

| Mode | Use when | Pointer form | Never |
|---|---|---|---|
| page-grounded | PDF page indices are reliable | `[Paper: PDF p. 6, Table 2]`, `[Paper: PDF pp. 7-8, Fig. 3b]` | a printed page label in place of the PDF index |
| structure-grounded | pages are unreliable, structure is | `[Paper: Methods, Outcomes]`, `[Paper: Fig. 2]`, `[Paper: Eq. 4]` | any page number |
| source-limited | only an abstract, metadata or an excerpt | `[Paper: Abstract]`, `[Paper: Metadata]`, `[Paper: User-provided excerpt]` | claims about methods, figures or limits |

Count the first page of the file as PDF p. 1. If the printed labels differ, state the offset once in
the header. If extraction gives text with no reliable pages, switch down a mode and say why; never
guess a page.

## Labels

| Label | Meaning | Needs |
|---|---|---|
| `[Paper: ...]` | the paper reports or claims it | a locator in the note's mode |
| `[External: ...]` | a source outside the paper supports it | an identifier (DOI, PMID, URL) |
| `[Analysis]` | you infer it from evidence named in the note | the reasoning and the pointers |
| `[Hypothesis]` | testable, not tested | the test and what would refute it |
| `[User]` | the person told you | their statement |

Use the weakest verb the evidence allows: reports, observes, is associated with, is consistent with,
suggests. "Shows necessity" needs an intervention that removes the component, "shows sufficiency"
needs evidence that it alone is enough, and "causes" needs a design that supports a causal claim.

## Sections, in this order

1. **Question and answer.** The question the paper asks, in one sentence, and the answer it gives,
   with the preferred estimate and its uncertainty. The preferred estimate is the one the authors
   put forward as primary; give its table or figure and say which column or panel.
2. **Design and data.** Design type, setting, dates, data source, sample size and what the unit is.
3. **Population.** Who was included and excluded, how they were found, who is missing.
4. **Exposure or intervention and comparator.** Defined as the paper defines them.
5. **Primary endpoint.** What was measured, how, when, and whether it was prespecified.
6. **Results.** The main numbers with units, interval and denominators, then secondary results.
7. **Robustness.** What the authors checked, with the locator of each check, and what they did not.
8. **Limitations.** Two subsections that never mix:
   *Limitations stated by the authors* (only what they say are limits; if none, write that none were
   stated) and *Concerns from this reading* (`[Analysis]` only: each with the observation, why it
   matters, how it could be tested).
9. **Evidence inventory.** A table of every main figure and table: its role in the argument, its
   locator, and what it is read as showing. Every main figure and table appears.
10. **Claim-evidence matrix.** Each central claim, its pointer, the evidence type, the strongest
    statement the evidence supports and the stronger statement it does not.
11. **Numbers check.** What you recomputed (see `scripts/numeric_check.py`) and the outcome of each;
    write `None recomputed` and why if nothing was.
12. **What it supports and what it does not.** Paired lines: "Supports: ...", "Does not support: ...".
    See the can-claim lists in `appraisal-lenses.md`.
13. **Reproducibility.** Data, code, versions, parameters, instruments and reagents the paper names,
    and what is missing for someone to repeat it. Say where the paper states data and code access.
14. **Not read or not assessable.** The supplement you did not have, the figures you could not see,
    anything the scan flagged and how you handled it.
15. **Paper's standing** (optional line): retraction, correction and expression-of-concern status
    from `claim-evidence-integrity`, with the date you checked.

Optional after these: **Follow-up ideas**, only each with its gates: it is traceable to a named
limitation or unexplained result (with a locator); it is a statement that could be false; it says what
changes relative to the paper; it names the comparison, metric and a result that would refute it; it
names two ways it could fail; and it is called a candidate, never "novel", unless a prior-art search
is cited. Title the section "Candidate ideas from this reading".

## The three passes

- **Pass 1, orient (minutes).** Title, abstract, section headings, captions, conclusion. Write the
  design, the claim in one sentence, and whether the full read is worth it. Stop here for a triage
  request, and say that is what you did.
- **Pass 2, take the content.** Read the whole text. Fill sections 1 to 7, the evidence inventory and
  the claim-evidence matrix. Look at every main figure and table: what the authors want a reader to
  believe from it, then what inside it does not fit that reading (an interval wider than the gap, a
  curve that crosses, a log axis that hides a factor, one seed standing in for variance).
- **Pass 3, test it.** Recompute the numbers you rely on, compare the body with the supplement,
  find where the evidence ends, and write sections 8, 11, 12 and 13.

When body text and a table or figure disagree, record both values and both places, mark the
affected conclusion uncertain, and say what would settle it. Where the paper does not report what
the conclusion needs, write "not reported"; never supply a plausible value.

## Short worked example

An invented paper, shown only for format.

```text
> Source coverage: Full paper
> Locator mode: page-grounded
> Pages: 9
> Extraction confidence: High
> Source scan: clean
> Context verification: Paper only
> Design lens: parallel-group randomised trial
> Language: English

## 1. Question and answer
Does the invented drug Zyralon lower systolic pressure at 12 weeks compared with placebo? [Paper: PDF p. 1, Abstract]
Reported: mean difference -4.2 mmHg (95% CI -6.9 to -1.5), n=240. [Paper: PDF p. 5, Table 2, primary row]

## 8. Limitations
### Limitations stated by the authors
- Single centre. [Paper: PDF p. 8, Discussion]
### Concerns from this reading
- [Analysis] 14 of 120 in the drug arm have no 12-week value (PDF p. 4, Fig. 1); the paper does not
  say whether they differ from completers. Test: ask for the missing-data analysis.
```
