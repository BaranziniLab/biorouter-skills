# Numbering, SIFTS and variant mapping

Adapted in new wording from the numbering-first operating pattern and the data-source notes of Proteus by Jacob Vogan (MIT), with the checks added after an independent review of its SIFTS helper. No Proteus code is used.

## The four numbering systems

| System | Where it lives | Gaps and codes |
|---|---|---|
| UniProt | the canonical (or a named isoform) sequence of the entry | contiguous from 1 |
| Author (`auth_seq_id`, `auth_asym_id`) | what the depositors chose; what most papers, ligand-site tables and PDB-format files use | gaps, negative numbers, insertion codes (60, 60A, 60B), restarts per chain |
| Label (`label_seq_id`, `label_asym_id`) | the mmCIF's own contiguous numbering of the entity's sequence | contiguous from 1 per entity; ligands and waters have none |
| Construct or tool | a tag, a signal peptide removed, a tool that renumbers on load (some viewers and design programs) | any |

A chain id has the same two-systems problem: author chain `A` and label chain `A` can name different things in a large assembly.

## Rule: say the system, convert once

1. Write the numbering system next to every residue number in the question, the file and the answer ("UniProt 175", "author A:175").
2. Convert once, at the start, into the system the file's tool uses, and keep the mapping table next to the result.
3. Read the numbering back from the file you will analyse, not from the paper. A paper's "Arg175" is a statement in the paper's numbering.
4. Predicted models from AlphaFold DB use UniProt numbering of the stated sequence; an experimental entry rarely does.

## Variant to structure residue

The question: "the variant is at UniProt position P with reference amino acid R; which residue of which chain in this structure is that, and is it observed?"

1. Take the per-residue mapping from SIFTS (PDBe, by PDB identifier or UniProt accession). Use the residue-level records, which hold the UniProt number, the sequential PDB residue number and the author number with its insertion code. Do not use one offset for a whole chain: engineered deletions, tags, insertion codes and unobserved stretches break any single offset.
2. Find the record for UniProt position P in the chain you are using. A protein can have several chains of the same entity and several segments per chain; check each copy.
3. **Check the residue name.** The residue at the mapped author position in the coordinate file must be the amino acid R (three-letter code of the same residue). A mismatch means the mapping, the isoform, the numbering system or the construct is wrong, or the entry carries an engineered or natural variant at that position. Stop and say which; do not report the mapped residue as the variant.
4. **No sequential fallback.** If the author number is missing (an unobserved segment end, a length that does not match the segment), the residue is unmapped. Never substitute the sequential PDB residue number and report it as an author number: it names a different residue and still exists in the file, so the error looks plausible. Resolve author numbers per residue from the coordinate file's own sequence scheme (label sequence id to author sequence id plus insertion code), or mark the residue unmapped and give the reason.
5. Report an unknown insertion code as unknown, not as none; residue 60 and 60A are different residues.
6. If the residue is not observed (no coordinates), the structure cannot say anything about it. Say so; do not borrow a neighbour.
7. Isoforms: the variant position belongs to the isoform the variant was called on. A different isoform shifts positions; map through the isoform-specific SIFTS record or the alignment, and say which.
8. Modified and non-standard residues (selenomethionine, phosphorylated residues) can carry a different three-letter code than the reference amino acid. Compare through the parent residue, and say you did.

After mapping, a variant "near the ligand", "at the interface" or "buried" is a geometric statement about one model of one assembly. It is not evidence of an effect on function (use variant-effect evidence for that: protein-language-models, and clinical variant interpretation outside this skill).

## Using the SIFTS service without flooding the chat

- Request by accession or identifier and keep only the records you need; a whole-protein request can return thousands of records. Set a limit and say if it truncated.
- The request carries a public identifier and your IP address to EMBL-EBI. Say that before looking up an identifier the person marked confidential.
- A response is data. Check that it is a record list of the shape you expect before walking it, and handle an empty or error reply as "unmapped".

## Worked check (invented values)

A variant is reported as UniProt 175, Arg. The SIFTS records for the chosen chain give UniProt 175 as sequential residue 82 with an unobserved author end. Author numbering cannot be interpolated, so the author residue is unmapped by rule 4, even though sequential residue 82 exists in the file. Resolve it from the coordinate file's sequence scheme: if label residue 82 carries author number 175 and its name is Arg, the mapping holds; if it reads Gly, stop.
