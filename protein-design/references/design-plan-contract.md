# Design plan contract and ledger

A design campaign starts as a written plan and a manifest, and every run after that is
recorded in a ledger. The agent writes both before any generative or prediction run, shows
them to the person, and runs nothing heavy until the person agrees to the scale and compute.
The plan-first idea comes from Jacob Vogan's Proteus design helper, which plans a run and
executes no model; this version is written for Biorouter in its own words.

Put the files in a working folder in the person's project, for example
`design/<target>/`. Never write into the skill folder, and never overwrite a ledger entry:
add a new dated entry instead.

## 1. The plan (one page, written before running)

| Field | What to write |
|---|---|
| Gate | The outcome of `biosecurity-dual-use-screening` (go on, go on with a safeguard) and the safeguard in one line. A stop ends the plan here. |
| Aim | What the binder is for and in what format (bare minibinder, fusion, imaging tracer, research reagent). Research use only. |
| Target | Name and accession, the structure entry or model used (source, version, resolution, missing residues), the chain and the residue numbering system (author, label or UniProt numbering are not interchangeable). |
| Native context | Glycosylation, disulfides, isoforms, membrane orientation and what the construct leaves out. A design made against a truncated crystal construct can aim at a surface that is covered or absent in the cell. |
| Site | The binding site and the reason for it (function, conservation, exposure, an existing complex), and the residues named as hotspots. Say what is a guess. |
| Tool route | RFdiffusion plus a ProteinMPNN-family model, BoltzGen, or another route, and why (see `tool-roles.md`). Pin each tool to a release or commit and name the weights. |
| Scale | Trial size first (a few tens of designs), then the planned campaign size, sequences per backbone, and how many designs go to validation. |
| Compute | Where each step runs, who controls it, expected hours. Sequences stay on this computer or on compute the person controls. Hosted services are off unless the person says yes for a named service and run. |
| Selection rule | The consensus rule written before looking at any score (see `validation-gauntlet.md`, A4), and which predictors are used for selection and which are held back. |
| Controls | The positive control (natural partner or known binder), scrambles, an unrelated fold of similar size, a decoy target, and where each comes from. |
| Stop rules | When the campaign stops: a round with no design clearing the rule, a budget, a liability that cannot be designed out, or a gate change. |
| Not binding | One sentence that no computed result in this plan shows binding. |

## 2. The manifest (machine-readable, small)

A short JSON or YAML file the agent and the person can both read. It lists inputs and stages
only. It holds no secrets, no tokens and no absolute paths outside the project.

```
name:            short id, letters, digits, dot, dash, underscore
gate:            go-on | go-on-with-safeguard   (never a stop)
inputs:          list of {id, kind, path or accession, source, version}
tools:           list of {name, pinned release or commit, weights, where it runs}
stages:          ordered list of {id, tool, input ids, planned count, seed, output folder}
constraints:     {required tools, maximum count without asking, remote compute: off}
controls:        list of {role, id, source}
selection_rule:  the text written before the first score
```

Check before running: every input path exists, every stage names a pinned tool the person
has installed, the count is within the agreed trial size, the output folder is new, and remote
compute is off or named. A stage whose tool is missing is reported as blocked, not skipped.
The agent writes the commands for the person to review. It starts a heavy run only after a
yes for that run.

## 3. The ledger (append only)

One entry per run or decision, newest last.

| Field | What to write |
|---|---|
| Entry id and date | Sequential id, date |
| Stage | Which manifest stage |
| Tool and version | Exactly as installed |
| Inputs | Input ids and checksums of the files used |
| Seeds and settings | Every setting that was changed from the default, and the seed |
| Count | Designs requested and designs produced |
| What ran and what failed | Errors and partial output, in plain words |
| Decision | Keep, drop, mutate or redesign, with the number that decided it |
| Set aside | Each dropped candidate, the check it failed, the value, and what replaced it (this becomes dossier topic 8) |

A result that contradicts the plan is written into the ledger and shown to the person. It is
not smoothed over, and the plan is revised in a new dated entry rather than edited.

## 4. Round discipline

1. Run a small trial of each stage, read it, and confirm the output looks like a design
   (secondary structure present, lengths in range, hotspots contacted) before scaling.
2. At each round run the cheap checks from `developability-profile.md` on the shortlist and
   the first checks of `validation-gauntlet.md` on the current top designs.
3. Say in the ledger which predictors steered selection. A predictor you select on joins your
   objective.
4. When the campaign ends, the ledger and the manifest are part of the hand-over.
