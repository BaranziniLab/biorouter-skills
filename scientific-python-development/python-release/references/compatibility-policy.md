# Filling in and keeping up `COMPATIBILITY.md`

The compatibility document is the written promise behind the version number. Update it in the same
commit as the changelog, before the tag.

## Sections

1. **The promise**: one paragraph saying what a given `X.y.z` guarantees and what forces a major
   version. Keep it short enough that a user reads it.
2. **Surfaces**: a table of the public interface. Each row has a tier (`experimental`, `preview`,
   `stable`), the version it entered that tier, and a note. A surface is anything a user can build on:
   the importable API, the command line, file formats, numerical results and the supported Python and
   dependency versions.
3. **Deprecations**: a row for each thing that is going away: item, deprecated in, removable in,
   replacement. Nothing in a `stable` surface is removed without a row, a `DeprecationWarning` that
   names the replacement and the removal version, and at least one release in between.
4. **Readiness for 1.0**: a checklist that says what "stable enough to promise" means for this
   project.

## Per-release rules

- **A surface changed tier:** edit its row and write the version in the "Since" column.
- **A new deprecation:** add the row and the warning in the same commit.
- **A change breaks a `stable` surface:** the release is a major one. If that is not wanted, keep the
  old behaviour working and deprecate it instead. Prefer keeping young surfaces at `preview`.
- **A change moves numbers:** treat it as a change to the "numerical results" surface. Give the old
  and new behaviour in the changelog and, where possible, a switch that restores the old result.
- Stamp "Last updated: version (date)".

## Compatibility words worth knowing

- Backward compatible: new code reads data written by old code.
- Forward compatible: old code ignores fields it does not know, so it can read data from new code.
- A formal schema registry also names modes such as backward-transitive, which checks a change
  against every earlier version, not only the last one. For file formats that outlive a release,
  test against saved files from every earlier major version (golden files made from invented data).
