# Journal metrics, and checking that a journal is real

> Adapted for Biorouter from the journal-metrics-guide skill of wentorai/research-plugins (MIT, Copyright (c) 2026 Wentor AI; file commit bf44b3c), rewritten in Biorouter's words. Changes: the formulas and the metric table were re-checked and shortened, the Beall's list advice was replaced, and the legitimacy check, the hijacked-journal check and the use rules were written for Biorouter. See `LICENSE-UPSTREAM` at the skill root.

Journal metrics describe a journal. They do not describe a paper in it or the person who wrote that paper. Use them as context for a shortlist, never as the reason.

## What each metric measures

| Metric | Provider | What it counts | Window | Access |
|---|---|---|---|---|
| Journal Impact Factor (JIF) | Clarivate, Journal Citation Reports | Citations in the report year to items from the previous two years, divided by citable items from those two years | 2 years (a 5-year version exists) | Subscription |
| CiteScore | Elsevier, Scopus | Citations to documents of the last four years, divided by documents of the same four years; every document type counts in the denominator | 4 years | Free on the Scopus sources page |
| SJR | SCImago, from Scopus data | Citations weighted by the prestige of the citing journal | 3 years | Free |
| SNIP | CWTS, from Scopus data | Citations per paper, normalised by how often papers in the field cite | 3 years | Free |
| h5-index and h5-median | Google Scholar Metrics | The largest h so that h articles of the last five complete years each have at least h citations; the median is of those h articles | 5 years | Free |
| Eigenfactor | Eigenfactor Project, reported in Journal Citation Reports | Network influence of a journal's citations, with self-citations removed | 5 years | Check the current terms |

Windows, document types and access change. Confirm each on the provider's page before quoting it, and name the year of the figure.

Worked example of a JIF: a journal published 200 citable items in 2022 and 2023, and those items were cited 1,000 times in 2024, so its 2024 JIF is 1,000 / 200 = 5.0.

## Using them responsibly

- **Compare inside one field only.** Citation habits differ by a large factor between fields. A figure that is high in one subject category is ordinary in another.
- **Averages hide skew.** A few heavily cited papers lift a journal's mean. The median citation count tells more, when a provider publishes it.
- **Metrics can be gamed**: heavy self-citation, citation exchanges between journals, and review articles that attract citations.
- **They say nothing about one paper.** A paper in a high-factor journal can go uncited, and a paper in a modest journal can become influential.
- **Do not judge people by them.** The San Francisco Declaration on Research Assessment (DORA) advises against using journal metrics to judge individual papers or people in hiring, promotion or funding. This skill follows that advice: it is for choosing a venue, and for nothing else.

## Checking that a journal is legitimate

No single list gives a verdict, so collect evidence from several independent sources, write down what each said and when, and let the person decide.

1. **Think. Check. Submit.** (thinkchecksubmit.org) has a short checklist built by publishing bodies: do you or colleagues know the journal, can you find its contact details, is the editorial board real and reachable, are peer review and fees described, is it indexed where it says it is, and is the publisher a member of a recognised organisation.
2. **DOAJ** (doaj.org). A journal indexed in the Directory of Open Access Journals has passed its published criteria. Absence from DOAJ proves nothing for a subscription journal. A journal that claims DOAJ indexing should be searchable there by its ISSN.
3. **COPE** (publicationethics.org). Check the member list for the journal or its publisher, and read the journal's own ethics and complaints pages.
4. **Indexing claimed on the journal's site must be checked in the database.** Look the title up by ISSN in PubMed or the NLM Catalog, Scopus, Web of Science or the field's own index. A logo on a web page is not evidence.
5. **The ISSN portal** (issn.org) confirms the title, publisher and country behind an ISSN.
6. **Hijacked journals.** A hijacked journal is a clone of a real journal's site run by someone else. Reach the journal from a link in an index you trust, or from the publisher's own catalogue, never from an email or a search advertisement. Compare the web address and publisher with the index entry. A mismatch, a different submission system, or a fee that the real journal does not charge are red flags.
7. **Solicited submissions.** Unsolicited invitations that promise fast review or flatter the recipient are a reason to look harder, not proof of anything.
8. **Beall's list stopped in 2017.** The original list of potentially predatory journals and publishers was taken down in January 2017 and has not been maintained since. Archived copies are out of date and some entries have changed hands, so do not use any copy to clear or to condemn a journal.

Write the result as evidence, for example "DOAJ: listed, checked on the date; PubMed: not indexed; contact page: only a web form". Say "not enough evidence" when that is the truth. Do not label a publisher predatory on a weak signal such as a low fee or a slow site.

## Related guides

- `venue-shortlist.md` for how these checks fit into a shortlist.
- `public-access-compliance.md` for fees and open-access routes.
