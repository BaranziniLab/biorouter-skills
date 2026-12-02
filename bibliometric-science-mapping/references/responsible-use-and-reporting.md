# Responsible use and the reporting checklist

## Principles

Two public statements guide this skill: the San Francisco Declaration on Research Assessment
(DORA) and the Leiden Manifesto for research metrics (Hicks, Wouters, Waltman, de Rijcke and
Rafols, Nature, 2015). In plain terms:

- Do not use journal-level metrics such as the impact factor to judge a single paper or person.
- Quantitative indicators support expert judgement and do not replace it.
- Measure against the stated mission of the person, group or programme, not against a generic list.
- Keep data collection and analysis open to those evaluated, and let them check the data.
- Allow for differences between fields in publishing and citing practice.
- Base judgement of individuals on a qualitative reading of their work.
- Avoid false precision: small differences in a count are noise.
- Recognise the effect of indicators on behaviour, and revise them.

The consequences for this skill:

1. A request that reduces to "who is the best researcher in X" is declined. Offer a field-level
   description instead (who is active, which institutions publish, how teams connect), with
   disambiguation limits stated.
2. A request to compare two named people or labs by indicators is declined, unless it is a
   description of their publication output with the caveats, requested by those people themselves
   for their own use.
3. A map of a field is described as a description of retrieved literature.

## Reporting checklist

Run it before any result is cited, and put the answers in the methods or a supplement. Each item
is a statement the writer can check against a file or a log.

Data
- [ ] Database or databases, with access route (web interface, API, bulk file), and the date of retrieval.
- [ ] The exact query string, filters (years, document types, languages) and the number of
      records at each step, from retrieved to analysed.
- [ ] Hand-checked precision from a random sample, and what was done about it.
- [ ] Coverage limits named for this database and field.
- [ ] If two databases: the overlap and the merge rule.

Cleaning
- [ ] Duplicate rules and counts removed.
- [ ] Thesaurus and stop list, listed or deposited.
- [ ] Author and institution disambiguation method, identifier coverage and estimated error.
- [ ] The counting method (full or fractional).

Analysis
- [ ] Unit, relation and normalisation measure; the minimum counts.
- [ ] Software and version, parameters, random seeds.
- [ ] Clustering resolution, the sweep and stability result.
- [ ] Citation normalisation: field scheme, window, group-size minimum, self-citation handling.
- [ ] Burst and growth denominators stated; last year flagged.
- [ ] Check of the main finding under one alternative choice.

Interpretation
- [ ] Claims are about retrieved records, not about all research.
- [ ] No claim of a gap drawn from empty map space.
- [ ] No ranking of individuals.
- [ ] Retractions in the set were looked for and handled.
- [ ] Data and scripts shared, or the reason they are not.

If a box cannot be ticked, write the limitation in the report instead of leaving it out.

## Related documentation

- `data-sources-and-coverage.md`, `normalisation-and-clustering.md`
