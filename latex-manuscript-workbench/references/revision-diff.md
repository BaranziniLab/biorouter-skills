# Marked-up revisions with latexdiff

> **What this is.** How to produce and check a marked-up (tracked-changes style) PDF between two versions of a manuscript.
> **Status:** Current.
> **Audience:** the agent preparing a revision for reviewers or co-authors.

`latexdiff` compares two `.tex` files and writes a third whose changes are marked (additions blue and underlined,
deletions red and struck through). It is a Perl program that reads both sources, so it runs in the same sandbox as
TeX.

## Steps

1. Keep the submitted source untouched in its own folder (`old/`), and the revised source in the project (`new/`).
2. Make the diff, reading `old/` and writing only inside `new/`:

   ```
   python3 -I scripts/tex_sandbox.py exec --project new --read-dir old -- \
     sh -c 'latexdiff --flatten ../old/main.tex main.tex > diff.tex'
   ```

   (Adjust the relative paths to your folders; `--read-dir` names the old folder so the sandbox lets it be read.)
   `--flatten` merges `\input` and `\include` files. For a paper with a custom preamble, add `--exclude-textcmd` or
   `--append-textcmd` for commands whose arguments should not be marked (`--append-textcmd="section,cite"` is a start).
3. Build `diff.tex` through the gate: `build_gate.py new --main diff.tex`. It often needs one fix: a marked equation or
   a command latexdiff mangled. Fix `diff.tex`, never the clean source.
4. Read the changed pages. latexdiff marks wording, not meaning: a moved paragraph shows as a deletion and an insertion.
5. Ship the clean source, the diff PDF if the venue wants one, and the response letter, in separate files.

## Care

- A diff PDF shows what the authors removed. If the venue is blind, the diff PDF must pass the anonymity sweep too.
- latexdiff cannot see changes in figures, tables built from data files, or bibliography entries. Say so in the cover note.
- Do not edit `diff.tex` by hand to make the changes look smaller. If the person wants a smaller diff, ask which wording
  should be reverted.
- If `latexdiff` is not installed, say so; the gate does not fake a diff. The `latexdiff-vc` wrapper that reads git
  history is not used here, because it runs `git` and the version control tool inside the build.

## Related documentation

- `anonymity-and-resubmission.md`
- `sandboxed-builds.md`
