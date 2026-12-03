<!-- Adapted for Biorouter from K-Dense-AI/scientific-agent-skills, skills/literature-review/SKILL.md at commit ec59a29a03d5 (upstream skill version 1.11, last reviewed upstream 2026-09-30).
     Licence: MIT; see LICENSE-UPSTREAM at the skill root. Changes: upstream
     frontmatter replaced by this note; sections removed: the vendor self-citation section; relative paths
     rewritten to start at the skill root; the AI schematic paragraph and its requirement line were replaced by a pointer to scientific-artifacts. -->

> Upstream: K-Dense-AI/scientific-agent-skills (`skills/literature-review`), MIT. Paths in this guide are relative to the skill folder.
> Requirements stated upstream: Python 3.10+ with requests; network for DOI checks and searches. Optional parallel-cli requires Parallel authentication. PDF export needs Pandoc and XeLaTeX.

# Literature Review

## Overview

Conduct systematic, comprehensive literature reviews following rigorous academic methodology. Search multiple literature databases, synthesize findings thematically, verify all citations for accuracy, and generate professional output documents in markdown and PDF formats.

Use discipline-appropriate bibliographic databases for the reproducible search, with **parallel-web** (`parallel-cli search`) for scoping and supplementary discovery. Ranked web results and extracted excerpts cannot establish exhaustive coverage or substitute for full-text assessment. Bundled scripts process normalized records, check DOI registration, and render documents; they do not run a complete systematic review automatically.

## When to Use This Skill

Use this skill when:
- Conducting a systematic literature review for research or publication
- Synthesizing current knowledge on a specific topic across multiple sources
- Performing meta-analysis or scoping reviews
- Writing the literature review section of a research paper or thesis
- Investigating the state of the art in a research domain
- Identifying research gaps and future directions
- Requiring verified citations and professional formatting

## Figures and PRISMA reporting

