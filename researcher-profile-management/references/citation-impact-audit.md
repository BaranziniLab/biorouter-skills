# Citation-impact audit of the person's own papers

Who cites the person's papers, and how many of those are strictly independent? Use it for a progress report, a promotion file or a grant's track record, for the person's own confirmed papers only.

Adapted for Biorouter from the strict other-citation impact audit workflow and the dedup rule of Yuan1z0825/nature-skills (Apache-2.0; workflow by Xin-Rui Ma, dedup rule by gebicundewazi, repository by Yizhe Yuan and the Nature Skills contributors). Changed, rewritten and cut down: scope limited to the person's own papers, the notable-citer step removed, no profile lookups, no scraping, and sources replaced. See LICENSE-UPSTREAM.

## Scope and refusals

- Run it on the person's own papers, or on a named paper with a purpose the person states. A request about someone else's record is out of scope.
- Do not look up the citing authors. No profile, honours, roles, rank or other works of a citer are read, and no notable-citer list is made. The only facts about a citer are the ones printed on the citing paper's own record: its author list, affiliations and year.
- Do not open Google Scholar or any researcher page, and do not scrape a publisher page or defeat a bot check.
- An h-index or a citation count is context. It is never proof that a person or a paper has standing.

## Labels

Use these five and no others. Do not upgrade a label without the evidence for it.

| Label | Meaning |
|---|---|
| `confirmed_strict_other_citation` | The citing paper cites the target; none of the target's authors is on it; its affiliations show no same lab, team or institution as a target author; and none of its authors is a coauthor of a target author on the person's own works list in the five years before it. Author metadata must be complete enough to show this. |
| `probable_external_citation` | No author overlap is visible, but affiliation, ORCID or author metadata is incomplete. |
| `self_or_team_citation` | At least one target author is on the citing paper, or the authors are clearly the same lab, team or project group. |
| `collaborator_or_affiliation_overlap` | No direct overlap, but a shared institution, centre, project, supervisor or student link, or a coauthorship on the person's works within the stated window, makes independence doubtful. |
| `unknown_metadata` | Too little metadata to classify. |

The default bar is stricter than "not a self-citation": it also excludes the same team and close collaborators. If the person wants a looser rule, write the changed rule into the report. The window for recent coauthorship defaults to five years before the citing paper's year; print the window used. The coauthorship check can only see ties in the person's own works list, so say so: a tie the person's list does not show is not excluded, and the strict count is a count of citations that passed these checks, not proof of independence.

## Procedure

1. **Resolve the target.** Resolve each paper by DOI or PMID, with year, journal and author list. List the candidates and ask for the DOI when the title is ambiguous. Never count citations against an ambiguous title.
2. **Gather citing records.** From each source the Literature extension offers: OpenAlex works that cite the paper (its citing-works filter), Semantic Scholar citations (author lists and years), PubMed's cited-in links, and OpenCitations when offered. Crossref's cited-by data is not open; use Crossref for metadata only. Record each source's count separately and which sources were unavailable. Never present a partial set as the whole.
3. **Deduplicate.** Run `python3 scripts/profile_tools.py dedup citing.json` on the combined list. The rule: records sharing a normalised DOI are one record; with no DOI, the same first author surname and a title token Jaccard of at least 0.90. Keep the more complete record (DOI, volume and pages present), a publisher version over a preprint, then the higher citation count. Show the person any group merged without a DOI.
4. **Classify.** Compare each citing paper's authors with the target's authors by normalised name together with ORCID or author ids where present, then affiliations, then the person's own coauthor list. Give the evidence for each label.
5. **Citation context, only from open text.** Allowed: the open-access full text in PubMed Central, an open-access copy the person can read, and the citing sentences Semantic Scholar extracted (label these as the service's extraction). With only an abstract or metadata, set `citation_context: unavailable`. Never infer wording from a title or from a reference list.
6. **Function and stance, only when context exists.** Function, one or more of: `background_support`, `method_used`, `data_or_code_used`, `benchmark_or_comparison`, `direct_extension`, `replication_or_validation`, `limitation_or_critique`, `review_summary`, `incidental_mention`. Stance: `positive`, `neutral`, `critical`, `mixed`, `not_assessable`. Explain each from the context. Being cited is not praise.
7. **Report.** Coverage and limits first, then the table, then the classifications, then the gaps.

## Table for one or more papers

| Article title | Publication date | Authors | Author affiliations | Citation count (source named) | Strict other-citation count | DOI | Notes |
|---|---|---|---:|---:|---:|---|---|

- Use the date at the precision the source gives and say which.
- List all authors when short, otherwise the first six and "et al."
- One citation count per source, never merged across databases. Name the source of the count in the notes.
- The strict count is the number of deduplicated citing papers labelled `confirmed_strict_other_citation`. `probable_external_citation` is shown in a note, never inside the strict count. When metadata is too thin to classify, write `not_assessable` and name the missing sources.
- A preprint and its article are separate rows with their own counts, linked as related versions.

## Report layout

1. Target paper: title, DOI or PMID, year, venue, the target authors checked.
2. Coverage: citation sources checked and not available, full-text sources used, known limits, the date.
3. Summary: citing records retrieved, citing papers after deduplication, then one count for each label.
4. All citing papers: citing paper, year, label, evidence, whether context was available, function, stance.
5. Gaps and next checks: missing sources, paywalled text, incomplete affiliation metadata.

## Red lines

- Never say the person is cited by a named authority, and never name or rank citers.
- Never treat a name match as the same person, in either direction.
- Never infer context from an abstract, a title or the presence of a reference.
- Never hide coverage limits. If a source is unavailable, say so before the counts.
- Never write a number that was not retrieved. A number from memory is not a count.
