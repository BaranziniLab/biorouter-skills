# T-cell program library

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF). Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

Adapted, in new wording and a new layout, from the T-cell reference documents of the CASSIA project (Elliot Yixuan Xie and colleagues, MIT licence; see `LICENSE-UPSTREAM`). The gene lists are marker-gene facts from the publications below, as those documents cite them; the source papers were not re-read for this file. Treat each program as a hypothesis to test with `active-evidence-annotation.md`.

Sources named by the CASSIA documents:

- Szabo and others, Nature Communications 2019, doi 10.1038/s41467-019-12464-3 (healthy human T cells across tissues).
- Zheng and others, Cell 2017, doi 10.1016/j.cell.2017.05.035 (liver cancer T cells).
- Guo and others, Nature Medicine 2018, doi 10.1038/s41591-018-0045-3 (lung cancer T cells).
- Andreatta and others, Nature Communications 2021, doi 10.1038/s41467-021-23324-4 (cross-study tumour-infiltrating T-cell states).
- Zheng and others, Science 2021, doi 10.1126/science.abe6474 (pan-cancer T cells).
- Chu and others, Nature Medicine 2023, doi 10.1038/s41591-023-02371-y (pan-cancer T-cell atlas).
- Zemmour and others, Nature Immunology 2018, doi 10.1038/s41590-018-0051-0 (regulatory T-cell heterogeneity).
- Garner and others, Nature Immunology 2023, doi 10.1038/s41590-023-01575-1 (MAIT-cell diversity).

These describe human data; check them before using them on another species. Blood, lymphoid tissue, inflamed tissue and tumour differ in what is expected.

## Identity gate

Confirm T lineage before any subtype call.

- T lineage: CD3D, CD3E, CD3G, TRAC, TRBC1, TRBC2. Without these, look for NK, myeloid, B, endothelial, epithelial or stromal contamination.
- CD4 side: CD4, IL7R, CCR7, LTB, ANXA1, MAL, TCF7, LEF1.
- CD8 side: CD8A, CD8B, GZMK, CCL5, NKG7, PRF1.
- Do not call a subtype from CD4, CD8A, NKG7 or a cytotoxic gene alone. Monocytes can carry CD4 mRNA. NK cells share NKG7, GNLY, PRF1 and GZMB. Dendritic cells can show some CD8A. If LST1, FCER1G, S100A8, S100A9, FCN1, VCAN, TYROBP or C1Q genes dominate, resolve the myeloid question first.
- CD4 and CD8 mRNA are weak in droplet data; protein measurements (CITE-seq) are better evidence when present.

## State catalogue

