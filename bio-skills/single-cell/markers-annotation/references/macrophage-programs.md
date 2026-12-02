# Macrophage program library

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF). Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

Adapted, in new wording and a new layout, from the macrophage reference documents of the CASSIA project (Elliot Yixuan Xie and colleagues, MIT licence; see `LICENSE-UPSTREAM`). The gene lists are marker-gene facts from the publications below, as those documents cite them; the source papers were not re-read for this file. Treat each program as a hypothesis to test with `active-evidence-annotation.md`, not as a fixed cell type.

Sources named by the CASSIA documents:

- Cheng and others, Cell 2021, doi 10.1016/j.cell.2021.01.010 (pan-cancer tumour-infiltrating myeloid cells).
- Mulder and others, Immunity 2021, doi 10.1016/j.immuni.2021.07.007 (conserved cross-tissue macrophage programs).
- Coulton and others, Nature Communications 2024, doi 10.1038/s41467-024-49885-8 (pan-cancer tumour-associated macrophage atlas).
- Li and others, Experimental and Molecular Medicine 2023, doi 10.1038/s12276-023-01115-9 (uveal melanoma macrophages).
- Li and others, Nature Communications 2024, doi 10.1038/s41467-024-50478-8 (pan-cancer myeloid atlas under checkpoint blockade).

These describe human data. Check each program before using it on mouse or another species, and note that tissue and disease change what is expected.

## Steps

1. Confirm macrophage or mononuclear phagocyte identity. Then pick a program.
2. Prefer a program name built from its marker genes (for example `SPP1/AREG`) over `M1` or `M2`. The M1 and M2 labels are a coarse bias at best; add them after the specific label if a reader needs them.
3. Name the state and the evidence, and add the paper's own cluster name only as a pointer, for example `APOE/TREM2 lipid-phagolysosomal TAM (Coulton 4_ICIMac2-like)`.
4. State doubt in the label when the program is stress-like, tissue-specific or prone to contamination.

## Identity gate

| Question | Genes that support it |
|----------|----------------------|
| Mononuclear phagocyte at all | CSF1R, CD68, LYZ, TYROBP, FCER1G, LST1, AIF1, ITGAM, CD14, MS4A7 |
| Macrophage rather than monocyte | APOE, APOC1, C1QA, C1QB, C1QC, RNASE1, FOLR2, CTSB, LIPA, GPNMB, ACP5, CD63, CD81 |
| Monocyte-like | FCN1, VCAN, S100A8, S100A9, S100A12, CCR2, CSF3R |
| Antigen presenting | HLA-DRA, HLA-DRB1, HLA-DPA1, HLA-DPB1, CD74 |
| Not myeloid (exclusion) | CD3D, CD3E, MS4A1, CD79A, EPCAM, KRT19, PECAM1 |

A cross-tissue macrophage signature reported by Mulder and others includes APOE, APOC1, C1QB, C1QC, RNASE1, ACP5, GPNMB, PLD3, CTSB, PLTP, CD9, PRDX1, CTSZ, DAB2, CD63, CD81, LIPA, GLUL, SLCO2B1, CREG1, LGALS3 and LAMP1. It helps to separate macrophages from classical monocytes and from dendritic cells.

## Tumour-associated and tissue programs

Confidence is the CASSIA documents' own rating of support across papers, not a measurement made here.

