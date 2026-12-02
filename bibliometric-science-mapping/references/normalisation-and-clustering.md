# Normalisation, clustering and what a map can show

## Relations between items

| Map | Unit | Link between two units |
|---|---|---|
| Direct citation | works | one cites the other |
| Bibliographic coupling | works | they cite the same references (looks backward, fixed when published) |
| Co-citation | works or authors | later works cite both (changes as citations accrue) |
| Keyword co-occurrence | terms | appear in the same record |
| Co-authorship | authors or institutions | share a paper |

Coupling suits recent work, since it needs no citations yet. Co-citation reflects how later authors
see the base of a field and needs time. Keyword maps depend on the vocabulary and the thesaurus.
Direct citation is the most literal and the sparsest.

## Normalising link strength

Raw counts make frequent items dominate. Normalise the link between items i and j with c as
their joint count and w_i and w_j as their own counts:

| Measure | Formula | Reads as |
|---|---|---|
| Association strength | c / (w_i w_j) | observed against the joint count expected if the two were independent, up to a constant; favours specific links between less frequent items |
| Salton (cosine) | c / sqrt(w_i w_j) | geometric mean; moderate balance |
| Jaccard | c / (w_i + w_j - c) | share of records with either that have both |
| Inclusion | c / min(w_i, w_j) | highlights a small term wholly inside a large one |

Association strength is proportional to the measure van Eck and Waltman use for VOS mapping
(they define it with a constant factor that does not change rankings). Do not compare values
between files. `bibmap.py cooccur` prints Salton, Jaccard and association strength together so the
choice can be shown to matter or not matter.

Set a minimum count before building a network, and report it. Items below it are unobserved,
not absent.

## Clustering and resolution

Cluster algorithms (modularity-based methods such as Louvain or Leiden, walktrap, VOS clustering)
take a resolution parameter. Higher resolution gives more, smaller clusters.

1. Run a sweep, for example five resolutions, and plot the number of clusters and the
   size of the largest.
2. For each resolution, rerun with different random seeds. Report the share of items that stay
   together (for instance an adjusted Rand index between runs).
3. Report the resolution you chose and why. Show one finer and one coarser map in the supplement.
4. Name clusters from the highest association-strength terms and from reading titles of the
   most central records, not from the colours of a layout.
5. Treat very small clusters and singleton items as unclassified.
6. A cluster is a statement about this network, not a discipline. The same data can be split
   several defensible ways.

## Layouts

Two-dimensional layouts (force-directed, VOS, multidimensional scaling) place items to show
relatedness. Distances across the whole map are not reliable, axes mean nothing, and rotating or
reflecting a map changes nothing. Run the layout twice; if neighbourhoods change, say so.

## Empty space is not a gap

A blank region between clusters, or a cluster with few items, can come from any of:

- the query missing a neighbouring vocabulary;
- a database that does not index that literature;
- a minimum-count threshold that removed rare items;
- a layout that spreads out unrelated nodes;
- the real absence of work.

To call something a research gap, search for it directly in a second source and in full text,
read what exists, and describe the gap in words the evidence supports. Say "no records retrieved
by this query in this database" rather than "no research".

## Normalising citations

Citation counts depend on field, year and document type.

- **Field and age**: divide a work's citations by the mean for works of the same field, year and
  type (mean normalised citation score), or report its percentile in that group.
- **Small groups**: a mean from a few works is unstable. Set a minimum group size and report works
  in smaller groups as unnormalised.
- **Skew**: citations follow a very skewed distribution. Percentiles, medians or log scales
  describe it better than a mean.
- **Self-citation**: say whether you excluded it.
- **Window**: use a fixed citation window (for instance three years after publication) when
  comparing across years.
- The field classification matters. A classification by journal puts a paper in its journal's field;
  one by topic can move it. Say which.

`bibmap.py normcite` (with `--cites-column` naming one database's counts, never a mix) gives the ratio to the group mean, the percentile and the group size, and
leaves small groups blank.

## Burst detection

A burst is a term whose share of records rises sharply for some years. Kleinberg's method fits
a two-state model, a base rate and a higher rate, and finds the run of years where the higher
state explains the data better, with a penalty for switching state.

- Use the **share of records** each year, not raw counts, or growth of the whole database looks
  like a burst of every term. Best, use the database's yearly total as the denominator
  (`bibmap.py burst --totals`). With only the sample, a burst means a burst inside the sample.
- The scaling and the penalty change the result. Report both and show that the main finding holds
  across a few values.
- Require a minimum total count; a term seen three times can burst on noise.
- A burst can come from a new term for an old idea, a new indexing rule, or a conference or
  special issue, not only a new topic.
- The last year is incomplete; do not read its end as a collapse.

## Field growth

A rising count of records on a topic is not growth of the topic when the whole database is also
rising. Report:

1. the topic's yearly count;
2. the database's yearly total with the same filters (document type, language);
3. the topic's share, for instance per 10,000 records;
4. an index against a stated base year, with the base year's count so a tiny base does not exaggerate;
5. a flag on the latest year and on any year the database changed its coverage.

`bibmap.py growth` computes items 3 to 5 from a totals file and leaves a year blank, with a flag,
when its total is missing, instead of treating it as zero.

## Related documentation

- `data-sources-and-coverage.md`, `disambiguation.md`, `responsible-use-and-reporting.md`, `tools.md`
