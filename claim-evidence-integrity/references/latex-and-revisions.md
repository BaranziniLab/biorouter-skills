# LaTeX manuscripts and revisions

## Citation harvest

`scripts/harvest_latex.py main.tex --root . --bib refs.bib --bbl main.bbl` reads the files a
LaTeX manuscript really uses and reports, in `qc/latex_citations.json`:

- every key used by an allowlisted cite command (`\cite`, `\citep`, `\citet`, the natbib and
  biblatex families, the multi-key `\cites` family), with first file and line and use count;
  author-defined commands are counted only when named with `--extra-command`;
- `\nocite` keys, and `\nocite{*}` as "the whole .bib file";
- keys cited but missing from the `.bib` file, `.bib` entries nothing cites, duplicate keys;
- with a `.bbl`: keys it lists that nothing cites and keys cited but missing from it. A `.bbl`
  that disagrees with the citations is stale, and the submission would print the wrong list.

Comments, `comment` blocks and verbatim-like environments are skipped, so a key mentioned only
there is not counted. Files are read only under `--root`; an `\input` that leaves it, directly or
by a symbolic link, is refused and reported. Run `verify_refs.py` on the `.bib` after the harvest
so the keys that are really cited get the registry check and the notice check first.

## Frozen bibliography (revisions)

For a resubmission, run `verify_refs.py refs.bib --ids-only --frozen-baseline qc/reference_audit.json`
(keep a copy of the audit from the submitted version). Unchanged entries keep their verdicts;
added, changed and removed entries are listed, and a revision that was meant to leave the
bibliography alone but did not is visible at once. Then rerun without the flag before
submission so every notice check is current.
