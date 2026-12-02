# Overleaf sync through the git bridge

> **What this is.** How to keep a local paper folder and an Overleaf project in step without the agent ever holding the access token.
> **Status:** Current.
> **Audience:** the agent and the person who owns the Overleaf project.

Overleaf's git bridge (a paid-plan feature at the time of writing; check the person's plan) lets a project be cloned and pushed
with git. The agent works on a local folder; collaborators work in the Overleaf editor. The risk is not git. The risks are
a token that leaks, a push that overwrites a collaborator, and two sides edited at once.

## The token stays with the person

1. The person creates a git token in their Overleaf account settings and authenticates **once, in their own terminal**, so the
   operating system's credential helper stores it. The agent does not run that step and does not ask for the token.
2. A clone's remote URL must be the plain `https://git.overleaf.com/<project id>` with no token or password in it.
3. If a token appears in the chat or a file, the agent says so, tells the person to revoke it in their Overleaf settings, and
   does not use it. A token looks like `olp_` followed by 20 or more letters and digits.
4. If a push answers 401, the stored credential has expired. Tell the person to authenticate again themselves.

`overleaf_guard.py scan CLONE [--history]` looks for the token pattern and for passwords in remote URLs: in the working tree,
`.git/config` and, with `--history`, every commit. It prints a masked fragment, never the whole token.
`overleaf_guard.py install-hook CLONE` writes a pre-commit hook that refuses a commit adding a token (it never overwrites an
existing hook).

## Two folders, one writer at a time

- `paper/` is the local working copy the agent edits.
- `paper-overleaf/` is the git clone of the Overleaf project, next to it, never inside it.
- At any moment one side is the writer. Switch on purpose: **pull** before an editing session, **push** after it. If the person is editing in
  Overleaf, the agent reads the local copy and changes nothing until they say they are done.

## Pull

Run `git pull --ff-only` in the clone (the person's credential helper supplies the login). Then show the person what came in:
`git diff --stat OLD..NEW` and the prose hunks. Do not copy the whole clone over `paper/`. For each hunk:

| Hunk | Do |
|---|---|
| clean wording improvement | bring it into `paper/` |
| a changed number or claim | bring it in, then route to `claim-evidence-integrity` |
| a new or changed `\cite` | bring it in, then rerun the pre-flight (P07) |
| a half sentence, a typo, a commented-out block | show it to the person; do not bring it in on your own |
| a new section or restructure | stop and ask |

## Push, with a confirmation id

```
python3 -I scripts/overleaf_guard.py plan paper paper-overleaf          # what would be added, changed; prints PLAN_ID
python3 -I scripts/overleaf_guard.py apply paper paper-overleaf --confirm PLAN_ID -m "message"   # copies and commits in the clone
python3 -I scripts/overleaf_guard.py push-plan paper-overleaf          # prints the change to send; PUSH_ID
python3 -I scripts/overleaf_guard.py push paper-overleaf --confirm PUSH_ID
```

- `plan` lists additions and changes. A deletion is listed and left alone unless `--delete` is given, and it is in the plan id.
- **Show the person the plan and wait for a clear yes before `apply`, and again before `push`.** The id binds the confirmation to
  the exact change: if the files move after the person agreed, the id no longer matches and the script refuses. The scripts
  cannot tell who typed the id; the rule is yours to keep.
- Build junk (`.aux`, `.log`, `.bbl`, `.synctex.gz`, `.DS_Store`) and the `build/` and `.git/` folders are never copied.
- `push` refuses when the remote is ahead (pull first), when a token pattern is found, and when a remote URL carries a
  credential. It never uses `--force` and never resets.
- A commit message says what changed and why in words a collaborator reads in Overleaf's history.

## When the two sides diverged

If `git pull --ff-only` fails, stop. Do not merge, reset or force. Show the person the commits on each side
(`git log origin/master ^HEAD` and `git log HEAD ^origin/master`) and ask which side wins per file, or to merge in Overleaf and
pull again. `overleaf_guard.py status paper paper-overleaf` lists the files that differ between the two folders.

## Related documentation

- `anonymity-and-resubmission.md`
- `source-preflight.md`
