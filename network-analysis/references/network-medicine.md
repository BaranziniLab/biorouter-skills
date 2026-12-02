# Network medicine: propagation, modules and proximity

Written for Biorouter from the published methods listed under References. Every computed result
here is a ranked hypothesis about one network release, not a finding about a patient or a drug.
Use it for research planning. It gives no treatment, dosing or prescribing advice.

Run the methods with `scripts/network_medicine.py`. Knowledge-graph questions (what is linked to a
disease, drug or gene in the lab's graph) go to the SPOKE extension, which has its own
credentials and terms; this skill does not query it and holds no credential.

## The idea in one paragraph

Genes and proteins that contribute to one disease tend to sit near each other in an interaction
network, and a drug acts on its targets, so a drug whose targets lie close to a disease's genes is a
candidate worth a look (Barabási, Gulbahce and Loscalzo 2011; Menche and colleagues 2015; Guney and
colleagues 2016). Everything below measures "near" in one network, and every one of those
measurements inherits the network's gaps and biases.

## Before any method: the three inputs

### 1. The network

Pick the network for the question and say its release and filters. Do not mix interaction types
silently.

| Source | What an edge is | Caveats to carry into the result |
|---|---|---|
| STRING | a functional association scored from several evidence channels (experiments, curated databases, co-expression, text mining, neighbourhood and others); a physical subnetwork exists | an edge need not mean physical binding; text-mined and predicted evidence follows what has been written about; the combined score is a confidence, not a distance; filter by a stated cut-off (for example high confidence) and report it |
| BioGRID | curated physical and genetic interactions from the literature | curation follows what was studied; genetic and physical edges mean different things, so choose one |
| IntAct | curated molecular interactions with evidence and a confidence score | same curation bias; read the score definition |
| HuRI and other systematic binary maps | pairs found by one assay run across a large search space | not driven by what the literature favours, but one assay, in one cell system, with its own false negatives |
| Pathway databases (Reactome, KEGG and similar) | membership in curated pathways or reactions | densely connected by construction; module and clustering tests on them measure the curation |
| A knowledge graph (SPOKE) | typed relations among many entity kinds | not a protein interaction network; use the extension, and keep typed edges typed |

Standing caveats, true of all of them:

- **Study bias.** Well-studied genes have more recorded interactions. Hubs are often well-studied
  genes. A method that rewards proximity to hubs rewards fame. This is why every script here
  reports a null built from degree-matched random sets.
- **Incompleteness.** The human interactome is far from fully mapped. Absence of a path or a
  link is weak evidence, and a "module" can break into pieces only because links are missing
  (Menche and colleagues 2015).
- **No context.** Most networks have no tissue, cell type, disease state, isoform or timing. A pair
  that never meets in the relevant tissue still appears connected. Restricting to genes expressed in
  the tissue is possible, but it needs expression data of its own, and its threshold is a choice.
- **No direction or sign**, in most of them. Activation, inhibition and complex membership are not
  the same thing.
- **Identifier loss.** Mapping between symbols, Entrez, Ensembl and UniProt drops and duplicates
  genes. Report how many seeds and targets did not map, and map once, with a recorded table.
- **Terms differ and change.** Each database has its own licence and citation request. Read the
  current terms for the release you use before redistributing a derived network, and cite the
  database and its version.

### 2. The seeds

Seeds are the genes you start from (disease genes, a GWAS-derived list, differentially expressed
genes, a drug's targets). The result can be no better than the list. Record where it came from and
when. A locus-to-gene assignment from a GWAS is itself uncertain. Seeds from the same source as the
network (a disease annotation derived from the same literature) can make a module look real for a
circular reason. Report the seeds that fell outside the network or its largest component; the
scripts list them.

### 3. The question

Say which of these you are asking, because each has its own method:

| Question | Method |
|---|---|
| Which other genes look like the seeds, from their position in the network | propagation, random walk with restart |
| Do the seeds form a connected neighbourhood more than chance | module test (largest connected component) |
| Is this drug's target set close to the disease seeds | network proximity |

## Network propagation and random walk with restart

A random walker starts at a seed (chosen with equal probability among seeds), moves to a random
neighbour, and at each step returns to a seed with probability `r`. The long-run visiting
probability of each node is its score. In matrix form, with a column-stochastic transition matrix
`W` and a start vector `p0` that is uniform over the seeds:

    p = (1 - r) W p + r p0

(Köhler and colleagues 2008; Vanunu and colleagues 2010; Cowen and colleagues 2017 review the
family.) What matters in practice:

- **The restart probability `r`** sets how far the walk reaches. Large `r` stays near the seeds;
  small `r` spreads across the network and drifts to hubs. There is no universal value. Run a few
  (for example 0.2, 0.5 and 0.8) and report how much the top of the list changes.
- **Normalisation.** Column normalisation lets probability pile up on high-degree nodes. A symmetric
  normalisation `D^-1/2 A D^-1/2` damps that. Say which you used. The script offers both
  (`--normalization column|symmetric`).
- **Seeds are excluded from the ranking** you report; they are in it by construction.
- **Degree bias is the main failure.** Raw scores favour hubs. The script gives, for each of the top
  nodes, a z score and an empirical p against degree-matched random seed sets of the same size.
  Report those beside the raw score, not the raw score alone. The per-node p values are not
  corrected for the number of nodes ranked.
- **Weights** can be used as transition strengths (`--weighted`) when they are similarities. They
  are not distances here.
- **Validate on your own seeds.** Leave one seed out in turn, run the walk from the others, and see
  where the held-out seed lands among all other nodes; compare with ranking by degree alone
  (`--loo`). If the walk does not clearly beat degree, it has told you little for this seed set
  and network. With few seeds, a leave-one-out percentile is noisy; report the spread and do not
  quote a single AUC to two decimals.
- **Direction of reasoning.** A high score is nearness to the seeds. It does not say the node is
  causal, that the disease is mediated through it, or that it is druggable.

```bash
python3 -I scripts/network_medicine.py rwr network.tsv --seeds seeds.txt --restart 0.5 \
    --normalization symmetric --top 30 --n 500 --loo --out rwr_r05.json
```

## Disease modules

If the seeds' products work together, they should connect to each other in the network more than
degree-matched random genes do. `network_medicine.py module` computes the size of the largest
connected component formed by the seeds (using only edges among them) and compares it with
degree-matched random sets of the same size. Read it with these points in mind:

- A small component is not evidence against a module: missing edges break real modules.
- A large component can come from well-studied or well-curated seeds.
- It tests connection of the seed set as given, not whether the seed set is the right set.
- Algorithms that grow a module from seeds by adding neighbours that connect to the seeds more than
  expected (DIAMOnD, Ghiassian, Menche and Barabási 2015, and later methods) are hypothesis
  generators. Their added genes need the same degree-bias care, and the module's size depends on the
  network's completeness. If you use one, run it with its own tool, record its parameters and
  apply the null checks above to its output.
- Community detection on the whole network and then asking whether the seeds fall in one
  community is a different, weaker test, because the communities came from the same edges
  (see `centrality-paths-and-communities.md`).

## Network proximity of a drug to a disease

The closest distance from a drug's targets `T` to disease genes `S` is

    d_c(S, T) = mean over t in T of ( min over s in S of d(s, t) )

where `d` is the shortest-path length in hops (Guney and colleagues 2016). The same value is
computed for random target sets and random disease sets matched to each original node by degree,
and the observed distance is turned into a z score and an empirical p against them.
`network_medicine.py proximity` does this on the largest connected component with degree bins whose
minimum size is stated.

- **Say the bin size.** Degree matching needs enough nodes per bin to draw from; the script's
  default scales with the network and is capped at 100, and it widens to neighbouring bins when a
  bin runs out.
- **Hop counts ignore weights.** Edge scores are not distances.
- **Drug targets are a list too**: their source, their evidence (binding assay versus annotation)
  and their completeness shape the answer. Off-target and tissue-specific actions are mostly
  missing from them.
- **Many drugs are many tests.** An empirical p from `n` random sets cannot go below `1 / (1 + n)`,
  so a screen of hundreds of drugs needs thousands of sets, and a stated multiple-testing correction
  or a plain statement that results are exploratory.
- **Do not borrow cutoffs.** A z score threshold from a paper belongs to that paper's network,
  seeds and null. State your own threshold and why.
- **Closer is not effective.** Proximity can come from shared hubs, shared pathways or both lists
  being well studied. Use it to order candidates for review by someone who knows the biology and
  the drug, and take any candidate to literature, experimental and clinical review before any claim.

## Report checklist

Put these in the methods or the figure legend:

1. Network, release or date, edge type, evidence cut-off, identifier system, and the number of
   nodes and edges before and after filtering and restriction to the largest component.
2. Seed and target lists with their source and date, the counts, and how many fell outside the
   network.
3. Method and parameters: `r`, normalisation, weights, bin size, number of random sets, seed.
4. The null and what it keeps. State that the null keeps degree only and does not model study bias
   beyond degree.
5. Raw statistic, z, empirical p with the smallest possible p, and the correction used.
6. A sensitivity result: another restart value, another network or cut-off, or leave-one-out.
7. A plain statement that the output is a ranked hypothesis.

## What to hand off

- Knowledge-graph questions about a gene, disease or drug: SPOKE extension.
- Enrichment of a gene list in pathways or ontology terms: `pathway-analysis`.
- Building a co-expression or regulatory network from data: `gene-regulatory-networks`.
- Individual patient data: de-identify first with `phi-deidentification`; this skill is about
  networks of genes, proteins and drugs, not about individual patients.
- A request that aims at harm: stop; see `dual-use-review.md`.

## References

- Barabási A-L, Gulbahce N, Loscalzo J. Network medicine: a network-based approach to human
  disease. Nat Rev Genet 2011;12:56-68. doi:10.1038/nrg2918
- Köhler S, Bauer S, Horn D, Robinson PN. Walking the interactome for prioritization of candidate
  disease genes. Am J Hum Genet 2008;82:949-958. doi:10.1016/j.ajhg.2008.02.013
- Vanunu O, Magger O, Ruppin E, Shlomi T, Sharan R. Associating genes and protein complexes with
  disease via network propagation. PLoS Comput Biol 2010;6:e1000641. doi:10.1371/journal.pcbi.1000641
- Cowen L, Ideker T, Raphael BJ, Sharan R. Network propagation: a universal amplifier of genetic
  associations. Nat Rev Genet 2017;18:551-562. doi:10.1038/nrg.2017.38
- Menche J, Sharma A, Kitsak M, Ghiassian SD, Vidal M, Loscalzo J, Barabási A-L. Uncovering
  disease-disease relationships through the incomplete interactome. Science 2015;347:1257601.
  doi:10.1126/science.1257601
- Ghiassian SD, Menche J, Barabási A-L. A DIseAse MOdule Detection (DIAMOnD) algorithm derived from
  a systematic analysis of connectivity patterns of disease proteins in the human interactome.
  PLoS Comput Biol 2015;11:e1004120. doi:10.1371/journal.pcbi.1004120
- Guney E, Menche J, Vidal M, Barabási A-L. Network-based in silico drug efficacy screening.
  Nat Commun 2016;7:10331. doi:10.1038/ncomms10331
- Luck K, Kim D-K, Lambourne L, et al. A reference map of the human binary protein interactome.
  Nature 2020;580:402-408. doi:10.1038/s41586-020-2188-x

## Related files

- `null-models.md` for degree-matched sets and p values
- `dual-use-review.md`
- `../scripts/network_medicine.py`
