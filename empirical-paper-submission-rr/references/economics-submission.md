# Economics and social-science submission checklist

Adapted from the AER-Skills `aer-submission` skill (MIT; Bryce Wang; see `LICENSE-UPSTREAM`) and
extended from the earlier version of this skill. The journal numbers below are a snapshot of one
journal family's rules as that source recorded them in 2026. They are an example of the kind of
rule to look for. Read the journal's current instructions and put the real numbers on the venue
rules sheet.

## What is particular to economics

- **Classification and keywords.** JEL codes, primary and secondary, that match the paper's
  content, and keywords after the abstract.
- **Disclosure.** Many journals want one disclosure statement per author, including a statement of
  "nothing to disclose", covering funding, paid or significant unpaid positions and any party with
  a stake in the result. Editor conflicts are listed by name in the form.
- **Registration.** For an experiment, a registry entry (AEA RCT Registry, OSF) that is referenced
  in the paper and matches what was run.
- **Working papers.** Posting in a series such as NBER or SSRN is generally not prior publication
  in economics, but check the venue.
- **Tables.** Some journals ask authors not to use significance stars and to show magnitudes;
  tables use clean horizontal rules and notes that state the method, the interval type, the
  sample and N.
- **Data and code.** A data editor often checks a replication package as part of publication, so
  prepare it now (below).

## Replication package

Follow the data editor's guidance and the Social Science Data Editors' template README:

- one master script that runs from raw data to every table and figure, with expected run time and
  hardware;
- software and package versions (Stata `version`, vendored ado files, an `renv` lock file, a Python
  lock file);
- a data citation and availability statement for every source, including how to request restricted
  data (administrative data, proprietary vendors, confidential surveys);
- a list mapping every table and figure to the script and line that produces it.

`replication-package-audit` checks the package from a clean environment. Run it before submission,
not after acceptance. Stata and R project structure is in `econometrics-toolkit`.

## Length arithmetic (example)

Venues differ in what counts. As an example of the arithmetic to expect from a short-format
journal: a word budget of 7,000 less 200 for each exhibit, with a cap of five exhibits, counting the
main body, footnotes and in-paper appendices but not references, exhibits or the supplement. A
general-interest long-format paper may instead use a page guideline at a set font size, spacing and
margins, counting figures, tables and references. Do the arithmetic from the rules sheet and
record every count. If it cannot fit, the paper belongs in a longer format, not in a shorter one
with the text cut to fit.

## Routing among a journal family

Run this before submitting:

```
Is the contribution sharp enough for the short format?
  yes: is it of interest across subfields?
         yes: the short-format general journal
         no:  the field journal for its subfield
  no:  does it interest readers across subfields?
         yes: the long-format general journal
         no:  the best-fitting field journal
```

A field journal is not a fallback after a general-journal rejection: the clock resets and the
chance of acceptance for the same paper is the same. Submit where the paper fits.

## Cover letter

Optional at many economics journals. Use it for a conflict with an editor, data-access limits the
editor must know about, and prior submissions within the family, in 200 words or fewer and through
the form field if there is one.

## The R&R round in economics

Run the revision plan, the numbered robustness appendix and the resubmission package from the main
skill. Specific to the field:

- Re-run `causal-identification-gates` when a referee challenges identification, and
  `econometrics-toolkit` for alternative estimators or standard errors.
- Pre-specify what result would change the paper's claims, and report checks that contradict the
  main result and say how the conclusion changes.
- Some publishers let authors forward reports from another journal in the same family to a new
  submission. Ask first.
- On resubmission, the format rules apply again in full: recount the abstract, redo the length
  audit, refresh disclosure statements if funding or affiliations changed, and update any
  generative AI statement if tools were used in the revision.

## Mistakes seen often

- A 108-word abstract "that should be fine" where the limit is 100.
- A 600-word cover letter that pitches the paper.
- Uploading the LaTeX source as the review file.
- JEL codes that do not match the paper.
- A short-format paper over its word budget because it "has only two exhibits".
- Holding the replication deposit until after acceptance.
