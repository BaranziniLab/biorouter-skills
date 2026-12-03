# Developability profile (Part B: sequence and structure risks, CPU only)

These checks run in seconds per design. Report values and compare them with reference proteins
and with the positive control run the same way. Do not invent pass or fail cut-offs: there is
no validated computational developability gauntlet for de novo miniproteins, and antibody flag
sets are calibrated on antibodies and do not transfer. Adapted from the binder gauntlet skill
in the Anthropic life-sciences repository (Apache-2.0), rewritten for Biorouter.

The sequence-only items come out of `scripts/sequence_profile.py` as one table per round:
size, pI and charge, hydropathy, A280 measurability, cysteines, liability motifs with
positions, hydrophobic and charged windows and candidate protease sites. Exposure, interface
membership and everything structure-based are computed from the model as described here, with
a structure library the session already has (for example Biopython, freesasa, DSSP).

## B1. Chemical liabilities, then keep the exposed ones

| Liability | Motif or rule | Note |
|---|---|---|
| Asn deamidation | N-G highest, then N-S, N-T, N-N, N-H | flexible exposed loops deamidate fastest |
| Asp isomerisation | D-G highest, then D-S, D-T, D-D | the script counts D-G and D-S |
| Acid-labile bond | D-P | cleavage at low pH |
| Oxidation | exposed M and W (also H, C), side-chain relative SASA above about 20 percent | buried Met is low risk |
| N-glycosylation sequon | N-X-S or N-X-T, X not P | matters if expressed in a eukaryotic host; report anyway |
| Free cysteine | odd Cys count or unpaired Cys in the model | scrambling, dimerisation |
| N-terminal Gln or Glu | Q or E at position 1 | pyro-Glu formation |
| Low complexity and poly-ion runs | four or more identical or same-charge residues in a row | expression and non-specific binding flags |

For every hit record the position, the residue's relative SASA in the monomer model, its
secondary structure, and whether it lies in the designed interface (any heavy atom within 4 to
5 Angstrom of the target). A buried helix-core NG and an exposed interface-loop NG are
different risks, and the report says which.

## B2. Charge

pI and net charge at pH 7.4. Histidine count overall and at the interface (pH-sensitive binding).
Largest positive and negative surface patches, from exposed side chains clustered by distance.

## B3. Hydrophobic surface, split by face

Compute surface area on the binder alone (target removed from the complex model). Report the
largest connected hydrophobic patch and the total exposed hydrophobic area, and a
spatial-aggregation-propensity-like score, separately for the binding face and the rest. The
interface may be hydrophobic; a large hydrophobic patch on the free surface is the aggregation
and non-specificity flag. Compare with the controls instead of a fixed cut-off.

## B4. Aggregation-prone stretches

A sliding-window hydrophobicity and beta-propensity heuristic, flagging windows that are high
and not buried. If a dedicated predictor is installed and its licence allows the use (some are
academic only, and some are web servers whose terms exclude unpublished sequences), run it and
name it; otherwise say "heuristic only". Never paste an unpublished sequence into a web server
without the person's yes.

## B5. Protease exposure

Count canonical trypsin, chymotrypsin, Asp-N and Glu-C sites that fall in loops with high
exposure. This is a flag list for the lab's protease and serum assay. It predicts nothing.

## B6. Stability and designability proxies

Monomer pLDDT and RMSD to the design. Inverse-folding likelihood of the designed sequence on
its backbone, and how many redesigns of the backbone refold to it (a high recovery with many
refolding alternatives points to a designable backbone). Sanity checks: helix capping, no
buried unsatisfied polar side chain in the core, no large cavities. De novo miniproteins are
usually very stable, so this is a sanity check, not a ranking.

## B7. Format and manufacturability

Which terminus is exposed and at least 15 to 20 Angstrom from the interface for a tag, an Fc,
an albumin binder or PEG, and if neither qualifies say so. The expression host implied (a
cysteine-free, non-glycosylated protein under about 15 kDa suggests bacterial expression). A280
measurability (no Trp and no Tyr means no A280). Gene synthesis complexity of a codon-optimised
gene: GC content, homopolymers and repeats that synthesis providers' complexity screens
reject. The intended format and what it implies for half-life: an unmodified protein under
about 30 to 50 kDa is cleared by the kidney in minutes to hours, and half-life comes from the
format, not the sequence. Report no predicted pharmacokinetics beyond this note.

## B8. Immunogenicity (computable part only)

If an HLA class II epitope predictor is installed and licensed for the use, report predicted
epitope density beside reference proteins run the same way. Otherwise list it as not checked.
Never call a de novo sequence "human-like": aggregation and epitope content are the computable
levers, and the decisive assessments are in vitro.

## B9. What must go to the lab regardless

Expression, solubility and size-exclusion behaviour, affinity and kinetics, a specificity
panel, melting temperature, protease and serum stability, a structure of the complex,
in vitro immunogenicity and any pharmacokinetics.
