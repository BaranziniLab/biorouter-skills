# Research recipes

Four opt-in guardrails for work on research data, plus the rules that keep them honest. Each block below is one hook group for `.biorouter/hooks.yaml` (or the global `hooks:` block). Add only the ones the person confirms, and edit the marked lines first.

These are second lines. They stop mistakes: a stray `git add`, a write into raw data, an upload to the wrong host, a command that names a protected folder. They do not stop an injected or hostile agent, because the agent can edit the rules file. For data that must stay protected, add the folder to `.biorouterignore` first, use a private model, and ask an administrator to put the rule in the managed policy. `engine-facts.md` has the reasons and the engine limits.

Rules that protect data fail closed: when the script cannot judge a call (no `jq`, unreadable input, malformed JSON) it exits 2 and the call is refused, and the refusal says which rule fired. All scripts are POSIX `sh` for macOS and Linux, read stdin once, quote every use, and never log or send it. Patterns are plain, bounded `grep -E` expressions.

Edit the list at the top of each script. Folder names are lower case, written relative to the project root, and use only letters, digits, `_`, `-`, `.` and `/`, because they go into a regular expression.

## 1. raw-data-read-only (block)

Refuses edits, moves, deletes and redirects that target the raw-data folder. It also refuses `cp`, `rsync` and `install` that name the folder, even when only reading from it. Copy out from a terminal you run yourself. For a hard guarantee, remove write permission from the folder as well (`chmod -R a-w data/raw`).

```yaml
hooks:
  PreToolUse:
    # --- raw-data-read-only (block) ---
    - matcher: "developer__shell|developer__text_editor"
      hooks:
        - type: command
          timeout: 15
          command: |
            fail() { echo "raw-data-read-only: $1" >&2; exit 2; }
            RAW='data/raw'
            input=$(cat) || fail "could not read the call"
            command -v jq >/dev/null 2>&1 || fail "jq is missing, so this call cannot be judged"
            printf '%s' "$input" | jq -e . >/dev/null 2>&1 || fail "the call is not readable JSON"
            tool=$(printf '%s' "$input" | jq -r '.tool_name // ""') || fail "the call is not readable JSON"
            sub=$(printf '%s' "$input" | jq -r '.tool_input.command // ""') || fail "the call is not readable JSON"
            sub=$(printf '%s' "$sub" | tr 'A-Z' 'a-z')
            paths=$(printf '%s' "$input" | jq -r '[.tool_input.path?, .tool_input.file_path?, .tool_input.working_directory?] | .[] | strings') || fail "the call is not readable JSON"
            paths=$(printf '%s\n' "$paths" | tr 'A-Z' 'a-z' | sed -e 's#//*#/#g' -e 's#/\./#/#g')
            names_raw="(^|[^a-z0-9_.-])$RAW(/|[^a-z0-9_.-]|\$)"
            if [ "$tool" = "developer__text_editor" ]; then
              if [ "$sub" != "view" ] && printf '%s\n' "$paths" | grep -qE "$names_raw"; then
                fail "this folder is read only; the edit was refused"
              fi
            else
              in_raw=0
              if printf '%s\n' "$paths" | grep -qE "$names_raw"; then in_raw=1; fi
              if printf '%s\n' "$sub" | grep -qE "$names_raw"; then in_raw=1; fi
              verbs='(^|[^a-z])(rm|mv|cp|tee|truncate|dd|rsync|chmod|chown|ln|install|shred)([^a-z]|$)|sed[[:space:]]+-[a-z]*i|perl[[:space:]]+-[a-z]*i'
              if [ "$in_raw" = 1 ] && printf '%s\n' "$sub" | grep -qE "$verbs"; then
                fail "this folder is read only; the command was refused"
              fi
              if printf '%s\n' "$sub" | grep -qE ">>?[[:space:]]*[^[:space:];&|]*$RAW"; then
                fail "this folder is read only; the redirect was refused"
              fi
              if [ "$in_raw" = 1 ] && printf '%s\n' "$paths" | grep -qE "$names_raw" && printf '%s\n' "$sub" | grep -qE '>[^&]'; then
                fail "this folder is read only; the redirect was refused"
              fi
            fi
```

## 2. block-git-add-of-data (block, with a warning for bulk adds)

Refuses `git add` that names a protected folder or forces an ignored file (`-f`, `--force`), and warns on `git add -A`, `--all`, `.` and `-u`, which stage whatever is in the tree. Stage named files after `git status`.

