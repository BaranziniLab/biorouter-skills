# Provenance and credits: Network Analysis

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Scientific Agent Skills by K-Dense Inc. (BSD-3-Clause).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/networkx` | version 1.4, taken 2026-12-01 | BSD-3-Clause; Copyright (c) 2025 K-Dense Inc. (the skill's SKILL.md gives its licence as '3-clause BSD license' and names no holder; the repository's LICENSE.md, under MIT, carries this copyright line) | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner | code, text: skills/networkx at the pinned commit (skill version 1.4): its method guidance and code recipes for building, converting, measuring, sampling and drawing graphs, rewritten as this item's SKILL.md, references/graph-construction-and-io.md, references/centrality-paths-and-communities.md, references/null-models.md, references/large-graphs.md and references/visualization.md | `SKILL.md`, `references/graph-construction-and-io.md`, `references/centrality-paths-and-communities.md`, `references/null-models.md`, `references/large-graphs.md`, `references/visualization.md` |  |

How each source asks to be cited:

- [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

Changes for Biorouter: Made by the Baranzini Lab (Wanjun Gu, UCSF) for its own text, scripts and tests. The K-Dense NetworkX method guidance (graph classes, import and export cautions, weights as distances, sampling and approximate measures, drawing, generators) was rewritten in Biorouter's words, reorganised into five references and its code recipes rewritten and run on invented data. Added: an analysis contract, a NetworkX 3.7 Leiden objective warning, community stability and null model methods with scripts, a network medicine track (random walk with restart, module test, proximity, leave-one-out check) with degree-matched nulls and database caveats, social network pointers, a dual-use review and four local scripts with tests on invented data.

Maintained in this repository: the copy is not resynced from its source.

## References

- [Network medicine: a network-based approach to human disease](https://doi.org/10.1038/nrg2918), by Albert-László Barabási, Natali Gulbahce and Joseph Loscalzo: the case for disease genes clustering in interaction networks, the frame of the network medicine track. Cite: Barabási AL, Gulbahce N, Loscalzo J. Network medicine: a network-based approach to human disease. Nature Reviews Genetics 2011;12:56-68. doi:10.1038/nrg2918.
- [Walking the Interactome for Prioritization of Candidate Disease Genes](https://doi.org/10.1016/j.ajhg.2008.02.013), by Sebastian Köhler, Sebastian Bauer, Denise Horn and Peter N. Robinson: random walk with restart on an interactome for ranking candidate disease genes. Cite: Köhler S, Bauer S, Horn D, Robinson PN. Walking the Interactome for Prioritization of Candidate Disease Genes. The American Journal of Human Genetics 2008;82:949-958. doi:10.1016/j.ajhg.2008.02.013.
- [Associating Genes and Protein Complexes with Disease via Network Propagation](https://doi.org/10.1371/journal.pcbi.1000641), by Oron Vanunu, Oded Magger, Eytan Ruppin, Tomer Shlomi and Roded Sharan: network propagation from seed genes, the family random walk with restart belongs to. Cite: Vanunu O, Magger O, Ruppin E, Shlomi T, Sharan R. Associating Genes and Protein Complexes with Disease via Network Propagation. PLoS Computational Biology 2010;6:e1000641. doi:10.1371/journal.pcbi.1000641.
- [Network propagation: a universal amplifier of genetic associations](https://doi.org/10.1038/nrg.2017.38), by Lenore Cowen, Trey Ideker, Benjamin J. Raphael and Roded Sharan: review of network propagation methods and why raw scores need degree care. Cite: Cowen L, Ideker T, Raphael BJ, Sharan R. Network propagation: a universal amplifier of genetic associations. Nature Reviews Genetics 2017;18:551-562. doi:10.1038/nrg.2017.38.
- [Uncovering disease-disease relationships through the incomplete interactome](https://doi.org/10.1126/science.1257601), by Jörg Menche, Amitabh Sharma, Maksim Kitsak and co-authors: disease modules, their separation, and the incompleteness of the interactome. Cite: Menche J, Sharma A, Kitsak M, Ghiassian SD, Vidal M, Loscalzo J, et al. Uncovering disease-disease relationships through the incomplete interactome. Science 2015;347:1257601. doi:10.1126/science.1257601.
- [A DIseAse MOdule Detection (DIAMOnD) Algorithm Derived from a Systematic Analysis of Connectivity Patterns of Disease Proteins in the Human Interactome](https://doi.org/10.1371/journal.pcbi.1004120), by Susan Dina Ghiassian, Jörg Menche and Albert-László Barabási: module growth from seed genes by connectivity significance, named as an outside method. Cite: Ghiassian SD, Menche J, Barabási AL. A DIseAse MOdule Detection (DIAMOnD) Algorithm Derived from a Systematic Analysis of Connectivity Patterns of Disease Proteins in the Human Interactome. PLOS Computational Biology 2015;11:e1004120. doi:10.1371/journal.pcbi.1004120.
- [Network-based in silico drug efficacy screening](https://doi.org/10.1038/ncomms10331), by Emre Guney, Jörg Menche, Marc Vidal and Albert-László Barabási: the closest-distance network proximity of drug targets to disease genes with degree-matched random sets. Cite: Guney E, Menche J, Vidal M, Barabási AL. Network-based in silico drug efficacy screening. Nature Communications 2016;7:10331. doi:10.1038/ncomms10331.
- [A reference map of the human binary protein interactome](https://doi.org/10.1038/s41586-020-2188-x), by Katja Luck, Dae-Kyum Kim, Luke Lambourne and co-authors: an example of a systematic binary interaction map, named in the interaction database caveats. Cite: Luck K, Kim DK, Lambourne L, Spirohn K, Begg BE, Bian W, et al. A reference map of the human binary protein interactome. Nature 2020;580:402-408. doi:10.1038/s41586-020-2188-x.
- [Specificity and Stability in Topology of Protein Networks](https://doi.org/10.1126/science.1065103), by Sergei Maslov and Kim Sneppen: degree-preserving edge swap randomisation of networks. Cite: Maslov S, Sneppen K. Specificity and Stability in Topology of Protein Networks. Science 2002;296:910-913. doi:10.1126/science.1065103.
- [Resolution limit in community detection](https://doi.org/10.1073/pnas.0605965104), by Santo Fortunato and Marc Barthélemy: the resolution limit of modularity. Cite: Fortunato S, Barthélemy M. Resolution limit in community detection. Proceedings of the National Academy of Sciences 2007;104:36-41. doi:10.1073/pnas.0605965104.
- [Performance of modularity maximization in practical contexts](https://doi.org/10.1103/PhysRevE.81.046106), by Benjamin H. Good, Yves-Alexandre de Montjoye and Aaron Clauset: the degeneracy of modularity maximisation. Cite: Good BH, de Montjoye YA, Clauset A. Performance of modularity maximization in practical contexts. Physical Review E 2010;81:046106. doi:10.1103/PhysRevE.81.046106.
- [Power-Law Distributions in Empirical Data](https://doi.org/10.1137/070710111), by Aaron Clauset, Cosma Rohilla Shalizi and M. E. J. Newman: fitting heavy-tailed distributions and comparing alternatives. Cite: Clauset A, Shalizi CR, Newman MEJ. Power-Law Distributions in Empirical Data. SIAM Review 2009;51:661-703. doi:10.1137/070710111.
- [Scale-free networks are rare](https://doi.org/10.1038/s41467-019-08746-5), by Anna D. Broido and Aaron Clauset: the rarity of scale-free networks in empirical data. Cite: Broido AD, Clauset A. Scale-free networks are rare. Nature Communications 2019;10:1017. doi:10.1038/s41467-019-08746-5.
- [From Louvain to Leiden: guaranteeing well-connected communities](https://doi.org/10.1038/s41598-019-41695-z), by V. A. Traag, L. Waltman and N. J. van Eck: the Leiden algorithm and connected communities. Cite: Traag VA, Waltman L, van Eck NJ. From Louvain to Leiden: guaranteeing well-connected communities. Scientific Reports 2019;9:5233. doi:10.1038/s41598-019-41695-z.
- [Homophily and Contagion Are Generically Confounded in Observational Social Network Studies](https://doi.org/10.1177/0049124111404820), by Cosma Rohilla Shalizi and Andrew C. Thomas: homophily and contagion are confounded in observational network studies. Cite: Shalizi CR, Thomas AC. Homophily and Contagion Are Generically Confounded in Observational Social Network Studies. Sociological Methods &amp;amp; Research 2011;40:211-239. doi:10.1177/0049124111404820.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: wrote it for Biorouter and adapted parts of it from the source

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND BSD-3-Clause.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
