# Grey literature and references with no identifier

Books, reports, theses, standards, web pages and unindexed proceedings can be real and still
invisible to every registry. The verifier leaves such a reference `UNVERIFIED`; this is the
procedure for settling it by hand.

1. **Blind re-fetch.** Search again from the title and first author only, ignoring any link in
   the entry. Try the publisher, an institutional repository, WorldCat or a library catalogue
   for books, the standards body for a standard, and the issuing organisation for a report.
2. **Primary source.** Prefer the issuing body's own page or a dated archive copy over a
   mirror, a citation aggregator or a model's summary.
3. **Compare.** Title, authors or issuing body, year, edition or version, and the passage that
   was cited.
4. **Record the result in the ledger.** Found and matching: write the stable link and the date.
   Found but different: the citation is wrong, correct it. Not found: say what was tried.
5. **Calling it fabricated** needs both findings: the entry's own link fails (or there is none)
   AND an independent search from the title and first author finds nothing. Either one alone is
   `UNVERIFIED`. Record both in the ledger (`link_failed`, `search_failed`); the ledger checker
   refuses a fabricated call without them.
6. Web pages change. Cite the archived or dated copy that was read, and keep the access date.
