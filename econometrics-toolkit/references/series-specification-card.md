# Series specification card and working-paper routes

Written for Biorouter; no upstream text is used.

## The card

Every time series or panel variable that enters an analysis gets one card, kept
beside the code (a YAML or markdown file named for the variable). It stops the
commonest macro and finance errors: a revised series treated as real-time data,
a seasonally adjusted series mixed with an unadjusted one, a rebased index, a
series whose definition changed.

An example with invented values (the series id and dates are placeholders to show
the fields):

```yaml
variable: unemployment_rate
source: FRED (Federal Reserve Bank of St. Louis)      # or BLS, Census, WRDS table, ...
series_id: UNRATE                                      # the provider's own code
definition: civilian unemployment rate, percent, 16 and over
frequency: monthly
unit: percent                                          # and the scale: thousands, index base year
seasonal_adjustment: seasonally adjusted               # or not
vintage: ALFRED vintage 2025-01-10                     # or "latest as of <date>"
retrieved_on: 2025-01-10
sample: 1990-01 to 2024-12
transformation: level                                  # log, first difference, growth rate, real (deflator id)
revisions: revised monthly for years; real-time analysis needs the vintage
breaks: new population controls each January (record the dates; do not splice silently)
missing: none
access: free API key, no redistribution limit stated   # licence and terms; WRDS licences restrict sharing
```

Fields to fill for every card: source and series id, definition and unit, frequency,
adjustment, vintage or retrieval date, sample, transformation and its order (deflate
before logging), revisions and breaks, and the licence terms. Save the raw pull
unmodified; derive transformed series in code.

## Working papers and literature routes

For recent unpublished work in economics and finance, search NBER working papers,
SSRN, and RePEc (IDEAS), and check whether a working paper has since appeared in a
journal, because findings and even samples change between versions; cite the
version you used and its date. Route the search itself (what to read, how to map a
field, how to judge coverage) to `literature-landscape-review` when that skill is
installed, and check what you cite with `claim-evidence-integrity`.
