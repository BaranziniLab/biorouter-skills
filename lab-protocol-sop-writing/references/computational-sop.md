# Computational and pipeline SOPs

A computational SOP uses the same twelve sections as a bench one (`sop-skeleton.md`) with these substitutions.

| Bench section | Computational form |
| --- | --- |
| Materials | Inputs and outputs: each file or table with its path placeholder, format, size order, checksum when known, and the sensitivity of its contents |
| Equipment | Environment: operating system, hardware needs, language and package versions, container or environment file, and where it runs |
| Procedure | Numbered commands, each with its working directory, the expected output and a check |
| QC | Row counts, hashes, summary statistics, known-answer test, comparison with a previous run |
| Data recording | Run log: date, operator, commit or version, parameters, input checksums, output names |

## Content rules

1. **No secrets.** Never write a password, token, API key, access key, connection string with a secret, private key or the contents of a file that holds one. Name the environment variable or the secret store entry instead (`export DB_PASSWORD` is read from the person's store; the SOP says "set DB_PASSWORD from the lab's secret store").
2. **No identifiable paths.** A path that points at identifiable data is a placeholder (`<DATA_DIR>/study_codes/`). Do not copy a real path from shell history or a notebook.
3. **Pin everything.** Installs name exact versions (and hashes where the tool supports them); `latest`, a floating branch and an unpinned package are not acceptable in an SOP. Downloaded reference files carry a checksum.
4. **No pipe to a shell.** Do not write `curl ... | sh`, `wget ... | bash`, or an unpinned `npx` or `pip install` as a step. If the source's instructions do this, record it as "source instruction, unverified: download, check and pin first" and stop there.
5. **Flag destructive and shared-system commands.** Commands that delete, overwrite, truncate, change permissions, or write to a shared database or bucket are marked `[CAUTION: destructive]` with what they affect and the way to undo them or `[NEEDS INPUT: backup]`.
6. **Commands taken from a source are unverified.** Mark them "from source, not tested by the author of this SOP" until the person runs and confirms them. The skill never runs the SOP.
7. **Randomness and time.** Seeds, time zones and locale are written down where they change results.
8. **Resources.** State memory, disk and time orders of magnitude only if the person supplies them; otherwise `[NEEDS INPUT]`.

## Check before handing over

Run the linter: it flags credential-like strings, unpinned installs, pipe-to-shell patterns and destructive commands. A clean result means those patterns were not found; it does not make the SOP safe.