| Program | Core genes | Main pitfall |
|---------|-----------|--------------|
| CCR7/TCF7 naive-like or central memory | CCR7, SELL, TCF7, LEF1, IL7R, LTB, MAL, NOSIP, PIK3IP1 | In tumour, TCF7 with PDCD1, TOX, XCL1 or CXCL13 points to precursor exhaustion instead |
| GZMK/CCL5 effector memory or pre-effector | GZMK, CCL5, CXCR3, DUSP2, CST7, IL7R, CD44, variable NKG7 | Not terminal effector unless GZMB, PRF1, GNLY and FGFBP2 are strong; not exhausted without a convincing checkpoint program |
| GNLY/PRF1/GZMB cytotoxic effector | NKG7, GNLY, PRF1, GZMB, GZMH, GZMA, CTSW, FGFBP2, KLRD1, KLRG1, CCL5 | NK cells share it; require CD3 and TCR genes and check NCAM1, KLRF1, FCGR3A, TYROBP, FCER1G |
| TOX/CXCL13 exhausted or dysfunctional CD8 | PDCD1, LAG3, HAVCR2, TIGIT, CTLA4, TOX, CXCL13, ENTPD1, LAYN, TNFRSF9, GZMB, PRF1 | PDCD1 alone is activation-compatible; CTLA4 and TIGIT also mark Treg; need several checkpoint genes plus TOX, CXCL13 or ENTPD1 |
| TCF7/PDCD1 precursor-exhausted | TCF7, LEF1, IL7R, SLAMF6, PDCD1, TOX, XCL1, CXCR5; lower HAVCR2 and cytotoxic genes | In blood, TCF7, LEF1 and IL7R mean naive or memory |
| CD69/ITGAE/CXCR6 tissue-resident memory | CD69, ITGAE, CXCR6, ITGA1, ZNF683, XCL1, XCL2; low SELL and S1PR1 | CD69 is also an early activation gene; require a residency gene; use as a suffix on CD4 or CD8 |
| FOXP3/CTLA4 regulatory | FOXP3, IL2RA, CTLA4, TIGIT, IKZF2, TNFRSF18, TNFRSF4, ENTPD1, RTKN2; low IL7R | Activated conventional CD4 cells can show FOXP3 or IL2RA briefly; combine several genes |
| CCR8 effector Treg | CCR8, TNFRSF18, TNFRSF4, TNFRSF9, LAYN, ENTPD1, IL1R2, BATF, MAGEH1 plus the Treg core | CCR8 alone is not enough |
| CXCR5/BCL6 follicular helper | CXCR5, BCL6, ICOS, PDCD1, TOX2, IL21, CD40LG, SH2D1A, MAF, BTLA | PDCD1 is shared with exhaustion; need CXCR5, BCL6, ICOS, IL21 or CD40LG and CD4 support; most plausible near B cells |
| Th1-like | TBX21, IFNG, CXCR3, CCR5, STAT1, CCL5, TNF | IFNG and CCL5 occur in cytotoxic CD8 and NK; avoid when cytotoxic genes dominate |
| Th17-like | RORC, IL17A, IL17F, CCR6, IL23R, KLRB1, RORA, IL22 | MAIT cells carry KLRB1, CCR6 and RORC; check SLC4A10, TRAV1-2 and ZBTB16 first |
| Th2-like | GATA3, IL4, IL5, IL13, CCR4, PTGDR2, HPGDS | Cytokine transcripts are sparse; GATA3 alone is weak |
| Interferon-stimulated | ISG15, IFIT1, IFIT2, IFIT3, IFITM1, IFITM3, MX1, OAS1, OAS2, RSAD2, STAT1, IRF7, IFI6 | Often sample-wide; a state, not a lineage |
| Proliferating | MKI67, TOP2A, STMN1, TYMS, UBE2C, PCLAF, CENPF, HMGB2 | A suffix on the best identity; needs CD3 or TCR support |
| Stress response | HSPA1A, HSPA1B, HSPA6, DNAJB1, HSP90AA1, HSPB1, BAG3, FOS, JUN, DUSP1 | Also dissociation or handling stress; if it spans lineages, treat as technical |
| Gamma-delta | TRDC, TRGC1, TRGC2, TRDV1, TRDV2, TRGV9, TRGV10; CD3 and TRAC may be low | One constant-region gene is noisy; use several |
| MAIT | KLRB1, SLC4A10, TRAV1-2, ZBTB16, RORA, RORC, IL18RAP, CCR6, CXCR6, DPP4, NCR3 | KLRB1 alone is not specific; MAIT cells can look cytotoxic or Th17-like |

Chu and others describe a pan-cancer stress-response state linked to weaker response to immunotherapy in their data. Read that as a hypothesis about a state, never as a prediction for a person.

## Quick distinctions

- CD3 genes with TRAC or TRBC: T lineage. Without them, check other lineages first.
- CCR7, SELL, TCF7, LEF1: naive-like or central memory, except in tumour with PDCD1, TOX or XCL1.
- GZMK, CCL5, CXCR3: effector memory or transitional.
- GNLY, PRF1, GZMB, NKG7: cytotoxic; separate CD8 T cells from NK cells.
- PDCD1, LAG3, HAVCR2, TOX, CXCL13, ENTPD1: dysfunctional tumour-infiltrating cells.
- FOXP3, IL2RA, CTLA4, TIGIT, CCR8: Treg, and effector Treg in tumour.
- CXCR5, BCL6, ICOS, IL21, CD40LG: follicular helper.
- CD69, ITGAE, CXCR6, ZNF683: residency program.
- TRDC, TRGC1, TRGC2: gamma-delta. KLRB1, SLC4A10, TRAV1-2, ZBTB16: MAIT.
- Proliferation and heat-shock genes are suffixes or cautions, not subtypes.

## Subset notes

- CD4 subsets: Treg is defined by stable FOXP3 with IL2RA, CTLA4 and TIGIT, and Tregs keep IL7R low. Transcription factors (TBX21, GATA3, RORC, FOXP3) are steadier evidence of helper subsets than cytokines.
- CD8 subsets: naive, effector (GZMB, PRF1), memory (central CCR7 and SELL, effector memory without them), resident memory (CD69 and ITGAE) and exhausted (PDCD1, LAG3, HAVCR2, TOX, CTLA4).
- Innate-like T cells: gamma-delta and MAIT, with NKT-like cells marked by CD3 plus KLRB1 and some NK genes.

## Example labels

CCR7/TCF7 naive-like CD4 T cell; GZMK+ effector-memory CD8 T cell; GNLY/PRF1 cytotoxic CD8 T cell; TOX/CXCL13 exhausted CD8 T cell; TCF7+ precursor-exhausted CD8 T cell; CD69/ITGAE tissue-resident memory T cell; FOXP3/CTLA4 regulatory T cell; CCR8+ effector Treg; CXCR5/BCL6 follicular helper T cell; ISG15+ interferon-stimulated T cell; MKI67+ proliferating T cell; TRDC+ gamma-delta T cell; KLRB1/SLC4A10 MAIT cell.
