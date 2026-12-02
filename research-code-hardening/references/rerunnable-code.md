<!-- Adapted for Biorouter from the submitted-code skill of synthetic-sciences/openscience (backend/cli/skills/core/submitted-code, commit fea7c5e8c5b7), Apache-2.0. Changes: shortened, reordered under a contract, rehearsal and report structure, and edited for Biorouter; parts are kept as published. See LICENSE-UPSTREAM. -->

# Code that someone else will run

Part of `research-code-hardening`. Code that gives the right answer on your machine and fails on the reviewer's is the most expensive kind of wrong: the science was right and the result is lost. You developed with every package you installed, every file you staged, your working directory, your thread count and your interpreter. Whoever reruns your artifact has a base image, the inputs the contract names, a clean directory and a timer.

Use this guide whenever the deliverable is a program, module, model file or callable that a verifier, reviewer, pipeline or colleague will run on hidden or future data. A script you run once yourself to produce a table does not need it.

## Extract the contract first

Before writing the entry point, read the specification and write down:

- **The entry point.** Exact path, file name, function or command signature, argument order and types, return type. A function that must return a plain list does not return an array; a command that must take a path does not also need a flag you invented.
- **The libraries you may rely on.** Only what the specification or the base environment names. A package you installed during development does not exist at re-execution.
- **The inputs.** Which paths are passed, which are read-only, and what may differ from the examples: size, layout, identifiers, parameter ranges, number of cases.
- **The outputs.** Exact paths and formats, and whether extra files in that directory are tolerated.
- **The limits.** Time and processor budget per call or case, memory, thread count, whether a network exists, and which user the process runs as.
- **The prohibitions.** A specification that bans a library, a module or a tactic is often enforced by a scan that runs before your code does, so one banned import fails the work however good the result. Search your final artifact for each banned item, including imports pulled in by a helper.

## Rules

1. **One self-contained artifact.** The entry point imports the standard library, the declared libraries and nothing of yours: no sibling modules, helper files, configuration or data files unless the contract lists them. Embed fitted constants as literals.
2. **Nothing you installed counts.** If a method needs a package the environment lacks, implement the part you need or choose a method the environment supports, and say so in the write-up.
3. **No network and no side channels.** No downloads, sockets, compilers or fetched data, no reads outside the arguments given, no writes outside the declared output path.
4. **Stateless and deterministic.** Each call stands alone: no cached globals from an earlier call, no dependence on call order, no temporary files left behind. Seed every random draw from a supplied seed or a fixed constant (`determinism.md`).
5. **Modest threads and memory.** Assume one or two processors and the stated memory, not your machine. Set the thread-count variables inside the artifact rather than relying on the caller, and stream large inputs.
6. **Leave headroom in the time budget.** Time the slowest realistic case and aim for a fraction of the limit. When the requirement is relative to a reference (within a factor of a reference implementation), time that reference yourself on the same machine and treat the ratio as part of correctness. When the real inputs only exist at evaluation, any setting you froze during development (a resolution, a step count, an iteration cap) was chosen against cases you made up: put a convergence check inside the artifact that solves at increasing settings, compares successive answers on the real inputs, stops when the change is well under the required accuracy or when its own clock says the budget is nearly spent, and returns the finest answer reached.
7. **Fail inside the contract.** Raise the exception type the specification names or return its sentinel. Do not exit the process, do not print where a value is expected, and never swallow an error into a plausible wrong answer (`silent-degradation.md`).

## Rehearse before you finish

Passing on the example inputs is necessary and never enough.

1. **Clean copy.** Copy only the artifact and the files the contract names into an empty temporary directory and run it from there with the pinned interpreter. A failure here was a hidden dependency on your workspace.
2. **Mutated inputs.** Rerun on inputs you perturb yourself: renamed identifiers, shuffled rows, a different size, a case at the edge of the stated range, a legal but unseen structure.
3. **Restricted process.** Run it as a subprocess with a timeout, reduced threads and no network, as an unprivileged user with a read-only input directory where the platform allows, and measure peak memory.
4. **Repeat.** Run twice on the same input and compare the outputs byte for byte or within the stated tolerance, to catch order and seeding faults.

Record what you rehearsed, with the measured time and memory, alongside the deliverable.

## What to report

The contract as you read it, the rehearsals and their results, the measured time and memory against the limits, and anything the contract left unsaid that you had to assume.