| Program | Core genes | Confidence | Main pitfall |
|---------|-----------|------------|--------------|
| SPP1/AREG inflammatory angiogenic | SPP1, AREG, EREG, CXCL1, CXCL2, CXCL3, CXCL8, CCL20, IL1B, TIMP1, SOD2, IL1RN, MMP9, VEGFA | high | SPP1 alone is not enough; need macrophage background and a co-program |
| APOE/TREM2 lipid-phagolysosomal | TREM2, APOE, APOC1, GPNMB, LIPA, CTSD, LGMN, PLA2G7, ACP5, PLD3, PSAP | high | Do not merge into resident-like FOLR2 cells when TREM2, GPNMB and LIPA dominate |
| AREG/THBS1 angiogenic remodelling | AREG, THBS1, EREG, NAMPT, ZNF331, IL1B, GPR183, NR4A3, G0S2, BTG1 | medium to high | Overlaps SPP1/AREG; keep this label when THBS1 and NAMPT lead and SPP1 or the chemokine block is weak |
| FOLR2/SELENOP resident-like iron handling | FOLR2, SELENOP, SLC40A1, F13A1, STAB1, RNASE1, CD163, MRC1, LYVE1, DAB2, PLTP, LGMN | high | If HMOX1 and CD163 dominate, consider heme-iron; if C1Q and MHC genes dominate, consider the complement program |
| C1QC/C3 complement antigen presenting | C1QA, C1QB, C1QC, C3, APOE, APOC1, CD74, HLA-DRA, HLA-DPA1, HLA-DPB1, CX3CR1, PLD4, GPR34 | high | MHC genes can look like dendritic cells; macrophage markers (C1Q, APOE, CX3CR1) argue for macrophage |
| CXCL9/CXCL10 interferon-gamma response | CXCL9, CXCL10, GBP1, GBP5, STAT1, WARS1, SLAMF7, LGALS2, VAMP5, CALHM6, MMP9 | high | Separate from type I interferon by GBP, STAT1 and CXCL9 leading over ISG15, IFIT and MX1 |
| ISG15/IFIT type I interferon | ISG15, IFIT1, IFIT2, IFIT3, IFITM1, IFITM2, IFITM3, MX1, OAS1, OAS2, RSAD2, CXCL10, TNFSF10 | high | Interferon genes occur in many cells; require macrophage context |
| IFI27/APOE/C1Q interferon-lipid | IFI27, APOE, APOC1, C1QA, C1QB, C1QC, GPNMB, TREM2, A2M, FTL, NUPR1 | medium | A hybrid; use only when IFI27 is prominent without a full ISG block |
| IL1B/TNF inflammatory | IL1B, TNF, CXCL8, CXCL1, CXCL2, CXCL3, CCL3, CCL4, DUSP2, IER3, BCL2A1, NFKBIA | high | Overlaps SPP1/AREG; TNF with CCL3 and CCL4 favours this label, AREG, EREG and TIMP1 the other |
| HMOX1/SLC40A1 heme-iron handling | HMOX1, SLC40A1, HAMP, CD163, CCL18, LGMN, STAB1, SELENOP, CTSB, CTSL | medium to high | Often in bleeding or necrotic regions; separate from FOLR2 and TREM2 programs |
| Metallothionein stress | MT1G, MT1X, MT2A, MT1E, MT1H, MT1F, MT1M, MIF, SPP1, LDHA, LGALS1 | medium to high | Metallothioneins rise with stress in many cells; require macrophage context |
| Heat-shock stress | HSPA6, HSPA1A, HSPA1B, DNAJB1, HSPB1, BAG3, HSPH1, HSP90AA1, ZFAND2A, HSPD1, HSPE1, IER5 | medium | A state, often technical; if it spans many cell types, suspect dissociation |
| Proliferating | MKI67, TOP2A, STMN1, PCLAF, UBE2C, TYMS, CENPF, HMGB2, TUBB, H2AZ1 | medium | A layer on an identity, not a lineage; identity genes must come from elsewhere |
| Monocyte-like inflammatory | FCN1, S100A8, S100A9, S100A12, VCAN, LYZ, LST1, CCR2, IL1B, EREG, RETN, PLAC8 | medium | Without maturation genes, call it monocyte-like, not a mature macrophage |
| ECM-remodelling macrophage-like | COL1A1, COL1A2, COL3A1, SPARC, LUM, DCN, POSTN, BGN, MGP, SFRP2, CALD1 | ambiguous | The same genes mark fibroblasts; without PTPRC, LST1, TYROBP, C1Q, APOE or CD68, flag fibroblast or doublet as the leading alternative |

Paper cluster names the CASSIA documents give as pointers: SPP1/AREG is Coulton 6_SPP1AREGMac; APOE/TREM2 is 4_ICIMac2; AREG/THBS1 is 9_AngioMac; FOLR2/SELENOP is 1_MetM2Mac; C1QC/C3 is 2_C3Mac; interferon-gamma is 8_IFNGMac; IL1B/TNF is 10_InflamMac; heme-iron is 21_HemeMac; metallothionein is 11_MetalloMac; heat-shock is 5_StressMac; proliferating is 14_ProliMac; monocyte-like is 19_ClassMono; ECM is 18_ECMMac; IFI27 is Macro_IFI27 in Li 2024.

## Tissue modifiers

Use tissue to modify a call after the first-pass program, not to split the library.

| Tissue context | Genes that support it |
|----------------|----------------------|
| Alveolar (lung or lung metastasis) | FABP4, MARCO, PPARG, MCEMP1, MRC1, INHBA, RETN; mouse Siglecf |
| Lung interstitial | LYVE1, FOLR2, MRC1, CD163, SELENOP |
| Microglia (brain) | TMEM119, P2RY12, SALL1, CX3CR1, CSF1R |
| Border-associated | LYVE1, MRC1, CD163, FOLR2, MSR1 |
| Kupffer (liver) | CLEC4F, VSIG4, MARCO, TIMD4, CD5L |
| Peritoneal | GATA6, ICAM2, TIMD4 |
| Osteoclast-like (bone, giant cell) | CTSK, ACP5, MMP9, SIGLEC15 |

Do not call alveolar, Kupffer or microglial cells in a tissue where they cannot occur without saying why.

## Monocyte versus macrophage versus dendritic cell

- Monocyte-like genes lead (FCN1, VCAN, S100A8, S100A9, CCR2): monocyte-like or recruited cell.
- Macrophage genes lead (APOE, APOC1, C1Q, RNASE1, FOLR2): macrophage.
- Both strong: write a transition, such as monocyte-derived macrophage moving toward a resident-like state.
- Dendritic cell types (CLEC9A, XCR1 and BATF3 for cDC1; CD1C and FCER1A for cDC2; LILRA4, IRF7 and CLEC4C for pDC) are a separate lineage; a cluster with MHC class II genes but no macrophage genes belongs here first.

## Pitfalls

- C1QA, C1QB and C1QC are a macrophage and complement signal; they are not a plasma cell signal and not automatically anti-inflammatory.
- Interferon, heat-shock and cytokine programs appear in tumours, infection, autoimmune tissue and dissociation-stressed samples alike. Check other lineages in the same sample before calling one a macrophage subtype.
- Check for doublets before any hybrid label.

## Example labels

SPP1/AREG inflammatory angiogenic TAM; APOE/TREM2 lipid-phagolysosomal TAM; FOLR2/SELENOP resident-like iron-handling macrophage; C1QC/C3 complement antigen-presenting macrophage; CXCL9/CXCL10 interferon-gamma response macrophage; ISG15/IFIT interferon-stimulated macrophage; IL1B/TNF inflammatory macrophage; HMOX1/SLC40A1 heme-iron handling macrophage; COL1A1/SPARC ECM-remodelling macrophage-like state, with fibroblast and doublet caution.
