# Hook engine facts and limits

What a hook can and cannot do in Biorouter, read from the hooks code on Biorouter main (`crates/biorouter/src/hooks/`, commit eb04c3044, read 2026-12-01). Check these again against the installed version before you rely on one for protected data.

## What blocks and what fails open

- Only four events honour a block: `PreToolUse`, `PermissionRequest`, `UserPromptSubmit` and `Stop`. A block on any other event is ignored.
- A command hook blocks only by exiting with status 2 (the stderr text becomes the reason) or by printing a block or deny decision as JSON. Every other outcome fails open and the action goes ahead: a nonzero status other than 2, a signal, a timeout (60 seconds unless the hook sets `timeout`), a command that cannot start, and a script that crashes.
- A project `.biorouter/hooks.yaml` that does not parse is ignored as a whole file, so one bad indent silently removes every rule in it.
- A `matcher` that is not a valid regex never matches. An `input_matcher` whose field is missing never matches. A prompt (judge) hook that cannot run does not block.
- On Windows a command hook runs under `cmd.exe`, so the `sh` scripts in these recipes are for macOS and Linux only.
- Stop hooks stop blocking after 5 in a row in one session, and PostToolUse blocks after 3.

## What the hook sees

- The hook gets one JSON document on stdin: `session_id`, `cwd`, `hook_event_name`, and for tool events `tool_name` and `tool_input`. The hook also runs with `cwd` as its working folder.
- `tool_input` is the model's raw arguments, not a parsed or resolved form. `developer__shell` takes `command` and an optional `working_directory`, so `cat notes.csv` run in a protected folder names nothing. `developer__text_editor` takes `path`, and accepts `file_path` as an alias, plus `command`, `file_text`, `new_str` and `old_str`.
- The matcher compares the tool name only: exact, or an anchored regex such as `a|b`, or `*` for everything. Other built-in tools that take paths (the analyzer, the image processor, the PDF, Word and Excel tools) and every extension tool are different names, so a protected-data rule matches `*` and reads every string in `tool_input`.
- The Rust regex engine behind `matcher` and `input_matcher` runs in linear time, so a bad pattern there cannot hang the agent. The `grep -E` patterns inside a command hook run in the system's `grep`, so keep them simple: no nested repeats such as `(a+)+`, no back-references, and test a pattern against a long line before you ship it.

## Rewrites

- A hook may return `updatedInput` on `PreToolUse`. Hooks run at the same time on the same input, and the last one to return a rewrite wins, in the order managed, global, project, session. The rewritten call is checked again by every inspector except the hook inspector, so no hook judges another hook's rewrite.
- Hookify never writes a rewrite, and a protected-data rule must not be placed beside a project hook that does. A block rule judges the call as the model wrote it.

## Who can change the rules

- `.biorouter/hooks.yaml` is an ordinary file in the project, so an agent with a shell or an editor can change or delete it. It is read again whenever its modification time changes. A project rule guards against the agent's mistakes. It does not stop an injected or hostile agent.
- Project hooks run only when `hooks.allow_project_hooks` is true. A command hook is an unsandboxed `sh -c` with the person's environment (minus the daemon's own secrets), and its stdin carries the tool input and, on Stop, a tail of the transcript. Turning project hooks on lets every repository you open run its hook file. On a machine that handles protected data, keep it off and put rules in the global `hooks:` block of `config.yaml`.
- For a rule that must hold, an administrator can put it in the managed policy. Managed hooks always run, run before user and project hooks, and cannot be disabled by the person. The policy can also force `allow_project_hooks: false`. The managed policy file must be owned by root and sit in a folder only root can write, because a file owned by the current user is trusted too, and an agent running as that user can rewrite it. A policy that cannot be read or trusted is inert, so check after deploying that it loaded.
- The first control for protected data is not a hook. Put the folder in `.biorouterignore`, which is enforced where every tool call is dispatched and resolves `~`, `$VAR`, globs, `cd` and nested shells, and use a private model. A hook is a second line over the literal text.

## Writing a hook script

- Read stdin once into a variable, then use `printf '%s'` for every use of it. Never `eval`, never leave payload text unquoted, never log stdin, never use the network.
- Keep it to string checks. Do not call `realpath`, `stat` or anything that touches a slow disk, because a timeout fails open.
- Do not use `set -e`. POSIX `sh` has no `ERR` trap, so give each `$(...)` assignment an explicit `|| { echo "reason" >&2; exit 2; }` when the rule must fail closed.
- Name the rule in the refusal reason. Do not echo the command or file text, which can repeat an identifier into the transcript.
- Test the script the way the engine runs it: `sh -c`, not your login shell, with a payload on stdin and once with `jq` removed from `PATH`. Then make one call through the engine that the rule must refuse, because a malformed file drops every rule without a message.
