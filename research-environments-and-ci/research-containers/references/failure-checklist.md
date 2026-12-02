# Failure checklist for research containers

Run this list against any Dockerfile, Apptainer definition, dev container or `docker run` line, one at a time. Each item is a way research containers have failed in practice. `scripts/dockerfile_audit.py` checks the ones that can be read from a file and marks them with its rule number.

## Image

1. **Mutable base.** `latest`, no tag, or a tag from a personal namespace with no digest. Pin tag and digest and record the publisher. (A1)
2. **Unpinned packages.** `pip install <name>` with no version, a requirements file with loose lines, `apt-get install` of an unversioned package where results depend on it, third-party wheel indexes added with `--extra-index-url`. Install from the lockfile. (A2)
3. **Inconsistent GPU stack.** The comment says one CUDA version, the base image another, the wheel index a third. State one version and make the three agree. (manual)
4. **Remote code piped into a shell.** `curl ... | sh`, `wget -O- ... | bash`. Download, verify a checksum, then run. (A3)
5. **`ADD` of a URL or an archive you did not inspect.** Use `COPY` and a checksum. (A4)
6. **Secrets in the image.** `ENV TOKEN=...`, `ARG PASSWORD`, a `.env` copied in, a token inside a clone URL. Use a build secret mount; keep tokens out of command lines and `.git/config`. (A5)
7. **Data in the image.** Patient rows, raw data or results copied in. Mount data at run time. (manual, `.dockerignore` A9)
8. **A server or remote desktop you did not need.** `sudo`, SSH, VNC, a command server on a port. Remove it or justify it. (A6)

## Run

9. **Root.** No `USER`, or `--user root`. Run as a numeric non-root user. Never `--userns=host` with a writable bind mount. (A7)
10. **Wide mounts.** The home folder, `/`, the Docker socket, the whole data folder read-write. Mount only the project folder, read-only where possible. (manual)
11. **Published control port.** `-p 8000:8000` on a sandbox. Publish nothing, or bind to `127.0.0.1` and authenticate. Docker's published ports bypass host firewalls such as `ufw`. (A8)
12. **Restart policy on a sandbox.** `--restart unless-stopped` or `always` brings it back after a reboot. Leave it off unless asked. (A8)
13. **Privileged.** `--privileged`, extra capabilities, `--pid=host`, `--net=host`. (A8)
14. **Shell strings.** Commands built from paths or names and run through a shell. Pass argument lists. (manual)
15. **No limits.** A command with no timeout, an unbounded log, no memory limit. Set a timeout, an output cap and resource limits. (manual)
16. **No stop.** Nothing ever stops the container. The job ends it, and a cleanup step removes it. (manual)

## Validation and CI

17. **No smoke test.** Build the image, then run the analysis's smallest case and compare with a known answer. (manual)
18. **No scan.** Scan the image and keep the report. (manual)
19. **Build not from a lockfile in CI.** CI builds the image from the committed lockfile on a clean machine, scans it, and runs the smoke test. See `research-ci`. (manual)
20. **The image digest is not recorded.** Without it, a result cannot say which image made it. (manual)

## Reporting

Report each finding as: rule number or "manual", file and line, what is wrong, the exact fix. Say which items were not checked.