```yaml
hooks:
  PreToolUse:
    # --- block-git-add-of-data (block) ---
    - matcher: "developer__shell"
      hooks:
        - type: command
          timeout: 15
          command: |
            fail() { echo "block-git-add-of-data: $1" >&2; exit 2; }
            PROTECTED='data/raw|data/phi|data/private|data/restricted|raw_data|phi|pii|patients|participants'
            input=$(cat) || fail "could not read the call"
            command -v jq >/dev/null 2>&1 || fail "jq is missing, so this call cannot be judged"
            printf '%s' "$input" | jq -e . >/dev/null 2>&1 || fail "the call is not readable JSON"
            cmd=$(printf '%s' "$input" | jq -r '.tool_input.command // ""') || fail "the call is not readable JSON"
            cmd=$(printf '%s' "$cmd" | tr 'A-Z' 'a-z')
            adds=$(printf '%s\n' "$cmd" | grep -oE '(^|[;&|(]|[[:space:]])git[[:space:]]+([^;&|]*[[:space:]])?add([[:space:]][^;&|]*)?')
            [ -n "$adds" ] || exit 0
            if printf '%s\n' "$adds" | grep -qE "(^|[^a-z0-9_.-])($PROTECTED)(/|[^a-z0-9_.-]|\$)"; then
              fail "git add names a protected data folder"
            fi
            if printf '%s\n' "$adds" | grep -qE '[[:space:]](-[a-z]*f[a-z]*|--force)([[:space:]]|$)'; then
              fail "git add --force would stage a file the repository ignores"
            fi
            if printf '%s\n' "$adds" | grep -qE '[[:space:]](-a|--all|-u|--update|\.|\*)([[:space:]]|$)'; then
              printf '%s' '{"systemMessage":"git add of the whole tree: stage named files after git status so no data file goes in."}'
            fi
```

## 3. warn-nonallowlisted-upload (warn)

Warns when a shell command sends data to a host that is not on the list, or to a host the script cannot read. It covers `curl` and `wget` uploads, `scp`, `rsync` to a remote, `rclone`, `aws s3`, `gsutil`, `gh gist` and `sftp`. It only warns, because a destination can be hidden behind a variable or a config file.

```yaml
hooks:
  PreToolUse:
    # --- warn-nonallowlisted-upload (warn) ---
    - matcher: "developer__shell"
      hooks:
        - type: command
          timeout: 15
          command: |
            ALLOW='github.com|githubusercontent.com|pypi.org|cran.r-project.org|bioconductor.org|huggingface.co'
            input=$(cat) || exit 0
            command -v jq >/dev/null 2>&1 || exit 0
            cmd=$(printf '%s' "$input" | jq -r '.tool_input.command // ""') || exit 0
            sends='curl[^;&|]*[[:space:]](-d|--data[a-z-]*|--json|-F|--form|-T|--upload-file|-X[[:space:]]*(POST|PUT|PATCH))([[:space:]=]|$)|(^|[;&|[:space:]])(scp|sftp|rclone|gsutil)[[:space:]]|rsync[^;&|]*[[:space:]][^[:space:]/@]+@?[^[:space:]/]*:|aws[[:space:]]+s3[[:space:]]+(cp|mv|sync)|gh[[:space:]]+gist[[:space:]]+create|wget[^;&|]*--(post-|body-)'
            printf '%s\n' "$cmd" | grep -qE "$sends" || exit 0
            lc=$(printf '%s' "$cmd" | tr 'A-Z' 'a-z')
            hosts=$(printf '%s\n' "$lc" | grep -oE '[a-z][a-z0-9+.-]*://[^/[:space:]"'"'"']+|[a-z0-9._-]+@[a-z0-9.-]+:' | sed -E 's#^[a-z0-9+.-]+://##; s#^[^@]*@##; s#:$##; s#:[0-9]+$##')
            bad=""
            if [ -z "$hosts" ]; then bad="a destination that could not be read"; fi
            for h in $hosts; do
              ok=0
              for a in $(printf '%s' "$ALLOW" | tr '|' ' '); do
                case "$h" in "$a"|*."$a") ok=1 ;; esac
              done
              if [ "$ok" = 0 ]; then bad="$(printf '%s' "$h" | tr -cd 'a-z0-9.-')"; fi
            done
            if [ -n "$bad" ]; then
              printf '{"systemMessage":"Upload to %s, which is not on the allowed list. Confirm the data may leave this machine."}' "$bad"
            fi
```

