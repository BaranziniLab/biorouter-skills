# Population health assessment

Use when the question is about a place or group (a county, a city, a clinic panel, a demographic
group) and not about supplied record-level data. It usually runs on public data, so the work is
mostly choosing sources, recording terms and reading differences honestly.

## Fix the scope

Ask the minimum set of blocking questions together: the geographic boundary, the time period and
the priority outcomes, if the answer would change the conclusion. Otherwise state the assumption.

## Steps

1. **Demographic and socioeconomic profile.** Age, sex, race and ethnicity, income, education,
   insurance, housing, language, with the source and year of each.
2. **Leading causes of illness and death.** Rates with 95% intervals. Say whether they are crude
   or age-adjusted (and to which standard population), what period was pooled (small areas
   need several years), and what the denominator is.
3. **Access and use.** Insurance coverage, usual source of care, screening and vaccination
   coverage, distance to care, emergency use and avoidable admissions, as the data allow.
4. **Risk factors and social determinants.** Smoking, activity, diet, obesity, exposure and
   environment, food and housing security, transport, education, employment.
5. **Benchmarks.** Compare with state, national or peer-area figures. Separate differences that
   exceed chance from those that do not (intervals, not stars) and respect suppression rules in
   the source and in `references/disclosure-control.md`.
6. **Prioritise and recommend.** Rank needs by burden, trend, gap against a benchmark and
   amenability to action, and say how the ranking was made. Offer evidence-informed,
   group-level options for the responsible team to weigh.
7. **Record vintages.** Source, release, year, geography, extraction date and package versions.

## Sources and terms

Record the terms of each source at access time, not from memory.

- Many US federal sources are public domain, but not all (some carry data-use restrictions).
  CDC WONDER, for example, requires agreement to data-use restrictions and bars presenting death
  counts of 9 or fewer, or rates based on them. The agent never agrees on the person's behalf;
  ask them to accept, then record it.
- International and commercial sources differ (some are open licences, some non-commercial or
  share-alike). Check the licence before reusing a table in a publication.
- An API may return only national figures; county or tract detail may need the person's own export.
- Use local files and area codes already downloaded in preference to live look-ups when
  possible, and keep keys out of URLs.

## Reading small areas

- Rates for small populations are unstable. Pool years, merge neighbouring areas, or use a
  smoothed estimate and say so. Never rank tiny areas.
- A benchmark comparison is a comparison of two estimates, each with error. Use the interval of
  the difference, not two separate intervals that happen to overlap.
- Crude rates reflect age structure. Use age-adjusted rates for comparison.

## Output

A short Markdown report with the profile, the indicator table (CSV), figures (PNG), the
benchmark comparison, the priority list with its method, limitations and data gaps, and the
sources table with terms. Label it RESEARCH DRAFT: NOT FOR CLINICAL USE.
