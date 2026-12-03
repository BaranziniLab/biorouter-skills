# Array input rules for pharmacogenomic review

**What this is.** Rules for reading a consumer or research SNP-array file (23andMe, AncestryDNA, MyHeritage, a single-sample VCF from an array) before any star allele or phenotype group is derived from it. Research use only: nothing here produces an individual dose, a drug choice or a treatment change, and a real person's file belongs only in a chat on a private model.

**Where it comes from.** The rules adapt the input handling and the report limits of the ClawBio pharmgx-reporter skill and its shared genotype parser (Manuel Corpas and contributors, MIT, ClawBio at commit aff1e26a51ef; see Credits). Its dose-aware drug lines, drug buckets and single-drug mode are not carried over. Rules marked "added here" tighten what the source does.

## Why arrays need their own rules

An array reads a fixed list of positions. It never sees a structural variant, a repeat count or an allele that is not on the chip, and it reports a missing read as a quiet gap. A star-allele pipeline written for sequencing data will therefore turn "not looked at" into "normal" unless the input is checked first. Every rule below keeps that step from happening.

## The rules

| # | Rule | What to do |
|---|------|------------|
| R1 | Identify the format from the header, never from the file name alone | 23andMe: tab columns `rsid chromosome position genotype`. AncestryDNA: tab columns with `allele1` and `allele2`. MyHeritage: comma columns ending in `RESULT`. VCF: use the `GT` of the first sample. A `.gz` file and a UTF-8 byte-order mark are fine. If no header matches, stop and ask; do not guess a layout. |
| R2 | Call by rsID, never by coordinate | The position is used only to check the build (R3). Two files on different builds then give the same calls for the same rsIDs. |
| R3 | Check the build, and withhold every gene on a build that matches neither | Compare chromosome and position of the rsIDs in the table below with the file. A chromosome that disagrees is not a match. One unambiguous SNP is enough. GRCh37 and GRCh38 are both callable because calls are by rsID; say which one was found. No match on any of them, or a tie, is `unknown_build`: the file is remapped, corrupt or on another assembly, so its rsIDs cannot be trusted either, and every gene is Indeterminate. If no panel SNP carries a position, say the build was not asserted. |
| R4 | A missing read is not a reference read | Treat `--`, `00`, `0`, `0 0`, `.` and an empty field as missing. A panel SNP that is absent from the file is "not tested". Neither is `ref/ref`. |
| R5 | A partial call is missing (added here) | A two-allele call with one side missing, or a single letter on an autosome, is a partial no-call. The source's parser strips the dash and keeps the remaining letter. A single letter is valid only on X, Y and the mitochondrial genome. |
| R6 | Only A, C, G and T are alleles | `D`, `I`, `DD`, `II` and `DI` are the array's insertion or deletion codes, and ids that start with `i` are the vendor's own, not rsIDs. They cannot be matched against a SNP table. Mark them missing and say so. |
| R7 | Do not guess a strand (added here) | Check that every allele of a call belongs to the two alleles the table gives for that rsID. If not, the call is Indeterminate with the reason "allele not in table (strand, build or table problem)". Reading the strand from the letters is safe only for a SNP whose two alleles are not complements of each other. A homozygous call at an A/T or C/G SNP does not show its strand (AA on one strand is TT on the other); ask for the strand or stay Indeterminate. A heterozygous call at such a SNP reads the same on both strands. Where a gene's table is written on the gene strand (MTHFR and other minus-strand genes), convert only when the SNP is not palindromic. |
| R8 | The same rsID twice with different calls is a conflict (added here) | The source keeps whichever row came last. Treat the SNP as Indeterminate and report the rsID. |
| R9 | A chip cannot see structural or repeat alleles | CYP2D6 deletion, duplication and hybrid alleles, the UGT1A1\*28 TA repeat and the CYP3A5\*7 insertion are not assessable from SNP calls. A heterozygous call at a proxy SNP for one of them makes the gene Indeterminate. No such call does not make it normal. |
| R10 | Unphased pairs that change the answer are Indeterminate | Two heterozygous variants in one gene, at least one of them no-function, cannot be placed in cis or trans from array data. DPYD is the exception the guideline makes: two decreased or no-function variants are presumed to be on different copies, which can over-call and never under-calls. Say that the phase was presumed. |
| R11 | Coverage decides whether a gene is called | A gene is called with confidence only when every panel SNP for it was read. Report "n of m tested". Fewer than all is Indeterminate, unless the result cannot change (for example two alleles already found with one no-function). "No variant seen on the SNPs present" means exactly that, not "normal". |
| R12 | An unmapped diplotype is Unknown | A diplotype the table does not list is "Unknown (unmapped)", never Normal. |
| R13 | Every output carries a data-quality block | File format, build, number of rows read, panel SNPs found out of those asked, genes withheld and the reason for each, and the gene limits of R9. The block comes before any gene result. |
| R14 | Keep the file local | Do not send genotype rows, rsID lists for a person or the file to a public service. Public lookups take gene symbols and published variants only. |

## Build check table

These five rsIDs are the build panel. Positions were checked against Ensembl (GRCh38 and GRCh37 REST servers) on 2026-12-01.

| rsID | Chromosome | GRCh37 | GRCh38 | Marks |
|------|-----------|--------|--------|-------|
| rs4244285 | 10 | 96541616 | 94781859 | CYP2C19 \*2 |
| rs3892097 | 22 | 42524947 | 42128945 | CYP2D6 \*4 |
| rs1799853 | 10 | 96702047 | 94942290 | CYP2C9 \*2 |
| rs9923231 | 16 | 31107689 | 31096368 | VKORC1 -1639G>A |
| rs1801133 | 1 | 11856378 | 11796321 | MTHFR C677T |

`examples/array_input_checks.py` implements R3 to R8, R11 and the table above on in-memory lines. It prints no genotype and sends nothing.

## What is not carried over

- Per-drug AVOID, CAUTION and STANDARD buckets and the dose-aware recommendation lines of the source reporter. They are individual treatment text.
- Its single-drug lookup mode.
- Any instruction to run the source reporter on a real person's file. Its code was read as data and was not run.

## Credits

Adapted from the input handling and report limits of pharmgx-reporter and `clawbio/common/parsers.py` in ClawBio (https://github.com/ClawBio/ClawBio), commit aff1e26a51effc10286394f7e514ab392eb44ccc, MIT, Copyright (c) 2026 Manuel Corpas. Skill author: Manuel Corpas; the files carry commits by Cameron Lloyd and Jay Moore among others. The licence text ships in this bundle's LICENSE-UPSTREAM. Rewritten for Biorouter and checked against the CPIC and Ensembl sources named above. Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
