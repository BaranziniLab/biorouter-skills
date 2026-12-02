---
name: hookify
description: Turn project guardrails into real, enforced Biorouter hooks, rules that warn on or block unwanted behavior (destructive shell commands, debug code, edits to sensitive files, finishing without passing tests) and research rules for raw data, git add of data, uploads and protected folders. Use when the user wants to add a guardrail, prevent a behavior, "stop doing X", protect a data folder, or gate an action the agent must clear before proceeding.
license: Apache-2.0
user-invocable: true
metadata:
  version: "1.2.0"
  origin: "adapted"
  credit: "Adapted from hookify plugin (writing-rules skill) by Anthropic (Apache-2.0)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

<!-- Adapted for Biorouter from anthropics/claude-plugins-official/plugins/hookify (Apache License 2.0). -->

# Hookify (enforced guardrails)

This skill captures project guardrails and writes them as real Biorouter **hooks**: shell commands the engine runs on lifecycle events. A `block` rule actually stops the action; a `warn` rule surfaces a notice and lets it through. This is genuine enforcement, not an honor-system note the agent has to remember.

Rules live in `<project>/.biorouter/hooks.yaml`. The agent regenerates that file as the user adds, edits, or removes rules.

## Prerequisite: enable project hooks

Project-level hooks are off by default, so a cloned repo can't run commands on someone's machine without consent. Before the generated file does anything, the user must opt in **once**, globally, in `~/.config/biorouter/config.yaml`:

```yaml
hooks:
  allow_project_hooks: true
```

(or set `BIOROUTER_ALLOW_PROJECT_HOOKS=1`). Until they do, `.biorouter/hooks.yaml` is read but ignored. Always state this when you set up the first rule, and confirm the user wants project hooks enabled.

## Workflow

### 1. Gather candidate rules

Two sources:

- **Explicit instruction**: "warn me when I use `rm -rf`", "don't leave `console.log` in TypeScript", "don't finish until the tests pass." Turn each directly into a rule.
- **Conversation scan**: if the user runs the skill with no specifics, read back over the recent conversation for correction signals: "no, don't do that", "you keep…", "I told you already", places they had to undo your work. Each recurring correction is a candidate rule.

### 2. Confirm with the user

List the candidates. For each, confirm: include it or not, and `warn` (notice, then proceed) or `block` (stop the action). Default to `warn` unless the behavior is genuinely destructive. Write nothing until the user signs off.

### 3. Generate the hooks

Append (or merge) one hook block per confirmed rule into `<project>/.biorouter/hooks.yaml`, using the patterns below. Create the directory and file if missing. Keep each block labelled with a `# --- <rule-name> (<warn|block>) ---` comment so the rules stay legible and removable.

## How rules map to hooks

| Rule kind | Event | Mechanism |
|---|---|---|
| `warn` on a tool input | `PreToolUse` (matcher = tool name) | `command` hook, exit 0, prints `{"systemMessage":"…"}` → a non-blocking yellow notice |
| `block` a shell command | `PreToolUse` matcher `developer__shell` | inspect `.tool_input.command`; if it matches, `echo reason >&2; exit 2` → the call is denied and the reason is fed back to the model |
| `block` a file edit | `PreToolUse` matcher `developer__text_editor` | inspect `.tool_input.path` and `.tool_input.file_path` / `.tool_input.file_text` / `.tool_input.new_str`; block the same way |
| `block` finishing without tests | `Stop` | run the project's test command; `exit 2` with the failure as the reason so the turn can't end red |
| fuzzy / judgment-based rule | any event | a `prompt` hook: an LLM judge returns `{"ok":false,"reason":"…"}` to block |

Two things to know about the matcher and the payload:

- **The matcher matches the tool *name* only** (`developer__shell`, `developer__text_editor`, or a regex / `a|b` alternation), not the command text. So content checks (`rm -rf`, `console.log`, a path) happen *inside* the hook's shell script, which reads the event JSON from stdin.
- **The payload fields** for the built-in Developer tools: shell → `.tool_input.command`; text editor → `.tool_input.command` (`view`/`write`/`str_replace`/`insert`), `.tool_input.path`, `.tool_input.file_text` (on write), `.tool_input.new_str` (on str_replace/insert). Some editing tools name the target `.tool_input.file_path` instead of `.tool_input.path`, so a path rule reads both keys and checks every value it finds.

The generated scripts use `jq` to read those fields. If `jq` isn't available, fall back to `grep`/`sed` on the raw stdin. A hook that errors fails *open* (the action proceeds), so keep the scripts simple and defensive, note in the file that a broken script silently disables its guardrail.

Read `references/engine-facts.md` before you write a rule that has to hold. The short version:

- Only exit status 2 (or a block decision in the JSON) blocks. A timeout, a crash, a signal and any other nonzero status let the call through, and a hooks file that does not parse is ignored whole.
- The matcher sees the tool name only, and the payload is the model's raw arguments. A rule that protects data matches `*` and reads every string in `tool_input`, plus `working_directory`.
- Never write an `updatedInput` rewrite. Hooks run together, the last rewrite wins, and no hook judges another's rewrite.
- A rule in the project file guards against the agent's mistakes. The agent can edit that file, so it does not stop an injected or hostile agent.
- Command hooks are unsandboxed `sh -c`. Turning on `allow_project_hooks` lets every repository you open run its hook file. On a machine that handles protected data, leave it off and put rules in the global `hooks:` block, or ask an administrator for a managed rule.

## hooks.yaml patterns

A complete generated file looks like this. Emit only the blocks for rules the user confirmed.

```yaml
# .biorouter/hooks.yaml: generated by hookify
# Requires hooks.allow_project_hooks: true in ~/.config/biorouter/config.yaml
# Each block below is one guardrail; remove a block to drop the rule.
hooks:
  PreToolUse:
    # --- block-destructive-shell (block) ---
    - matcher: "developer__shell"
      hooks:
        - type: command
          timeout: 15
          command: |
            input=$(cat)
            cmd=$(printf '%s' "$input" | jq -r '.tool_input.command // ""')
            # rm with a recursive flag and a force flag in any spelling or order (-rf, -fr, -r -f, --recursive --force).
            # One line per rm command, so a flag on a later command is not read as this one's.
            segs=$(printf '%s\n' "$cmd" | grep -oE '(^|[;&|(]|[[:space:]])rm[[:space:]][^;&|]*')
            if [ -n "$segs" ] && printf '%s\n' "$segs" | grep -E '[[:space:]](-[A-Za-z]*[rR][A-Za-z]*|--recursive)([[:space:]]|$)' | grep -qE '[[:space:]](-[A-Za-z]*f[A-Za-z]*|--force)([[:space:]]|$)'; then
              echo "Destructive command blocked by hookify (recursive force delete). Verify the path and use a safer approach." >&2
              exit 2
            fi
            if printf '%s' "$cmd" | grep -qE 'dd[[:space:]]+if=|mkfs|chmod[[:space:]]+(-[A-Za-z]+[[:space:]]+)*777|:[[:space:]]*\(\)[[:space:]]*\{|find[[:space:]][^;&|]*(-delete|-exec[[:space:]]+rm)|git[[:space:]]+([^;&|]*[[:space:]])?clean[[:space:]][^;&|]*-[A-Za-z]*f|git[[:space:]]+([^;&|]*[[:space:]])?reset[[:space:]][^;&|]*--hard|git[[:space:]]+([^;&|]*[[:space:]])?push[[:space:]]([^;&|]*[[:space:]])?(-[A-Za-z]*f[A-Za-z]*|--force([[:space:]]|$)|\+[^[:space:]])'; then
              echo "Destructive command blocked by hookify (find -delete, git clean -f, git reset --hard, forced push, dd, mkfs, chmod 777 or a fork bomb). Verify the target and use a safer approach." >&2
              exit 2
            fi

    # --- warn-debug-code (warn) ---
    - matcher: "developer__text_editor"
      hooks:
        - type: command
          timeout: 15
          command: |
            input=$(cat)
            txt=$(printf '%s' "$input" | jq -r '.tool_input.file_text // .tool_input.new_str // ""')
            # Debug leftovers only. A plain print() is normal output in Python and R, so it is not flagged.
            if printf '%s' "$txt" | grep -qE 'console\.log\(|debugger;|breakpoint\(\)|pdb\.set_trace\(\)|(^|[^a-zA-Z_.])browser\(\)'; then
              printf '%s' '{"systemMessage":"Debug code added (console.log, debugger, breakpoint, pdb or browser), remove it before committing."}'
            fi

    # --- block-sensitive-files (block) ---
    - matcher: "developer__text_editor"
      hooks:
        - type: command
          timeout: 15
          command: |
            input=$(cat)
            # Editing tools name the target either path or file_path; check both.
            paths=$(printf '%s' "$input" | jq -r '[.tool_input.path?, .tool_input.file_path?] | .[] | strings')
            hit=$(printf '%s\n' "$paths" | grep -m1 -E '(^|/)\.env($|\.)|/credentials|/secrets|\.pem$|id_rsa')
            if [ -n "$hit" ]; then
              echo "Editing a sensitive file ($hit) is blocked by hookify. Keep credentials out of the repo and confirm the file is gitignored." >&2
              exit 2
            fi

  Stop:
    # --- require-tests-before-finish (block) ---
    - hooks:
        - type: command
          timeout: 300
          command: |
            # Swap in this project's real test command.
            cargo test --quiet >/dev/null 2>&1 || {
              echo "Tests have not passed this session. Run the suite and fix failures before finishing." >&2
              exit 2
            }
```

