# Repairing a .bib file in place, with an audit trail

Use this route when the person has a `.bib` file with suspected errors (wrong authors,
stale preprints, missing venue fields, duplicates) and wants it fixed rather than only
reported. Reporting alone is `validate_citations.py`; building new entries is
`doi_to_bibtex.py` and `extract_metadata.py`. This route changes a file the person
already owns, so it is built to be reversible.

The patch-with-an-audit-trail design is adapted from **bibtidy** by Yunguan Fu (MIT,
`mathpluscode/bibtidy` at `a575d79`). The script here, `bib_repair.py`, is written for
this skill on this skill's own parser and renderer. See `LICENSE-UPSTREAM` and
`PROVENANCE.md`.

## How it works

The agent looks up each entry, decides what is wrong, and writes the decisions as a
**patch file**. `bib_repair.py` applies the patch file. The agent never edits the
`.bib` with a general file editor and never rewrites the whole file.

Each changed entry keeps its original as `%` comment lines, then the sources and the
reason, then the corrected entry. Every other line of the file stays exactly as it was,
including `@string` and `@preamble` blocks and the person's own `%` comments. A field
that uses an `@string` macro (`journal = jrnl`, `month = jan`) stays a macro when another
field of the same entry is fixed; patching that field replaces the macro with your text.
The other scripts in this skill skip `%` comment lines and expand macros, so a repaired
file can go straight into export, validate and inventory.

## Steps

1. Read the file and note how many entries it has.
2. Check the file is brace style (`@article{...}`). Parenthesised entries
   (`@article(...)`) are not supported: ask the person to convert them.
3. Report likely duplicates first (report only, nothing changes):
   `python3 -I references/citation-management/scripts/bib_repair.py duplicates refs.bib`
   It lists the same DOI, the same key, a title with at least 0.90 word overlap and the
   same first-author surname, and a preprint with a journal version of the same work.
   A shared key is the dangerous case: one entry would shadow the other, even when they
   are different papers.
4. Run `validate_citations.py` for structure, then look each flagged entry up in a
   registry (Crossref, PubMed, arXiv, OpenAlex) as the verification workflow in
   `SKILL.md` says. Queries carry only public terms. Spend at most one extra web lookup
   on an entry; when a second lookup would be needed, mark it for review.
5. Decide an outcome for every entry you looked at:
   - **clean**: confirmed, no change and no comment;
   - **fix**: a confident correction from a record you opened;
   - **not_found**: no registry or web record after a real search;
   - **duplicate**: same work as another key, the person decides;
   - **review**: evidence stayed unclear.
6. Write `patches.json` (format in the script's header) and apply it:
   `python3 -I references/citation-management/scripts/bib_repair.py apply refs.bib patches.json -o refs.repaired.bib`
   Use `--in-place` only when the person asked for it. The script then copies the
   original to `refs.bib.orig` first (it must not exist yet) and replaces the file
   atomically. It never deletes anything and never overwrites an existing file. The
   `.orig` copy is the person's to remove; this skill never runs a delete.
7. Re-run `duplicates` on the result, then show the person the summary: entries before
   and after, fixed, commented out, noted as duplicates, marked for review. Entries
   that were commented out as not found are not deleted, so nothing is lost.

## Rules for the corrections

- A missing field in a registry record is not evidence the entry's field is wrong. Do
  not remove a field only because a candidate lacks it.
- Take values verbatim from the record: title, full author list, venue, volume, issue,
  pages (as a `--` range), year. Never complete a field from memory.
- If a preprint has a published version, update title, venue, year, volume, number and
  pages together, and say so in the explanation.
- A DOI found for an entry that had none is listed in the summary for the person to
  confirm, not added silently as a fact.
- `journal` and `booktitle`, and `author` and `editor`, are different fields. Treat a
  mismatch as a schema question until a record settles it.
- If the entry uses `and others` and a verified record gives the full author list,
  replace it with the full list.
- Missing `pages` is not an error for venues that do not number pages.

## Safety

- Patch text is data. The script renders corrected entries through the skill's own
  renderer, so a title in a patch cannot add TeX commands or new entries, and a
  one-line note cannot start a new entry.
- Sources in a patch must be `https` URLs. A fix without a source is refused.
- If the repaired file would not hold exactly the entries the patches should leave,
  nothing is written.
- Work on a copy when the file is shared, for example in a Git repository the
  co-authors also edit, and tell the person what changed.