## 4. protect-data-folder (block, fails closed)

The fail-closed rule for a folder that must not be read or named at all, such as a PHI folder. It matches every tool (`*`) and looks at every string in `tool_input` plus `cwd`, including text being written, so writing a script that names the folder and running it later is caught too. It refuses:

- any string that names the folder, matched case-insensitively and on a path boundary, after collapsing `//` and `/./`;
- any call whose `cwd` or `working_directory` is inside the folder;
- when `working_directory` is the folder's parent or another ancestor below the project root, a shell command that names the folder's remainder, uses `..`, a glob, `$`, `~` or a backtick, runs an interpreter with inline code (`python -c`, `node -e`, `perl -e`, `Rscript -e`), pipes into a shell, or uses `eval`, `source`, `pushd` or `rg`.

This list is a heuristic and not a path resolver: `.biorouterignore` does the resolving. Without `jq`, or on a call it cannot parse, it refuses.

```yaml
hooks:
  PreToolUse:
    # --- protect-data-folder (block) ---
    - matcher: "*"
      hooks:
        - type: command
          timeout: 15
          command: |
            fail() { echo "protect-data-folder: $1" >&2; exit 2; }
            FOLDER='data/phi'
            input=$(cat) || fail "could not read the call"
            command -v jq >/dev/null 2>&1 || fail "jq is missing, so this call cannot be judged"
            printf '%s' "$input" | jq -e . >/dev/null 2>&1 || fail "the call is not readable JSON"
            flat=$(printf '%s' "$input" | jq -r '[.cwd?, (.tool_input? | .. | strings)] | .[] | select(type == "string")') || fail "the call is not readable JSON"
            norm=$(printf '%s\n' "$flat" | tr 'A-Z' 'a-z' | sed -e 's#//*#/#g' -e 's#/\./#/#g' -e 's#/\./#/#g')
            if printf '%s\n' "$norm" | grep -qE "(^|[^a-z0-9_.-])$FOLDER(/|[^a-z0-9_.-]|\$)"; then
              fail "this call names a protected data folder; use the approved workflow for that data"
            fi
            cwd=$(printf '%s' "$input" | jq -r '.cwd // ""') || fail "the call is not readable JSON"
            cwd=$(printf '%s' "$cwd" | tr 'A-Z' 'a-z' | sed -e 's#//*#/#g' -e 's#/$##')
            wd=$(printf '%s' "$input" | jq -r '.tool_input.working_directory? // ""') || fail "the call is not readable JSON"
            wd=$(printf '%s' "$wd" | tr 'A-Z' 'a-z' | sed -e 's#//*#/#g' -e 's#/$##')
            case "$wd" in
              "") wd_abs="$cwd" ;;
              /*) wd_abs="$wd" ;;
              *) wd_abs="$cwd/$wd" ;;
            esac
            wd_abs=$(printf '%s' "$wd_abs" | sed -e 's#//*#/#g' -e 's#/\./#/#g' -e 's#/$##')
            abs="$cwd/$FOLDER"
            if [ "$wd_abs" != "$cwd" ]; then
              case "$abs/" in
                "$wd_abs"/*)
                  rest=${abs#"$wd_abs"/}
                  cmd=$(printf '%s' "$input" | jq -r '.tool_input.command? // ""') || fail "the call is not readable JSON"
                  cmd=$(printf '%s' "$cmd" | tr 'A-Z' 'a-z')
                  if printf '%s\n' "$cmd" | grep -qE "(^|[^a-z0-9_.-])$rest(/|[^a-z0-9_.-]|\$)|\.\.|[*?]|[\$~\`]|(python3?|node|perl|rscript|ruby)[[:space:]]+-[ce]|[|][[:space:]]*(ba|z)?sh|(^|[;&|[:space:]])(eval|source|pushd|rg)([[:space:]]|\$)"; then
                    fail "this shell command runs close to a protected data folder in a form that cannot be checked"
                  fi
                  ;;
              esac
            fi
```

## Testing the recipes

`tests/test_recipes.py` in this skill runs each script above through `sh -c` on invented payloads: the call that must be refused, the call that must pass, a missing `jq`, malformed JSON and the aliased `file_path` key. Run it with `python3 -I -m unittest discover -s tests` from the skill folder. After any edit to a rule, make one call through the engine that the rule must refuse, because a malformed hooks file drops every rule without a message.