For systematic reviews, use the appropriate [PRISMA 2020 flow template](https://www.prisma-statement.org/prisma-2020-flow-diagram) and reconciled screening counts. Distinguish records, reports, and studies, including reports not retrieved and reasons for full-text exclusions. Use tables or deterministic plotting for exact numbers, effect estimates, and risk-of-bias results.

Conceptual schematics are optional. The upstream image-generation scripts are not included in Biorouter; draw a schematic with the scientific-artifacts skill from the reviewed extraction table, check every label and count yourself, and never put study counts in a figure that the screening log does not support.

## Core Workflow

A literature review runs in seven phases, documented in full with commands and templates
in [references/literature-review/references/core_workflow.md](references/literature-review/references/core_workflow.md):

1. **Planning and scoping** — the question, inclusion and exclusion criteria, and scope.
2. **Systematic literature search** — multi-database searching with recorded queries.
3. **Screening and selection** — title/abstract then full-text screening with counts kept
   for the PRISMA flow.
4. **Data extraction and quality assessment** — structured extraction and risk-of-bias
   or quality appraisal.
5. **Synthesis and analysis** — thematic or quantitative synthesis across studies.
6. **Citation verification** — every citation checked against the actual source.
7. **Document generation** — assembling the review with a complete bibliography.

Record every search string and date as you go: a review that cannot reproduce its own
search is not systematic. Per-database search guidance and citation styles are in
[references/literature-review/references/search_and_citation.md](references/literature-review/references/search_and_citation.md), and a full worked
review is in [references/literature-review/references/example_workflow.md](references/literature-review/references/example_workflow.md).

## Best Practices

### Search Strategy
1. **Pilot the question**: Optionally use `parallel-cli search` for scoping, then test database queries against known eligible reports
2. **Choose complementary sources**: Justify database and registry coverage for the question; no fixed number of databases guarantees completeness
3. **Include preprint servers**: Captures latest unpublished findings
4. **Document everything**: Search strings, dates, result counts for reproducibility — save all parallel-cli output to `sources/`
5. **Test and refine**: Run pilot searches, review results, adjust search terms
6. **Preserve all eligible records**: Citation counts can order exploratory reading but must not determine eligibility or replace risk-of-bias assessment
7. **Verify retrieved content**: Extraction can be incomplete; obtain the actual full report, or record it as not retrieved

### Records, Reports, and Studies
1. **Deduplicate records, then link reports.** Preserve each raw export and source record ID.
   Compare normalized DOIs, PMIDs and other source identifiers within the same namespace.
   Flag matches by normalized title, author and year for manual confirmation when identifiers
   are missing or disagree. Use publication venue, volume, pages or article number to help
   resolve ambiguity. Record the retained ID, the source IDs it represents, and the reason for
   each merge. The bundled `search_databases.py --deduplicate` keeps the first record per
   normalized DOI and falls back to exact titles after trimming and lowercasing only among
   records without a DOI. Review these candidate groups from the raw exports and check records
   with conflicting or missing identifiers separately. Link distinct reports to their underlying
   studies using identifiers and study descriptions. Preserve separate report IDs for protocols,
   follow-ups, and other distinct reports.
2. **Keep a study-to-report map**: Preserve each source and explain which report supplies each outcome; do not count overlapping participants twice in a meta-analysis.
3. **Reconcile PRISMA counts**: Track records screened, reports sought/not retrieved/assessed, reports excluded with reasons, and included studies separately. Report counts can exceed study counts. See the [Cochrane selection guidance](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-04).

### Screening and Selection
1. **Use clear criteria**: Document inclusion/exclusion criteria before screening
2. **Screen systematically**: Title → Abstract → Full text
3. **Document exclusions**: Record reasons for excluding studies
4. **Use independent eligibility decisions**: For systematic reviews, use two reviewers for final full-text eligibility and document disagreement resolution; disclose any single-reviewer limitation

### Synthesis
1. **Organize thematically**: Group by themes, NOT by individual studies
2. **Synthesize across studies**: Compare, contrast, identify patterns
3. **Be critical**: Evaluate quality and consistency of evidence
4. **Identify gaps**: Note what's missing or understudied

### Quality and Reproducibility
1. **Assess study quality**: Use appropriate quality assessment tools
2. **Verify citations and claims**: Run `claim-evidence-integrity`'s `verify_refs.py` on the reference list (identifiers, authors and retraction notices; `verify_citations.py` was retired), then compare the reference and the cited claim with the actual source
3. **Document methodology**: Provide enough detail for others to reproduce
4. **Follow guidelines**: Use PRISMA for systematic reviews

### Writing
1. **Be objective**: Present evidence fairly, acknowledge limitations
2. **Be systematic**: Follow structured template
3. **Be specific**: Include numbers, statistics, effect sizes where available
4. **Be clear**: Use clear headings, logical flow, thematic organization

## Common Pitfalls to Avoid

1. **Single database search**: Misses relevant papers; always search multiple databases
2. **No search documentation**: Makes review irreproducible; document all searches
3. **Study-by-study summary**: Lacks synthesis; organize thematically instead
4. **Treating DOI existence as support**: A registered DOI can still identify the wrong work; check identity, claim support, corrections, and retractions
5. **Too broad search**: Yields thousands of irrelevant results; refine with specific terms
6. **Too narrow search**: Misses relevant papers; include synonyms and related terms
7. **Ignoring preprints**: Misses latest findings; include bioRxiv, medRxiv, arXiv
8. **No quality assessment**: Treats all evidence equally; assess and report quality
9. **Publication bias**: Only positive results published; note potential bias
10. **Outdated search**: Field evolves rapidly; clearly state search date

## Integration with Other Skills

- **parallel-web**: Supplementary discovery, citation chaining, and URL extraction.
- **citation-library-management**: Metadata normalization, BibTeX/CSL export, and citation formatting.
- **pubmed-database / paper-lookup**: Domain-specific retrieval and lawful full-text discovery.
- **matplotlib / seaborn**: Reproducible evidence plots and quantitative figures.
- **venue-templates**: Target-journal structure, reference style, and submission requirements.

`gget search` queries Ensembl identifiers; it is not a PubMed or bioRxiv search command. Biological entity databases can inform background sections but do not replace bibliographic searching.

## Resources

### Bundled Resources

**Scripts:**
- `references/literature-review/scripts/verify_citations.py`: retired stub; prints the replacement command and exits 2
- `references/literature-review/scripts/generate_pdf.py`: Convert markdown to professional PDF
- `references/literature-review/scripts/search_databases.py`: Process, deduplicate, and format search results

**References:**
- `references/literature-review/references/citation_styles.md`: Detailed citation formatting guide (APA, Nature, Vancouver, Chicago, IEEE)
- `references/literature-review/references/database_strategies.md`: Comprehensive database search strategies

**Assets:**
- `references/literature-review/assets/review_template.md`: Complete literature review template with all sections

### External Resources

**Guidelines:**
- PRISMA (Systematic Reviews): https://www.prisma-statement.org/
- Cochrane Handbook: https://training.cochrane.org/handbook
- AMSTAR 2 (Review Quality): https://amstar.ca/

**Tools:**
- MeSH Browser: https://meshb.nlm.nih.gov/search
- PubMed Advanced Search: https://pubmed.ncbi.nlm.nih.gov/advanced/
- Boolean Search Guide: https://www.ncbi.nlm.nih.gov/books/NBK3827/

**Citation Styles:**
- APA Style: https://apastyle.apa.org/
- Nature Portfolio: https://www.nature.com/nature-portfolio/editorial-policies/reporting-standards
- NLM/Vancouver: https://www.nlm.nih.gov/bsd/uniform_requirements.html

## Dependencies

### Optional search CLI
```bash
# CLI syntax checked with parallel-cli 0.9.3
uv tool install "parallel-web-tools[cli]==0.9.3"
# Authenticate: parallel-cli auth (or set PARALLEL_API_KEY)
```

### Python tooling
```bash
# Whole-list check, after approval to send the public DOIs (CEI_DIR is the claim-evidence-integrity skill directory)
python3 "$CEI_DIR/scripts/verify_refs.py" review.md --project-root . --ids-only
```

### Required System Tools
```bash
# For PDF generation
brew install pandoc  # macOS
apt-get install pandoc  # Linux

# For LaTeX (PDF generation)
brew install --cask mactex  # macOS
apt-get install texlive-xetex  # Linux
```

Check dependencies:
```bash
python references/literature-review/scripts/generate_pdf.py --check-deps
```

## Verification scope

The 2026-09-30 refresh checks the documented service contracts and runs the
bundled offline tests plus small public read-only probes. Search examples with
placeholder topics, credentials, or local bibliography files are illustrative;
they are not evidence that a particular review search is complete. See
[references/literature-review/references/database_strategies.md](references/literature-review/references/database_strategies.md) for exact
request/response limits and [references/literature-review/references/example_workflow.md](references/literature-review/references/example_workflow.md)
for an explicitly illustrative end-to-end recipe.
