# Julia environments

Julia's package manager is the environment tool: a project is a `Project.toml` plus a `Manifest.toml`.

```bash
julia --project=. -e 'using Pkg; Pkg.instantiate()'   # install what Manifest.toml records
julia --project=. -e 'using Pkg; Pkg.status()'        # what the environment holds
julia --project=. script.jl                           # run inside the project
```

```julia
using Pkg
Pkg.activate(".")
Pkg.add("DataFrames")        # edits Project.toml and Manifest.toml
Pkg.compat("DataFrames", "1.6")   # or edit [compat] by hand
```

## What to commit

| Project kind | Commit `Manifest.toml`? |
|---|---|
| An analysis, a pipeline or an application that must give the same result again | Yes, always |
| A library other people depend on | No; a library publishes `[compat]` bounds and tests against a range |

Newer Julia versions can write a version-specific manifest (`Manifest-v1.11.toml`) next to the plain one, so two Julia versions can keep separate manifests in one project. Name the Julia version in the README either way.

## Rules

- Put `[compat]` bounds on every direct dependency, including `julia` itself. A project without bounds accepts any version on the next `Pkg.update()`.
- Run `Pkg.update()` only on purpose, in its own commit, and rerun the tests after it. Never let a job update packages on its own.
- Use the committed manifest in CI and on the cluster: `Pkg.instantiate()` then `Pkg.test()`.
- Install the Julia version itself with juliaup on a laptop, a module or a download on a cluster, or the official image in a container. The manifest does not install Julia.
- Packages with binary dependencies come as artifacts through the manifest; they download at `Pkg.instantiate()`. On a cluster, run the first instantiate on a node that has network access, then run jobs from the populated depot.
- Cluster depot: the default depot is `~/.julia`, which can fill a home quota. Set `JULIA_DEPOT_PATH` to a project folder on scratch or project storage, and keep that setting in the job script.
- Precompilation can take long on first use. Do it once in a setup step, not in each array task.

## Python from Julia

`PythonCall` can manage its own conda environment through `CondaPkg.toml`. Commit that file with the project when the code calls Python, and decide whether Python should instead live in a pixi environment shared with the rest of the project.
