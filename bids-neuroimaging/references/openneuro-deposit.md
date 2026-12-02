# Preparing a deposit

> Rewritten in Biorouter's words from the K-Dense `bids` skill (Yaroslav Halchenko, CC BY 4.0, https://creativecommons.org/licenses/by/4.0/); see `LICENSE-UPSTREAM` and `PROVENANCE.md` for the statement of changes. Archive requirements change; read the target archive's current instructions before you start.

OpenNeuro hosts BIDS datasets for neuroimaging and some electrophysiology. DANDI is the usual archive for neurophysiology data, and some modalities have their own repositories. The checklist below applies to any of them.

## Before you upload

1. **Authority.** Consent, data-use agreements and ethics approval cover the planned release (see `defacing-and-privacy.md`). Someone with authority has agreed.
2. **Licence.** Choose the licence the archive accepts and the participants' consent allows, and put it in `dataset_description.json` and a `LICENSE` file. Public archives have asked for a public-domain dedication (CC0); confirm the current terms, and do not assume the consent form permits it.
3. **De-identification.** Defaced anatomical images; sidecars, headers, TSV files and names reviewed; dates shifted; `sourcedata/` left out.
4. **Validity.** The BIDS validator 2.x passes with no errors; warnings triaged; `.bidsignore` explained.
5. **Documentation.** README with design, acquisition, exclusions, known problems, and how to cite; `CHANGES`; `participants.json` and every TSV dictionary; authors and funding in the description; `EthicsApprovals` filled in.
6. **Completeness.** Subject, session, task and run counts match the study log, and every missing cell has an explanation.
7. **Size and layout.** Check the archive's limits and its advice for very large files; large datasets are usually uploaded with the archive's command-line tool or a version-control tool such as DataLad rather than a browser.
8. **Derivatives.** Decide whether to share them; if so each is its own valid dataset with its own provenance.

## After the upload

- Record the archive's dataset identifier and version, and add the DOI to the lab's records and, where the archive allows, to `DatasetDOI`.
- Cite the dataset in the paper's data availability statement with the identifier and version.
- Keep an offline copy of exactly what was deposited, with a checksum list.
- Fix errors with a new version, and say so in `CHANGES`; never silently replace data under an existing version.

## When you should not deposit

If any of the consent, licence or de-identification questions is open, stop and report them. A deposit is hard to undo: others may copy the data within hours.
