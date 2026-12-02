<!-- Biorouter addition: written for this skill, not part of sciwrite. -->

# Long-manuscript mode

For a thesis chapter, a long article or a whole thesis, one pass over the
whole text loses detail and runs out of room. Split the work into section
reviews, run them in parallel when the host can, and consolidate them with one
editor who sees all of the results.

## Steps

1. **Set up once.** Read the whole text just enough to list the sections and
   to fix three shared records, and give all three to every section reviewer:
   the **term list** (defined terms and abbreviations with their first
   definition), the **numbers list** (sample sizes, doses, group counts, main
   results and where each is stated), and the **lock list** (see
   polish-mode.md).
2. **Reverse outline first.** Build the reverse outline (reverse-outline.md)
   for the whole text. Fix structure problems before line editing.
3. **One reviewer per section.** Each section reviewer runs Passes 1 to 3 on
   its section, plus the section guidance, and reports in the standard format.
   Reviewers do not edit; they report with locations and exact quotations.
4. **Whole-document passes stay whole.** Passes 4 and 5 (terminology and
   numbers) run on the full text, using the shared lists, because a renamed
   term or a mismatched number usually sits far from its source.
5. **Consolidating editor.** One agent merges the section reports:
   - removes duplicates, and groups repeated problems across sections;
   - resolves conflicts between reviewers (two different rewrites of one
     sentence: keep the smaller one);
   - **propagates a found error.** When any reviewer finds a wrong number, a
     renamed term, an undefined abbreviation or a mis-stated claim, the editor
     searches the whole text for every other occurrence and lists them all,
     each with its location;
   - reapplies the severity scale, and writes the top five revisions across
     the whole document.
6. **Hand over one report**, not the section reports.

## Rules that keep it safe

- A section reviewer sees only its section and the three shared lists. It must
  not be given the author's private notes or other files.
- If the text is confidential (a manuscript under review for someone else, or
  unpublished data the author has not cleared), do not send it to a model or
  service the author did not approve. Ask first.
- The editor never edits the manuscript. It writes one report. Use apply mode
  (apply-mode.md) afterwards if the author wants the edits in the file.
- Say in the report how the document was divided, so the author can see what
  each reviewer covered.
