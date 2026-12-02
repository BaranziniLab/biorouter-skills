# Collecting work that subagents did in their own copies

Use this when the branch you are finishing includes work a subagent did in a separate worktree or copy of the project. The person approves every merge and every push. This page is about checking the delegated work before you bring it back.

## The brief you gave the worker

A good brief is what makes the work checkable later. It names:

- the goal in a few lines, and what is out of scope;
- the folder the worker may change and the branch it works on;
- a heading called `Checks` with one command per line, the commands you will run when it comes back;
- what to do when blocked: stop and report, never work around a refusal;
- the report format: what changed, what ran, what did not.

The worker is a Biorouter subagent. It commits on its own branch with explicit paths, never merges, rebases or pushes, and never touches files outside its folder.

## Collect, in this order

1. **Is it finished?** Read the worker's report. A worker that stopped without finishing is resumed or its work is discarded, not merged as if it were done.
2. **Does the branch have commits, and is its tree clean?** Uncommitted leftovers are either part of the work or noise, so decide which before you go on.
3. **Did anything change outside the worker's folder?** Compare the source checkout with a note of its state taken when the worker started. A change to a file the worker's branch also touches is a failure. A change to anything else may be another person's or another session's work, so name the files and do not guess.
4. **Read the diff before you run anything.** The checks in the brief run the worker's code. Review the diff first, then run the checks yourself, in the worker's copy, with the timeout you would give any test run. A worktree is not a sandbox: it shares the repository's configuration and hooks. Take a snapshot ref, and compare the hooks and configuration files with the original before you run its code.
5. **Run each `Checks` command yourself.** Show each result to the person and record it. A changed check stops the run. Do not trust the worker's own account of its results.
6. **Retry a failed check once.** If it then passes, report it as FLAKY and say so, not as a clean pass. A flake counts as a failure until the cause is found.
7. **Report the verdict** with warnings listed, the branch name and what you checked, then stop. Merge is the person's call.

## Cleanup

Remove a worker's copy only after its branch is merged, the worker has stopped and the copy has no uncommitted changes. List ignored files before you remove anything, and never prune automatically. Keep worker logs in the project's ignored workspace folder, and read them before you paste any of it into an issue or message, because a log can hold paths, names or data.

## Source

The collect checklist and the brief skeleton are adapted from the handoff skill of glebis/claude-skills (MIT, Copyright (c) 2025-2026 Gleb Kalinin), without its script and without its terminal-multiplexer steps. See `LICENSE-UPSTREAM`.
