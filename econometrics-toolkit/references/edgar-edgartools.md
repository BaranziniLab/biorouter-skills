# SEC EDGAR through edgartools: sharp edges

Adapted for Biorouter from the skills shipped with the edgartools package by
Dwight Gunning (dgunning/edgartools, MIT, `edgar/ai/skills/` at commit
fcf847e; see `LICENSE-UPSTREAM`). The "sharp edges" lists in that folder, which
record mistakes found while testing the package with agents, are rewritten here as
prose; code is shortened. Credit: Dwight Gunning and the other contributors named
in `PROVENANCE.md`.

**Not run here.** edgartools needs the network and a contact identity, is not
installed in the build environment, and no third-party package was executed to
write this guide. The calls below are the ones the pinned skills document; check
them against the installed version (`company.docs` and `filing.docs.search(...)`
are built in).

## Identity and politeness

The SEC asks automated clients to identify themselves with a descriptive
User-Agent that includes a contact, and to stay at or under 10 requests per
second. Set the identity before the first request, with a contact **the person
gives you**; never invent one and do not reuse an address the person has not
agreed to share:

```python
from edgar import set_identity
set_identity("Name contact@example.org")   # or the EDGAR_IDENTITY environment variable
```

A 429 or rate-limit error means stop: wait at least ten minutes, lower the
request rate, and do not retry in a loop.

## Entry points

```python
from edgar import Company, find, get_filings

company = Company("AAPL")                 # by ticker; use find() for a CIK or accession
filing = find("0000320193-25-000079")     # accession number to Filing
filings = company.get_filings(form="10-K").head(10)   # always bound before iterating
```

- Never build a `Filing` object by hand from a CIK and an accession; use `find()`.
- Bound every listing (`.head(n)`) before iterating or calling `.obj()`; an
  unbounded loop over all filings is the commonest way to hit the rate limit.
- `filing.search("text")` searches the filing's content (ranked); `filing.docs.search`
  searches the package's own documentation. They are different things.
- Use `filing.search()` rather than getting the text and writing a regular
  expression.

## Financials

- Use `company.get_financials()` (annual, from 10-K) or
  `company.get_quarterly_financials()` (from 10-Q) for statements and standard
  metrics. Do not mix annual and quarterly figures. Use `get_facts()` only for
  four or more years of history.
- Single-value getters (`get_revenue()`, `get_net_income()`, `get_total_assets()`)
  return **one** number for the current period, and `None` when the data is
  missing, so test before dividing. `period_offset=0` is the current period,
  `1` the prior one.
- On a 10-Q, a combined metrics call can mix quarter income with year-to-date cash
  flow. Ask for the period of each figure (`include_periods=True`) and compare
  like with like before computing a ratio.
- Do not index a statement like a data frame with positional guesses for row
  names; use the getters, or print the statement.
- A parameter that older code used (`include_dimensions=`) was removed in 6.0 and
  raises `TypeError`; use `view="standard"` or `view="detailed"`.
- A balance sheet may omit a total-liabilities line. The package offers an opt-in
  derivation that refuses missing or inconsistent inputs; do not fill the gap by
  subtraction on your own and call it reported.

## XBRL facts

- `filing.xbrl()` returns `None` when a filing has no XBRL; check.
- Concept names vary by filer. A pattern match (`get_facts_by_concept("Revenue")`)
  tolerates that; an exact match needs the full tagged name including the prefix
  (`us-gaap:Revenues`) and finds nothing for a filer that used another revenue
  concept. Apple, for example, tags a contract-revenue concept.
- Segment breakdowns return several values per period (dimensioned facts); filter
  them out when you want totals.
- Income and cash-flow items are durations (start and end), balance-sheet items
  are instants; check units and decimals before comparing.
- Use the higher-level financials first; drop to raw XBRL only for segments,
  unusual concepts and concept research.

## For econometric use

Look-ahead and survivorship still apply: a financial item is public only from its
filing date, so lag by the filing date (or use point-in-time vintages), include
filers that left the sample, and record the extraction date and package version
with every pull (`econ-finance-data-sources` rules in `SKILL.md`). Respect the
SEC's terms and keep raw pulls read-only.
