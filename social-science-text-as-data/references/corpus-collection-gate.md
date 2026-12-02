# Corpus collection: ethics and legality gate

> **What this is.** Questions to settle, and record, before collecting text from the web, an
> archive, a platform or a person's account for a research corpus.
> **Status:** Current.
> **Audience:** The agent and the researcher it works with.

The outline of this gate (ethical principles, robots.txt check, rate limiting, research-ethics review, data protection) is adapted
from the web-scraping-ethics-guide skill in wentorai/research-plugins (MIT, Wentor AI; see `LICENSE-UPSTREAM`), rewritten for
Biorouter. The legal summaries in the source were short and general; this version does not restate case law and gives no legal
advice. Where the law matters, the person asks their institution's counsel or research office.

## The gate

Do not fetch anything until each answer is written in the project (`corpus-plan.md`) and the person has agreed. The agent never
collects text on its own initiative, and it never works around a refusal, a login wall or a technical block.

1. **Need.** What exact concept and unit does the corpus measure, and what is the smallest set of texts and fields that serves it?
2. **Is there a sanctioned source?** Prefer, in order: a dataset the institution already licenses or holds; a data-sharing
   agreement or the owner's own export; an official API or bulk download whose terms allow research; and only then collecting
   pages. An API's terms still apply.
3. **Terms.** Read the site's terms of service and any data licence. If they forbid automated collection or reuse for research, stop and
   ask the owner for permission, or choose another source. Terms are not the whole of the law, and ignoring them is not
   a risk to take quietly.
4. **Technical signals.** Read `robots.txt` and any rate guidance. Honour disallowed paths and crawl delays. A signal that collection is
   not wanted ends the plan for that path.
5. **Access.** Only text open to anyone without logging in, or text the person is entitled to under an account of their own and the
   terms. No shared or borrowed credentials, no bypassing paywalls, rate limits, bot checks or other technical measures.
6. **People.** Does the text identify or let a reader identify people (names, handles, faces in attached images, rare stories)?
   Public posting does not remove the duty to ask the ethics board. Decide before collection whether the board must review it,
   how identifiers are removed or pseudonymised, and whether text can be quoted in a paper without making someone findable.
   Health, children's, or otherwise sensitive material raises the bar. Any sensitive text stays in a private chat and an approved
   model.
7. **Law and rights.** Which jurisdictions apply (the site's, the participants', the institution's)? Data protection law, database
   rights, copyright and any text-and-data-mining exception for research differ by place. Record what counsel or the research
   office said, not a guess.
8. **Load and manners.** Slow, cached, identified requests; no retry storms; off-peak where possible; a clear contact in the
   request header; a stop if the site pushes back.
9. **Storage and sharing.** Where the raw text lives, who may read it, how long it is kept, and what can be released with the paper.
   Often only document ids and derived measures can be shared (see Traceability in `SKILL.md`).
10. **Record.** Log date, source, query, rule set followed, counts, and anything skipped, so a methods section can state how the corpus
    was built and why it is a fair frame (what is missing, deleted or blocked).

If any answer is "unknown", the gate is closed.

## Reading `robots.txt` offline

`robots.txt` is a signal, not a permission slip. This checks an invented file held as text, with no network call, so the same
code can be run on a copy a person has saved.

```python
import urllib.robotparser

robots_text = """User-agent: *
Disallow: /private/
Crawl-delay: 5
"""
rp = urllib.robotparser.RobotFileParser()
rp.parse(robots_text.splitlines())
agent = "ResearchCorpusBuilder"
for url in ("https://example.org/articles/1", "https://example.org/private/x"):
    print(url, rp.can_fetch(agent, url))
print("crawl delay:", rp.crawl_delay(agent))
```

Expected output: the first path is allowed, the second is not, and the delay is 5 seconds. A missing or unreadable file means
nothing was learned from it, so fall back on the terms and a conservative rate.

## Related documentation

- `SKILL.md` for measurement, validation and traceability once the corpus exists.
- `qualitative-thematic-analysis` for transcripts and interview text.
