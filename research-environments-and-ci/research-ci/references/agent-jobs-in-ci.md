# AI agent jobs in CI

An agent job reads text that strangers can write (issues, pull request descriptions, comments, file contents) and acts with the job's token. Treat it as the riskiest job in the repository.

Everything here is written from ideas in public agent-CI examples and from a security review of them; none of their text or scripts is reused, and none of those examples should be copied as a pattern.

## Privacy first

A CI job that calls a hosted model sends repository content to that model. It runs outside any local privacy control. Never run an agent job on a repository, issue tracker or artifact that holds patient data, private knowledge-base exports, credentials or unpublished data, unless the model endpoint is your institution's and is covered by an agreement. If in doubt, do not add the job.

## What is a boundary and what is not

- **Boundaries:** the token's scopes, the network the job can reach, and which files and secrets the job can see.
- **Mistake reducers, not boundaries:** a permission classifier or an allowed-tools list, a wrapper script that validates arguments, a prompt that says "do not do X". An agent that is steered by hostile text can use any command that its own checks let through, including reading the token from its environment.

So: give the job the narrowest token (read-only repository access unless it must comment), hold the token in a wrapper or a broker rather than in the agent's environment, and assume the agent's output is untrusted.

## Controls to build into the job

1. **Pin everything.** Every action by SHA, the agent action included; the agent's model named exactly, and a check that fails on an unknown model instead of assuming it is current.
2. **No expressions in agent arguments.** A `${{ ... }}` inside an arguments input can append flags at run time (for example a later permission-mode flag that wins). Write the arguments as literal text. `scripts/workflow_audit.py` flags this (W10).
3. **Narrow tool grants.** List the commands the agent may run, by prefix, and nothing broad. Review the list when it changes, because a broad shell grant defeats every other control.
4. **Outward writes are templates.** A comment or label comes from a fixed template with validated values, never free text from the agent. Label changes come from a per-event allow list written in code, not in the prompt. Nothing closes or deletes anything automatically.
5. **Wrappers.** If you write a wrapper around `gh`: build the search query yourself and quote the agent's words; allow a fixed set of qualifiers; refuse extra arguments; validate flag values; use `--` before user-supplied values in `grep` and similar tools; take the repository from one validated environment value in every script; refuse a record that names itself as its own duplicate.
6. **Egress.** Start from no network and add named hosts. Remember that an allow list of shared hosts (a model API, a code host, a package index, telemetry) limits destinations, not accounts: an attacker's own key or token works on the same host. For sensitive work use a proxy that allows host and path, injects your credentials and refuses requests carrying others. Drop telemetry hosts. Fail closed: default-deny before anything else, for IPv4 and IPv6, and refuse to start the agent unless a self-test of the rules passed (see `research-containers`, `container-security.md`).
7. **The sandbox definition is not writable by the agent.** If the agent can edit the workflow, the container definition or the firewall script, it can change the next run.
8. **A drift check in CI.** A check that fails a pull request which weakens the controls above is worth more than the controls on the day they were written. Run it from the base branch's copy of the script (`python3 -I`), and read the pull request's files as data; never check out pull request code under `pull_request_target` to run it. Keep the exemption table under code owners. The check should:
   - verify SHA pinning, workflow and job permissions, and untrusted triggers;
   - refuse `${{` inside agent-argument inputs;
   - resolve reusable workflows and nested actions, or fail on any it cannot resolve (a job hidden behind one is invisible otherwise);
   - check tool grants;
   - validate every allow-list entry as a fully qualified host name (no `*`, no IP range, no parent domain);
   - fail on an unknown model name.
9. **Settings files in the checkout.** Check whether the agent action loads project settings from the repository, because a pull request could change them.

## Do not copy

- A firewall script that flushes the rules before setting default-deny and exits on the first failed lookup or download leaves the container open on any error.
- A job that exports a write token into the agent's environment, accepts any user's comment as a trigger, and runs on a mutable `@v1` tag.
- A wrapper whose rules exist only in prose.

## Verdict for a reviewer

State the job's token scope, its network, what text strangers can put in front of the agent, whether any of it can reach a hosted model, and which of the controls above are missing. A job with unpinned actions, an unscoped token and open egress is not ready, whatever the prompt says.
