# Safety and data

Mechanistic modelling runs a lot of other people's code and often touches data from people. These are the rules and the reasons.

## Published model code is untrusted code

A ModelDB archive, a GitHub repository that reproduces a paper, a supplement zip and a shared notebook are programs. Hoc has a `system()` call. NMODL `VERBATIM` blocks are raw C that `nrnivmodl` compiles. Brian2 accepts user functions written in C++ or Cython. Most published models are plain Python scripts that can do anything the account can.

Procedure:

1. Unpack into a fresh, empty folder inside the project, never into the working folder you already use and never into a home or configuration folder.
2. Run `python3 -I scripts/preflight_untrusted.py FOLDER` (add `--brian2` when Brian2 is involved). It reads text and runs nothing. It lists preference files, serialised objects, raw C and C++ and Cython, process and network calls, install commands, build hooks, and symbolic links (which it does not follow). It does not read `.git`, `__pycache__`, `node_modules`, `.venv` or `venv`; it lists each as `unscanned` so the gap shows and the exit status is 1. Git hooks and config, committed `.pyc` files and installed packages can run code, so inspect those yourself or delete them from the unpacked copy first.
3. Read every file the run will execute. State what each does, including every shell call, download and write outside the folder, and show the person before compiling or running anything.
4. Run in the project's own environment, with no credentials, and with the working folder set to the new empty folder or a project output folder. A clean preflight means those patterns were absent in the files it read; it does not mean the folder is safe.

## Brian2

Brian2 reads `~/.brian/user_preferences` and then `./brian_preferences` from the current directory when it is imported, and it evaluates the values as Python expressions. So running it with the working folder inside downloaded material executes that material's preferences file before any of your code, and a preferences file in your home folder runs on every later import in every project.

- **Refuse to import Brian2** while a `brian_preferences` file in the working folder, or a `~/.brian/user_preferences` the project did not write, is present. `preflight_untrusted.py --brian2` reports this and prints a verdict.
- Set preferences inside the script (`prefs.codegen.target = ...`); never write them to `~/.brian/user_preferences`.
- Two preferences, `devices.cpp_standalone.make_cmd_unix` and `extra_make_args_unix`, are joined into a shell command when a standalone project builds. Never set them from outside text.
- Keep generated artefacts in the project: set the Cython cache folder to a project path; give a standalone build its own new folder (never an existing one; `clean=True` runs `make clean` there).
- If Brian2 is slow because it fell back to a pure Python target, do not fix a missing compiler yourself with a system install; report it to the person.

## Serialised files

Several recipes load saved objects, and each executes code when the file is hostile:

- `pickle`, `joblib`, `cloudpickle`, `dill`: never on a file from anyone else.
- PyTorch checkpoints and sbi posteriors saved with `pickle` or `torch.load(weights_only=False)`: load only files this project wrote.
- Brian2 `Network.store` and `restore` use pickle, and `store` reads an existing file at that path first. Keep snapshots in memory, or at a project path nobody else can write.
- `yaml.load` with a full loader: use `yaml.safe_load`. `numpy.load(allow_pickle=True)`: use the default. Pandas and PyTables object columns can deserialise code too.

## pyABC and distributed samplers

Single-core sampler only. See `simulation-based-inference.md` for why a Redis sampler is a remote code channel and what it takes to allow one.

## Data from people

Mechanistic models are fit to data that may come from patients, volunteers or study participants: case counts, laboratory values over time, intracranial or scalp recordings, tissue from donors. The files carry more than the numbers. An EDF header often holds a name, a record number and a birth date in its patient field; an NWB file holds subject, session and institution fields and free text.

Before loading anything:

1. Ask whether the data come from people. If the person does not know, treat it as yes until a header check says otherwise.
2. For human data, read headers and metadata locally and do not print them. Print aggregates: counts, summary statistics, feature tables. Do not print raw traces, rows or free text.
3. Prefer aggregated counts and de-identified tables as the model input; stop and ask for anything identifiable. `phi-deidentification` covers the de-identification pass.
4. Keep observed data and the final conditioning step on the machine the data are approved to live on. Training an amortised estimator on simulations needs no observed data and can run elsewhere the person approves.
5. Moving data to a cluster goes through `ucsf-hpc` and its protected-data rule. Never upload data to a public repository, a hosted notebook or a data archive without the person's explicit approval.

## Compute and long runs

Before any run over a stated threshold, say: the number of simulations, the time step, the duration, the workers, the estimated wall time, the memory for recorded monitors and the disk for outputs. Then wait for the person. For scale: a state monitor on 10,000 units at a 0.01 ms step records on the order of 8 GB per recorded variable per second of simulated time. Record monitors on a subset and at a coarser step. Do not use every core by default; set the worker count. Long runs stay in Biorouter's visible, cancellable background work, with checkpoints to the project folder. No `nohup`, `setsid`, `disown`, cron entries or launch agents. Cluster work goes through `ucsf-hpc` and inherits its approvals.

## Installing software

Install into a project environment with a lockfile, from PyPI or conda-forge, with versions pinned. Ask first. Compiler or system package installs (a compiler toolchain, `brew`, `apt`, `sudo`) are system changes the person approves.
