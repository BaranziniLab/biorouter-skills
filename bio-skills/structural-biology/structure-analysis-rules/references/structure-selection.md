# Choosing the structure

Adapted in new wording from the data-source and selection notes of Proteus by Jacob Vogan (MIT). No Proteus code is used.

## Ask what the structure has to show

Write the question first. The best entry for "is the active site open" is not the best entry for "what does the inhibitor sit in" or "what does the interface look like".

| Need | What decides the choice |
|---|---|
| A residue, loop or domain | that region is observed (not missing density), with low B-factors and no tag or deletion across it |
| A bound state | the ligand, cofactor or partner you mean is present, in the stated chemical identity, at good occupancy; compare apo and holo entries on purpose |
| Geometry you will measure | resolution, the validation summary (clashes, Ramachandran and rotamer outliers), and the alternate-location policy |
| An oligomer or interface | a stated biological assembly with evidence beyond crystal packing, not the asymmetric unit by default |
| A construct that matches the variant or sequence | engineered mutations, chimeras, truncations and species |
| Several conformations | several entries on purpose, with the state each represents, rather than one entry assumed typical |

## Rank, then record

1. List candidates from the PDB for the accession or ligand (search by UniProt accession or by component identifier, not by title words).
2. Drop entries that lack the region or the bound state.
3. Rank the rest by method fit, resolution, validation, completeness of the region, construct match and date. A lower-resolution entry with the right ligand beats a higher-resolution apo entry for a ligand question.
4. Write down the chosen entry, the entries you rejected and the one-line reason for each.
5. Fetch mmCIF by default; legacy PDB format cannot hold large structures or new identifiers.

## Experiment or prediction

| | Experimental entry | Predicted model |
|---|---|---|
| Shows | one set of conditions, a crystal or a map | one dominant conformer from a learned model |
| Confidence | resolution, density fit, validation | pLDDT per residue (local), PAE between residues (placement), ipTM for interfaces |
| Strong for | ligand and partner geometry that was solved | a monomer fold with a deep family; filling a missing loop as a hypothesis |
| Weak for | regions it did not observe | variant effects, affinity, alternate states, disordered regions drawn as if ordered |

A predicted model of a region that an experiment did not observe is a hypothesis; say so on the figure. pLDDT is stored in the B-factor column of predicted files; it is not a temperature factor, so never read it as flexibility or feed it to a tool that expects B-factors.

## Assembly

A downloaded entry is usually the asymmetric unit. Fetch the assembly the authors or the database name as biological when the question is about oligomers, interfaces or buried area, and check that the claim does not rest on a crystal-packing contact.
