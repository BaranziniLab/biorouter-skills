# Container security for research images

Two jobs: make the image itself trustworthy (what is in it), and make the run safe (what it can touch).

## The image

1. **Scan** before sharing: `trivy image --severity HIGH,CRITICAL --exit-code 1 <image>` or `grype <image> --fail-on high`. A scan finds known issues in installed packages; it says nothing about a package version published hours ago.
2. **Triage** each finding: fix by updating the base image or the package; or suppress with a written reason, the date and who accepted it. A suppression file with no reasons is a deleted finding.
3. **Re-scan** after the fix and keep the report with the image digest.
4. **SBOM**: `syft <image> -o spdx-json > sbom.spdx.json`. Store it beside the image, because a later vulnerability announcement is answered from it.
5. **Sign** images you publish for others: `cosign sign <registry>/<name>@sha256:<digest>`, and verify with `cosign verify` and the expected identity. Sign by digest, never by tag.
6. **Minimal contents.** No compiler in the runtime stage, no `sudo`, no SSH server, no VNC or remote desktop, no package manager caches.
7. **Pinned inputs.** Base image by digest, packages by lockfile, `apt` packages by version where results depend on them. Never `pip install` an unpinned name in a Dockerfile. A package you chose yourself goes through the package-name check in `python-scripting` or `r-scripting` first.

## The run

```bash
docker run --rm \
  --user 1001:1001 \
  --cap-drop ALL \
  --security-opt no-new-privileges \
  --read-only --tmpfs /tmp \
  --pids-limit 512 --memory 16g --cpus 4 \
  --network none \
  --mount type=bind,src="$PWD/project",dst=/work,readonly \
  --mount type=bind,src="$PWD/out",dst=/out \
  <image>@sha256:<digest> <command>
```

- `--network none` when the job needs no network; otherwise a dedicated user-defined network and only the egress it needs.
- A read-only root file system with a small `tmpfs` for `/tmp` and one writable output mount.
- Mount the project folder, not the home folder. Mount inputs read-only.
- Never mount `/var/run/docker.sock`: it is root on the host.
- Never `--privileged`, `--userns=host` with a writable bind mount, `--pid=host`, `--net=host` for untrusted code.
- A port you publish with `-p 8000:8000` listens on every host interface and bypasses host firewalls such as `ufw` on Linux, because Docker writes its own firewall rules. Publish to loopback: `-p 127.0.0.1:8000:8000`.
- A command server inside a container is a remote shell. If you must have one, bind it to `127.0.0.1`, require a secret, and stop it when the job ends. Prefer running one command per container.
- No `--restart` policy for a sandbox unless the person asks: an auto-restarting sandbox comes back after a reboot.
- Give every command a timeout and cap its output, so a runaway job cannot fill the disk or the log.
- Build argument lists, never shell strings assembled from file names or model output. A file called `x; rm -rf ~` is a valid file name.

Rootless Podman or rootless Docker reduces the damage of an escape, because root in the container is an ordinary user on the host. Prefer it where available.

## Running untrusted or agent-written code

The container is the boundary, so its settings are the policy.

- **Egress.** Start from no network. If the code needs some, allow named destinations only, and know that an allow list of shared multi-tenant hosts (a public package index, a code host, a model API, a cloud storage front end) limits destinations, not accounts: anything on those hosts accepts uploads from any account. For sensitive work, route through a proxy you control that allows host and path, supplies the credentials itself and refuses requests carrying any other credentials. Allow TCP 443 only, resolve names only through the configured resolver, and allow no blanket SSH.
- **Fail closed.** A firewall script must set default-deny for IPv4 and IPv6 first and keep it on any error. A script that sets up allowed addresses before the default-deny, and exits on a failed download or lookup, leaves the container wide open. The launcher should refuse to start the code unless a self-test of the rules passed, and the self-test should try an unlisted host, an outside resolver, IPv6 and an unlisted tenant on a listed front end.
- **The sandbox definition is outside the writable mount.** If the agent can edit the Dockerfile, the dev container file, the firewall script or `.git/hooks`, it can change what runs next time, sometimes with root or on the host.
- **No persistence.** Agent settings, hooks and caches in a named volume survive rebuilds; start each task from a clean volume.
- **No credentials in the environment.** Tokens belong in a broker or a wrapper that makes the call, not in the environment of the process that reads untrusted text. Wrappers that validate their arguments reduce mistakes; the token's scope is the real limit.
- **Privacy.** An agent that sends repository content to a hosted model sends it to that host. Never run one against PHI, private data exports or credentials unless the endpoint is institutional and covered by an agreement.

## Registries

- Publish from CI with the workflow's own short-lived token, not a personal access token (see `research-ci`).
- Tag with a version and also record the digest. Do not rely on `latest`.
- Treat a public registry as publication: the image and its history are public.
