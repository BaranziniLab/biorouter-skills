# Tool roles: what each generative tool is for

Choose the route in the plan, write the reason, and pin the release. The person installs the
tools. This skill never clones, installs or runs a tool for them without a yes, and never
sends a target or a design to a hosted service on its own.

The routing below follows the Adaptyv Bio protein-design skills (RFdiffusion, ProteinMPNN and
binder-design guidance, MIT) and the BoltzGen protocol note of the OpenBioMed project (MIT),
rewritten for Biorouter. Their command lines, cloud wrappers and cost tables are left out.

## Route table

| Need | Route | Why |
|---|---|---|
| A standard protein target, one step from target to sequences and side chains | BoltzGen | All-atom, backbone, sequence and side chains in one pipeline; also handles ligand context, peptides and nanobody or antibody CDRs through its protocols. Needs a larger GPU. |
| Many different backbones, exploration, motif scaffolding, symmetric assemblies | RFdiffusion, then a ProteinMPNN-family model | A two-step route: backbone first, sequence second. Backbones come out as a poly-alanine trace and need a sequence step. |
| A small-molecule or ligand pocket around the designed protein | LigandMPNN after a backbone step, or BoltzGen's small-molecule protocol | The sequence model sees the ligand context. |
| Expression and solubility of the final sequences | SolubleMPNN as a final design or check step | Trained on soluble proteins; a check, not a guarantee. |
| An end-to-end loop with its own built-in prediction filter | BindCraft, if the person chooses it | Less diverse, strong as a production route. Plan it like the others and validate it the same way. |

If none of these fits, write that in the plan and ask. Do not improvise a pipeline.

## RFdiffusion (backbone generation)

- Needs a prepared target structure: trim to the binding region plus a margin, remove waters
  and ligands the design does not need, and keep chain letters and residue numbers consistent.
- The target stays fixed in the contig description, and the binder length is a range. A missing
  fixed-target marker lets the target move; hotspot residues are written with chain letter and
  residue number, and a wrong numbering system is the commonest silent failure. Check the
  parsed contigs against the structure before a run.
- Hotspots: a few exposed residues clustered on one face (three to six), not buried ones and
  not many. Aromatic and charged residues make better anchors than small polar ones.
- A lower noise scale gives more regular secondary structure; a larger one gives more variety.
  Change one setting at a time and record it.
- Output is a backbone. The next step is a sequence model, then re-prediction.

## ProteinMPNN family (sequence design)

- ProteinMPNN designs sequences for a fixed backbone; LigandMPNN adds ligand and nucleic acid
  context; SolubleMPNN favours soluble sequences.
- Sampling temperature trades diversity for recovery. Lower values give high recovery and low
  diversity; higher values explore. Write the value in the ledger. Some front ends take the
  value as a string, so read the tool's own help.
- Fixed positions, omitted amino acids and per-position biases are inputs the plan decides
  (for example, keep a known interface motif, omit free cysteine unless a disulfide is planned).
- Fixed-position, chain and tied-position files are keyed by the structure file's name first and
  the chain second. A map with the wrong shape can be ignored without an error, which redesigns
  every residue. After a run, read the output at the positions meant to stay fixed and confirm
  they match the input before going on.
- The per-sequence score is a negative log-likelihood, so a lower value is more confident, and
  the tool writes sequences only; a design is threaded back onto its backbone by a separate step.
- Several sequences per backbone, over many backbones, is the normal shape of a campaign. The
  inverse-folding score of a sequence on its backbone is a designability proxy, not a result.

## BoltzGen (all-atom design)

- Describes the problem as entities in a YAML file: the designed chain with a length or range,
  the target taken from a structure file, and the residues that should or should not bind.
  Residue indices use the label sequence numbering of the structure file, one-based, which is
  not always the author numbering.
- Run the tool's own configuration check before the pipeline, and look at the specification
  in a structure viewer to confirm the site is the one meant.
- Protocols differ for a protein binder, a peptide, a small-molecule binder and antibody or
  nanobody CDRs; pick by the plan's aim.
- The pipeline produces a large number of intermediate designs and a smaller diversity-optimised
  final set. A trial of ten designs and a budget of two is for checking the setup only; a real
  campaign is far larger and is a decision for the person.
- Its own refold and confidence numbers are part of the design objective for selection. They do
  not count as the independent check in the gauntlet.

## Target preparation and sanity

- Take the structure from a public source or the person's own lab, record its identifier and
  version, and say what is missing (unresolved loops, tags, engineered mutations).
- A predicted target structure carries its own confidence; do not design against low-confidence
  regions without saying so in the plan.
- Check the biological assembly: a target that is a homodimer in the cell can be designed
  against as a monomer by mistake.

## Scale and spend

Ask before any run past the trial. State the expected GPU time as a range with the basis
(a measured trial, not a table from a guide). Typical campaigns generate hundreds to
thousands of backbones, several sequences each, and validate a small fraction; the plan fixes
the numbers and the person agrees to them.
