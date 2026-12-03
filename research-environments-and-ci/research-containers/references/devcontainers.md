# Dev containers

A dev container is a development environment described by `.devcontainer/devcontainer.json`, used by VS Code, GitHub Codespaces and the `devcontainer` command-line tool. Starter file: `assets/devcontainer.json`.

## Minimal file

```jsonc
{
  "name": "analysis",
  "image": "mcr.microsoft.com/devcontainers/python:3.12@sha256:<digest>",
  "remoteUser": "vscode",
  "features": {},
  "postCreateCommand": "uv sync --locked",
  "customizations": { "vscode": { "extensions": ["ms-python.python"] } }
}
```

Pin the image by digest as for any other image. The Python variant includes a non-root `vscode` user.

## Parts that matter for research

- **Lockfile first.** `postCreateCommand` installs from the lockfile (`uv sync --locked`, `pixi install --locked`, `Rscript -e 'renv::restore()'`, `julia --project -e 'using Pkg; Pkg.instantiate()'`). It does not run `pip install <names>`.
- **Features** add tools (`ghcr.io/devcontainers/features/...`). Each feature is third-party code run as root at build time: pin it to a version tag, and prefer official ones.
- **Mounts.** The workspace folder is mounted read-write by default. Mount data folders read-only: `"mounts": ["source=/path/to/data,target=/data,type=bind,readonly"]`. Do not mount the home folder or the Docker socket.
- **Secrets.** Use the editor's or Codespaces' secret store; never write a token into `devcontainer.json` or `containerEnv`.
- **Resources.** `hostRequirements` states cpus, memory and GPU; Codespaces uses it to pick a machine.
- **Compose.** For a database or a second service, set `dockerComposeFile` and `service`, and check the dependent service is healthy before `postCreateCommand` runs.
- **Prebuilds** (Codespaces) save the build time. Rebuild them when the lockfile changes.

## Trust boundary

`initializeCommand` runs on the host, outside the container, every time the container is created. The workspace folder is writable from inside the container. Together, anything in the container that can edit `.devcontainer/` or `devcontainer.json` can influence what runs on the host next time. So:

- review changes to `.devcontainer/` like changes to a build script, and keep it under code owners where the platform supports it;
- do not use `initializeCommand` unless it is needed and reviewed;
- when the container runs an agent, keep the container definition and any firewall script outside the mount the agent can write, or review them before every rebuild;
- agent configuration that persists in a named volume between rebuilds persists an injected instruction too; delete the volume when you doubt it.

## Validate

```bash
devcontainer build --workspace-folder .
devcontainer up --workspace-folder .
devcontainer exec --workspace-folder . python -c "import numpy"
```

Then open the folder in the editor, check that the interpreter is the lockfile's environment, and run the project's tests.

## Failures

| Symptom | Check |
|---|---|
| build fails at a feature | the feature's version tag, network access of the builder |
| `postCreateCommand` fails but the container starts | read the creation log; the editor keeps the container up |
| files owned by root in the workspace | `remoteUser` or `updateRemoteUserUID` is not set for the base image |
| slow file access on macOS or Windows | use a named volume for dependency folders (`.venv`, `node_modules`) |