For a rule that's easier to describe than to pattern-match, use a `prompt` hook instead of a shell script:

```yaml
hooks:
  PreToolUse:
    - matcher: "developer__shell"
      hooks:
        - type: prompt
          prompt: "Block any command that deletes files outside the project directory or rewrites git history (force-push, hard reset, filter-branch)."
```

Notes when generating:

- For a **`Stop` test-gate**, substitute the project's actual command (`npm test`, `pytest`, `cargo test`, `Rscript -e 'testthat::test_dir(...)'`). Stop hooks cap at 5 consecutive blocks per session, so the agent won't get stuck forever; the payload's `stop_hook_active` flag lets a smarter script skip re-runs.
- For a **`warn`**, exit 0 and print the `{"systemMessage":"…"}` JSON only when the rule fires; print nothing otherwise.
- For a **`block`**, write the reason to stderr and `exit 2`. The reason is shown to the user and handed back to the model, so make it actionable.

## Writing rules that work

Adapted from the Anthropic hookify plugin's rule-writing guide (Apache-2.0), reworded for Biorouter hooks.

- **Name each rule for what it does.** Kebab case, starting with a verb: `block-destructive-shell`, `warn-debug-code`, `require-tests-before-finish`. The label comment above each block carries that name and `warn` or `block`.
- **Write the message for the model and the person.** Say what was detected, why it matters and what to do instead, in a sentence or two. Name the rule. Do not echo the command or the file text, which can repeat an identifier into the transcript.
- **Match narrowly.** `log` also matches `login` and `catalog`; `console\.log\(` does not. Escape `.`, `(` and `[`. `rm -rf /tmp` misses every other path, while the recursive-force check in the example above catches the flags whatever the path. Prefer plain, bounded `grep -E` patterns: no nested repeats, no back-references.
- **Quote with care.** Inside a YAML block scalar (`command: |`) write the script exactly as the shell should read it. In a double-quoted YAML string every backslash must be doubled, so prefer a block scalar.
- **Test before you trust it.** Pipe a sample payload into the script with `sh -c` (not your login shell), once where it must block and once where it must pass, and read the exit status. Then try it with `jq` off the path. After any edit, make one call through the engine that the rule must refuse.
- **Keep the list short.** A handful of sharp rules beats a long list of vague ones. Set `enabled`-style switching by deleting or commenting out a block, never by leaving a half-edited one.

## Research rules, and rules that protect data

`references/research-recipes.md` has four opt-in recipes for research work, each tested on invented payloads: `raw-data-read-only` (no writes under the raw-data folder), `block-git-add-of-data` (no `git add` of data folders or forced adds, and a warning on bulk adds), `warn-nonallowlisted-upload` (a warning when data goes to a host that is not on a list) and `protect-data-folder`, the fail-closed rule for a folder that must not be named at all, such as PHI.

A rule that protects data fails closed: if the script cannot judge the call (no `jq`, unreadable input) it exits 2 and the call is refused. Before you offer one, tell the person three things in plain words:

1. The first control is `.biorouterignore` (enforced where every tool call is dispatched, and it resolves `~`, `$VAR`, globs and nested shells) and a private model. The hook is a visible second line over the literal text of the call.
2. A project rule is a guard against mistakes, not against a hostile or injected agent, because the agent can edit `.biorouter/hooks.yaml`. If the rule must hold, an administrator can put it in the managed policy.
3. On a machine that does PHI work, keep `allow_project_hooks` off and use global rules.

## Managing rules

- **List**: read `.biorouter/hooks.yaml` and summarize each labelled block.
- **Disable**: with the user's OK, delete the rule's block (or comment it out).
- **Edit**: change the matcher, the pattern inside the script, the message, or warn↔block.

Keep the file short and the rules specific. A handful of sharp guardrails beats a long list of vague ones.

## When a hook can't express the rule

Hooks act on tool calls and lifecycle events, matched by tool name + a script over the input. They can't read intent that never shows up as a tool call, and they don't fire inside another extension's internal steps. For a rule like that, a cross-turn judgment, a semantic "don't change the paper's argument", fall back to a plain-language note the agent honors each turn (a short `<project>/.biorouter/guardrails.md` line), and tell the user it's a convention, not an enforced gate. This is now the exception; prefer a real hook whenever the rule can be pinned to a tool or the end of a turn. For enforcement that must hold regardless of the agent, build it into a `.brxt` extension or a workflow validation step, see the **develop-biorouter-extension** skill.
