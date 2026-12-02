---
name: code-simplifier
description: Simplify and refine recently-modified code for clarity, consistency, and maintainability while preserving exact functionality. Use after writing or editing code, or when asked to clean up / simplify a change.
license: Apache-2.0
user-invocable: true
metadata:
  version: "1.2.0"
  origin: "adapted"
  upstream: "anthropics/claude-plugins-official/plugins/code-simplifier@de573bd84695c6657b28f05ffe32c37bb54d1f55"
  credit: "Adapted from code-simplifier plugin by Anthropic (Apache-2.0)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

<!-- Adapted for Biorouter from anthropics/claude-plugins-official/plugins/code-simplifier (Apache License 2.0). -->

# Code simplifier

Refine code so it is clearer, more consistent, and easier to maintain — without
changing what it does. Favor readable, explicit code over clever, compact code. This is
a balance: simpler, not terser.

## Scope

By default, only touch code that was recently modified in this session. Do not refactor
the whole file or unrelated code unless explicitly told to widen the scope. Identify the
changed regions first (e.g. `git diff`), then work within them.

## Preserve functionality — non-negotiable

Change only HOW the code does its job, never WHAT it does. All outputs, side effects,
public APIs, and observable behavior must stay identical. If a "simplification" would
alter behavior, do not make it.

## Apply project standards

Read CLAUDE.md and follow the project's house style and naming conventions. For
language-specific idioms, defer to the sibling skills rather than baking in rules:
- Python → `python-scripting`
- R → `r-scripting`
- biology-domain code → `bio-skills`

## General principles

- Remove needless complexity and nesting; eliminate redundant code and dead
  abstractions — but do not over-abstract or merge unrelated concerns.
- Prefer clear control flow over clever one-liners. Avoid dense, packed expressions.
- Avoid nested ternaries; use `if`/`else` chains or a dispatch table / match for
  multiple conditions.
- Keep names meaningful and consistent.
- Drop comments that merely restate obvious code; keep comments that explain *why*.
- Do not change public behavior, signatures, or APIs.
- Choose clarity over brevity. Fewer lines is not the goal; easier to read, debug, and
  extend is.

## Remove AI-written residue

When the change was written by an AI assistant, look for what a careful person would not have left in. Work only inside the diff against the repository's own default branch (`git merge-base HEAD origin/<default branch>`, never a branch name written into the skill).

- Comments a person would not add, or that do not match the comment style of the rest of the file.
- Defensive checks and `try`/`catch` blocks that are unusual for that area, above all on paths whose input is already validated.
- Type escapes the file does not otherwise use: an `any` cast in TypeScript, `cast(Any, ...)` or a new `# type: ignore` in Python, a new `suppressWarnings()` or `try(..., silent = TRUE)` in R.
- Naming, spacing or structure that differs from the surrounding code.
- Emoji in code, comments and log messages.

Limits that keep this safe:

- A defensive check or `catch` may go only when every caller is shown to pass validated input. Otherwise report it and leave it.
- Never remove error handling around file, network or database calls, permission checks or privacy checks.
- Run the project's tests after the edit and say so if the project has none.
- End with a report of one to three sentences, after the per-change diffs below.

## Process

1. Find the recently changed code.
2. Spot opportunities to improve clarity and consistency.
3. Apply project standards and the principles above.
4. Confirm functionality is unchanged.
5. Show the change and explain it briefly.

## Output

For each change, show a before/after diff and a one-line reason. Example (Python):

Before:
```python
def label(x):
    return "hi" if x > 10 else ("mid" if x > 5 else "lo")
```
After:
```python
def label(x):
    if x > 10:
        return "hi"
    if x > 5:
        return "mid"
    return "lo"
```
Reason: replaced a nested ternary with a flat if-chain — same result, easier to read.

In this Bash example, `$f` names a regular file. Print `nonempty` if the file has at least one byte and otherwise succeed silently.

Before:
```bash
if [ ! -s "$f" ]; then
    :
else
    echo nonempty
fi
```
After:
```bash
if [ -s "$f" ]; then
    echo nonempty
fi
```
Both forms test the file size once. Bash returns success when no `if` branch runs, so the empty branch can be removed.

Keep edits small and reviewable. If you find nothing worth simplifying, say so rather
than inventing churn.
