# Reference: DESeq2 1.42+, Rsubread 2.16+ (featureCounts), rtracklayer, ggplot2 3.5+ | Verify with packageVersion('DESeq2'); ?DESeq if installed releases differ.
# Differential m6A by counting reads on a fixed peak set and fitting an IP x condition INTERACTION in DESeq2.
# exomePeak2 was deprecated in Bioconductor 3.19 and is gone from 3.20, so this is the primary route, not the fallback.
# Effect-size filter (|log2FC| >= 0.5) AND FDR < 0.05 are non-negotiable per McIntyre 2020 *Sci Rep* 10:6590.
#
# Usage (real data):  Rscript differential_m6a.R samples.csv peaks.bed outdir
#   samples.csv columns: sample, condition (ctrl|treat), fraction (input|ip), bam   (plus batch / lot / patient if they vary)
#   peaks.bed: ONE merged peak set called on all IP libraries together (MACS3 with --keep-dup all, or MeTPeak), so every
#   sample is counted on the same intervals. Counting needs Rsubread (not installed by default).
# Self test on invented counts (no BAMs, no network):  Rscript differential_m6a.R --selftest

suppressPackageStartupMessages(library(DESeq2))

# counts: integer matrix, rows = peaks, columns = libraries. coldata: data.frame with rows named like the columns and
# factors condition (ctrl first) and fraction (input first). extra_terms: optional batch / lot / patient column names.
run_interaction <- function(counts, coldata, extra_terms = character(0)) {
    coldata$condition <- factor(coldata$condition, levels = c('ctrl', 'treat'))
    coldata$fraction  <- factor(coldata$fraction,  levels = c('input', 'ip'))
    design <- as.formula(paste('~', paste(c(extra_terms, 'condition', 'fraction', 'condition:fraction'), collapse = ' + ')))
    dds <- DESeqDataSetFromMatrix(countData = counts, colData = coldata, design = design)
    # IP and input libraries differ in composition by construction (the IP is enriched for peaks), so one median-of-ratios
    # size factor across both would mix the two. Estimate size factors inside each fraction, then hand them to DESeq2.
    sf <- numeric(ncol(dds))
    for (f in levels(coldata$fraction)) {
        i <- coldata$fraction == f
        sf[i] <- sizeFactors(estimateSizeFactors(dds[, i]))
    }
    sizeFactors(dds) <- sf
    dds <- DESeq(dds)
    # The interaction coefficient is the change in IP-over-input enrichment between conditions: expression change cancels.
    res <- results(dds, name = 'conditiontreat.fractionip')
    out <- as.data.frame(res)
    out$peak <- rownames(out)
    out
}

summarise_hits <- function(tab, lfc = 0.5, fdr = 0.05) {
    tab$significant <- !is.na(tab$padj) & tab$padj < fdr & abs(tab$log2FoldChange) > lfc
    tab$direction <- ifelse(tab$log2FoldChange > 0, 'up_in_treat', 'down_in_treat')
    cat('Tested peaks:', sum(!is.na(tab$padj)), '\n')
    cat('Differential (padj <', fdr, ', |log2FC| >', lfc, '):', sum(tab$significant), '\n')
    cat('  up in treat:', sum(tab$significant & tab$direction == 'up_in_treat'),
        ' down in treat:', sum(tab$significant & tab$direction == 'down_in_treat'), '\n')
    tab
}

if (identical(commandArgs(trailingOnly = TRUE)[1], '--selftest')) {
    set.seed(1)
    n_peaks <- 400; n_rep <- 3
    coldata <- expand.grid(rep = seq_len(n_rep), fraction = c('input', 'ip'), condition = c('ctrl', 'treat'),
                           stringsAsFactors = FALSE)
    coldata$sample <- with(coldata, paste(condition, fraction, rep, sep = '_'))
    rownames(coldata) <- coldata$sample
    base <- rgamma(n_peaks, shape = 2, scale = 100)                  # peak abundance in the input
    enrich <- rep(4, n_peaks)                                        # IP enrichment over input
    shift <- c(rep(2, 40), rep(0.35, 40), rep(1, n_peaks - 80))      # true enrichment change (first 80 peaks)
    expr_up <- c(rep(1, 80), rep(3, 40), rep(1, n_peaks - 120))      # expression-only change (must NOT be called)
    mu <- sapply(seq_len(nrow(coldata)), function(j) {
        m <- base * (if (coldata$condition[j] == 'treat') expr_up else 1)
        if (coldata$fraction[j] == 'ip') m <- m * enrich * (if (coldata$condition[j] == 'treat') shift else 1)
        m
    })
    counts <- matrix(rnbinom(length(mu), mu = mu, size = 30), nrow = n_peaks,
                     dimnames = list(sprintf('peak_%03d', seq_len(n_peaks)), coldata$sample))
    tab <- summarise_hits(run_interaction(counts, coldata))
    true_hit <- seq_len(n_peaks) <= 80
    found <- tab$significant[match(sprintf('peak_%03d', seq_len(n_peaks)), tab$peak)]
    cat('true differential peaks recovered:', sum(found & true_hit), '/ 80\n')
    cat('expression-only peaks wrongly called:', sum(found[81:120]), '/ 40\n')
    quit(status = 0)
}

args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 3) stop('usage: Rscript differential_m6a.R samples.csv peaks.bed outdir  (or --selftest)')
suppressPackageStartupMessages({library(Rsubread); library(rtracklayer); library(ggplot2)})
samples <- read.csv(args[1], stringsAsFactors = FALSE)
peaks <- import(args[2])
saf <- data.frame(GeneID = paste0('peak_', seq_along(peaks)), Chr = as.character(seqnames(peaks)),
                  Start = start(peaks), End = end(peaks), Strand = as.character(strand(peaks)))
# isStrandSpecific: 0 unstranded, 1 stranded, 2 reversely stranded; set it from the library protocol, not by guess.
fc <- featureCounts(files = samples$bam, annot.ext = saf, isPairedEnd = TRUE, nthreads = 8,
                    allowMultiOverlap = TRUE, isStrandSpecific = 0)
counts <- fc$counts
colnames(counts) <- samples$sample
coldata <- samples; rownames(coldata) <- samples$sample
tab <- summarise_hits(run_interaction(counts, coldata, extra_terms = intersect(c('batch', 'lot', 'patient'), names(samples))))
dir.create(args[3], showWarnings = FALSE, recursive = TRUE)
write.csv(tab, file.path(args[3], 'differential_peaks_all.csv'), row.names = FALSE)
write.csv(tab[tab$significant, ], file.path(args[3], 'differential_peaks_significant.csv'), row.names = FALSE)
volcano <- ggplot(tab, aes(log2FoldChange, -log10(padj), colour = significant)) + geom_point(alpha = 0.5, size = 0.8) +
    geom_vline(xintercept = c(-0.5, 0.5), linetype = 'dashed') + geom_hline(yintercept = -log10(0.05), linetype = 'dashed') +
    scale_colour_manual(values = c(`TRUE` = 'red', `FALSE` = 'grey60'), name = 'differential') +
    labs(x = 'log2 change in IP/input enrichment (treat vs ctrl)', y = '-log10 (FDR)',
         caption = 'Relative enrichment, not absolute stoichiometry. Validate top hits with GLORI / m6Anet / SAC-seq.') +
    theme_minimal()
ggsave(file.path(args[3], 'volcano.pdf'), volcano, width = 8, height = 6)
