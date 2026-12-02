# Incident response

Use this when a credential, patient data, person-level data or other restricted material was committed, pushed, attached to an issue or pull request, or shared in a package. Work through it in order. Every step that changes a shared system (rotation, a force-push, a message to GitHub or collaborators) needs the person's yes.

Throughout: never print, paste or copy the sensitive value, and do not open data files to see what is in them.

## 0. Stop

- Stop committing and pushing to the repository. Pause scheduled jobs and CI that push or publish from it.
- Do not delete the repository or its remote, and do not make a "fixing" commit that deletes the file. A new commit does not remove the old one, and deleting the evidence makes the cleanup harder.
- Do not make the repository private as the only response. It limits new readers; it does not undo the exposure.
- Note the time. The exposure window runs from the first push of the file to the moment it is out of every clone, fork and cache.

## 1. Classify

Write down, without values:

- What it is: a credential, PHI, other personal data, restricted or unpublished data, or a mix.
- Where: the files and the commits (hashes), the branches, tags, pull requests, issues, releases and packages that carry it.
- How far it went: a local commit only, a private remote, a public remote, forks, a release asset, a shared package.
- Who could have seen it, and for how long.

`python3 -I scripts/check_secrets.py --history <project root>` lists credential findings in credential-style files (add `--include-source` to read other files for known token shapes) by file, line and commit. It does not find PHI or person-level data.

## 2. A credential: rotate before anything else

1. Revoke or rotate the credential at the provider (the cloud console, the token page, the database administrator). Create a new one, put it in the secret store, and update what uses it.
2. Read the provider's access log for the exposure window. If it was used by someone else, say so in the incident note and tell whoever owns the account.
3. Rotate every credential that sat in the same file or the same notebook output, and anything an agent could have read.
4. Only then clean the history (step 4). Cleaning first leaves a working secret in every clone.

Short-lived or already-revoked test keys still get noted and removed, but they do not need the whole procedure.

## 3. PHI or person-level data: the privacy office first

- Tell your institution's privacy office right away, in the way its policy says (for UCSF, its privacy office and its incident reporting route). Give them the facts from step 1. The privacy office decides whether it counts as a breach, who must be told, and whether the study's review board needs notice. Do not decide that yourself, and do not wait to be sure.
- Do not copy, mirror or move the data to investigate it. Ask the privacy office before making any evidence copy.
- Do not paste any row, identifier or file content into chat, an issue, a PR or an email.
- A study under an IRB protocol or a data-use agreement may have its own reporting clock. Check it, and tell the study's principal investigator.
- Then continue with step 4 so the data leaves the repository, in the order the privacy office agrees.

## 4. Clean the history

Work in a fresh clone, never in the working copy people use. `git filter-repo` is a separate tool (not part of git). Read its licence, and install it yourself or ask the person; it is the method GitHub's own guidance recommends over `git filter-branch`.

```bash
git clone <remote-url> cleanup && cd cleanup
# Remove a file or folder from every commit:
git filter-repo --invert-paths --path path/to/file --path path/to/folder/
# Or replace a literal value in every file, using a file of replacements kept OUTSIDE the clone:
git filter-repo --replace-text /private/folder/replacements.txt
```

- A replacements file has one rule per line, `literal==>REMOVED`. It contains the value, so keep it outside any repository, readable only by you, and delete it when done. Do not write the value anywhere else.
- `filter-repo` removes the `origin` remote on purpose. Add it back only when the person is ready to push.
- Then check the clone: `python3 -I scripts/check_secrets.py --history --include-source .` (without `--include-source`, `--history` reads only credential-style files such as `.env`, key files and notebooks, so a value removed from an ordinary source file is not checked, and even with it only known token shapes are found, not a password under an ordinary name). For a value of another shape, also run `git log --all -S'<value>' --oneline` with the value held outside the repository (the command prints commits, not content, but keep the value out of your shell history), and expect no output. and look for the removed paths with `git log --all --oneline -- <path>`, which prints commits, not content. For data folders, also confirm that no file of that name or type remains anywhere in history.
- Tags and branches are rewritten too. Check that all of them still make sense.

## 5. Coordinated force-push

A rewritten history replaces the old one, so everyone has to move together.

1. Tell everyone who has a clone, fork or open branch (collaborators, CI owners, anyone with a pull request open). Agree a time. Tell them to stop pushing, and afterwards to **re-clone**, not to pull or merge, because merging the old history puts the secret straight back.
2. If branch protection blocks force-pushes, the repository owner lifts it for the push and restores it after.
3. Run `git fetch origin` in the cleaned clone first. `filter-repo` removed the remote and its tracking refs, so without a fetch `--force-with-lease` has nothing to compare and rejects every ref as stale; do not answer that by switching to plain `--force`. The fetch also shows whether the remote moved since you cloned.
4. The person (or you, with their explicit yes naming the remote and every branch and tag) pushes the cleaned history: `git push --force-with-lease --all origin` and `git push --force --tags origin`. `--force-with-lease` refuses if the remote moved after that fetch.
5. Update open pull requests and releases that pointed at old commits, and rebuild any package or release asset that carried the file.
6. Everyone re-clones and deletes the old clone. Local branches built on the old history must be rebased onto the new one, with the sensitive file removed first.

## 6. Ask the host to purge what you cannot

A force-push removes the commits from branches, not from everywhere:

- GitHub keeps old commits reachable through pull request refs, cached views of commit URLs and forks. Ask GitHub Support to remove cached views and orphaned commits, giving the repository, the commit hashes and a request to run garbage collection. GitHub's page on removing sensitive data from a repository describes the steps and what Support needs.
- Forks hold their own copy. Ask each fork owner to delete or rewrite it. If you do not control a fork, say so in the incident note.
- If the repository was ever public, treat the material as copied by someone and keep the rotation, the privacy office's decision and the notes as the real response.
- Package registries, releases, CI logs and artifacts, issue and PR attachments and chat messages may hold copies too. Check each and remove or replace what you can.

## 7. Close the incident

- Re-run `check_secrets.py --history --include-source` on the cleaned remote (a fresh clone) and confirm the removed paths are gone.
- Confirm the rotation is done and the new credential is in use.
- Write the record, without values: what, when found, which commits and files by name, which remotes and forks, who was told and when, what was rotated or removed, what GitHub Support did, and the date it was closed. Keep it where the privacy office or the lab keeps such records.
- Close the gap that let it in: ignore rules, the pre-commit screen, host push protection, a notebook output filter, a `.biorouterignore` entry, a hookify rule (see `prevention.md`).
- Say what this response did not cover. For example, copies you cannot reach.
