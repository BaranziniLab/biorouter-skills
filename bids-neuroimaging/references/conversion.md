# Converting source data to BIDS

> Rewritten in Biorouter's words from the K-Dense `bids` skill (Yaroslav Halchenko, CC BY 4.0, https://creativecommons.org/licenses/by/4.0/); see `LICENSE-UPSTREAM` and `PROVENANCE.md` for the statement of changes. None of the converters were run in the Biorouter build of this page.

Convert with a recorded, repeatable mapping from scanner output to BIDS names. Hand-renaming is the commonest source of silent mistakes.

## Tools

| Tool | Approach | Good when |
|---|---|---|
| dcm2niix (Chris Rorden) | converts one folder of DICOM to NIfTI plus a JSON sidecar; with `-b y` the sidecar follows BIDS field names | the base converter inside most pipelines; a quick look at one session |
| HeuDiConv | Python heuristic file maps DICOM series to BIDS names; ReproIn is a ready-made naming convention | many subjects, scanner protocols named in advance, reproducible mapping |
| dcm2bids | a JSON configuration matches series by description or properties and names the output | a single config applied to many subjects, little programming |
| BIDScoin | a graphical and command-line mapper | users who prefer to check mappings visually |

Install each in its own environment and record the version.

## Recommended sequence (HeuDiConv)

1. **Reconnaissance.** Run HeuDiConv with the `convertall` heuristic and no conversion to list the series (names, shapes, repetition times) without choosing names.
2. **Write the heuristic.** Map each series to a BIDS key and suffix; add run numbers only when repeats exist. If the protocol names follow ReproIn, the built-in heuristic does this with no custom code, which is a strong reason to name protocols well at the scanner.
3. **Convert** a single subject and session; check the tree, then the validator.
4. **Batch** the rest with the same heuristic. Keep the `.heudiconv` folder and its logs with the dataset's `code/` or `sourcedata/`.

## Recommended sequence (dcm2bids)

1. Convert a sample session with dcm2niix into a temporary folder and read the sidecars to decide what identifies each series (series description, modality, a custom label).
2. Write the configuration so each rule names its datatype, suffix and entities.
3. Convert one subject, validate, adjust the rules, then batch.

## What to check after every conversion

- **Subject and session labels** are letters and digits only, with no hyphens, underscores or spaces.
- **Entity order and suffixes** are as the specification requires (the validator checks this; `scripts/bids_lint.py` catches the common failures early).
- **Repetition time and echo times** in the sidecars match the protocol.
- **Slice timing.** Slice order alone does not determine timing, especially with multiband acquisition or a gap between volumes. Recover the offsets from the scanner header or a verified protocol, and store them in the `SliceTiming` field. If they cannot be known, leave the field out rather than inventing it, and tell the user slice-timing correction is not available.
- **Phase encoding direction** is expressed along the NIfTI image axes (`i`, `j`, `k`, with `-` for the negative direction), not in anatomical words. The anatomical meaning depends on the image orientation after conversion, so do not guess the sign from a protocol label. Distortion correction needs the sign right; confirm it from the header or a test.
- **Total readout time or effective echo spacing** present where the pipeline needs them.
- **Field maps** are linked to the images they correct, with `B0FieldIdentifier` and `B0FieldSource` in current practice or the older `IntendedFor` list.
- **Multi-echo, multi-band and multi-part series** are split into the entities the specification defines (`echo`, `part`, `run`), not concatenated.
- **Dummy or discarded volumes.** If volumes were dropped before storage, event onsets are relative to the first stored volume.
- **Scanner-reported identifiers** are not in file names or sidecars (see `references/defacing-and-privacy.md`).

## Keep the evidence

Store, outside the raw BIDS tree if it holds identifiers, the converter name and version, the heuristic or configuration, the command line, the conversion log, and a table of source series to output files. A reviewer should be able to rerun the conversion from them.

## Other modalities

EEG, MEG and iEEG converters (MNE-BIDS and others) write the data files plus `channels.tsv`, `electrodes.tsv`, `events.tsv` and coordinate-system files. The common failures are missing channel metadata, wrong units, event timing against the wrong clock, and a coordinate system with no stated reference. Use the datatype's own pages in the specification for required fields.
