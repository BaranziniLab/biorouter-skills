# Tools for building the map

These are common tools for each step. This skill does not install any of them. If one is missing,
say what it is, what it needs and ask. Version numbers, menu names and function arguments change;
check the tool's own documentation for the version the person has.

| Tool | Kind | Use for |
|---|---|---|
| bibliometrix (R) and its Biblioshiny web app | R package | Import of Web of Science, Scopus, PubMed, Dimensions and others; descriptive tables; networks; thematic maps |
| VOSviewer | Desktop program | Co-authorship, co-citation, coupling and keyword maps with VOS clustering; good for exploring and for figures |
| CiteSpace | Desktop program (Java) | Burst detection, timelines, research fronts from Web of Science exports |
| networkx and similar (Python) | Library | Custom graphs, centrality, community detection when a tool does not offer what you need |
| `scripts/bibmap.py` | Bundled helper | Merge two exports, term co-occurrence with three normalisations, bursts, growth shares, normalised citations |

## bibliometrix in R

An illustration written for this guide, assuming the package is installed (it was not run when
writing it; check the current function arguments and network names in the package's documentation):

```r
library(bibliometrix)

M <- convert2df("scopus_export.csv", dbsource = "scopus", format = "csv")
res <- biblioAnalysis(M, sep = ";")
summary(res, k = 15)

# author keywords, counted by association strength and clustered with walktrap
kw <- biblioNetwork(M, analysis = "co-occurrences", network = "author_keywords", sep = ";")
networkPlot(kw, normalize = "association", n = 60, type = "kamada",
            cluster = "walktrap", Title = "Author keyword network")

# a thematic map of the same keywords, with the cut-offs written down beside the figure
tm <- thematicMap(M, field = "DE", n = 150, minfreq = 3, stemming = FALSE)
tm$map
```

Change the thresholds on purpose and keep the values you used; the picture depends on them.

The thematic map's quadrants (motor, basic, niche, emerging or declining themes) are descriptions
of clusters' centrality and density in this network. They do not tell which themes are important
or neglected. The package can also merge exports from two databases; read how it matches records
and check the overlap as in the merging section of `data-sources-and-coverage.md`.

## VOSviewer

1. Export records with cited references from the database.
2. Create a map from bibliographic data, choose the relation (co-citation, coupling,
   co-authorship, keyword co-occurrence), the counting method (full or fractional) and the minimum
   count.
3. Set the clustering resolution and record it. VOSviewer's default is one setting among
   several; the sweep in `normalisation-and-clustering.md` applies here too.
4. Save the map file and the thesaurus used so the figure can be rebuilt.

## CiteSpace

Use it for burst and timeline views from Web of Science data. Record the time slicing, the
selection criterion per slice and the burst parameters; they change the output.

## Python networks

A small citation or co-occurrence graph can be built in networkx from the edge files that
`bibmap.py cooccur` writes or from OpenAlex pulls. Centrality (PageRank, betweenness) describes
position in this network. Report it with the network's size, density and the share of items in the
largest connected component, and never as a measure of an author's worth.

## Related documentation

- `normalisation-and-clustering.md`, `openalex-recipes.md`
