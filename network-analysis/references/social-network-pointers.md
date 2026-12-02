# Social network analysis pointers

Written for Biorouter. This is a short guide for when the network is of people, groups or
organisations: collaboration, communication, referral, contact tracing summaries, co-authorship.
The tools are the same as in the rest of the skill; the questions and the risks differ.

## Privacy and consent come first

A network of people is personal data even when each node is a code. Structure alone can identify a
person (a node with an unusual combination of ties), and a ranked list of named people by
"influence" can harm them. Before analysis:

1. Say what consent or approval covers the data and who may see the results. If the data are human
   subjects data and you do not know, stop and ask; `human-subjects-research-protocols` prepares
   the IRB side.
2. Work on pseudonymised or aggregated data. A participant-level clinical table goes through
   `phi-deidentification` first.
3. Report distributions, groups and positions, not named individuals, unless the people have
   agreed. Do not try to match nodes to real people across datasets.
4. Small groups and rare ties re-identify. Suppress or merge counts below a stated floor.

## Differences from molecular networks

- **Ties are chosen and unequal.** A tie can be reciprocal or one-way, strong or weak, and a
  survey tie ("name your three closest colleagues") is capped by the instrument. Cap effects show up
  as a degree ceiling that is not a property of the people.
- **Boundaries are a design decision.** Who counted as inside the network changes every
  measure. Report the boundary rule and how many ties crossed it.
- **Missing data are not random.** People who do not answer a survey, or whose messages were not
  archived, leave holes that bias degree and betweenness. A network built from respondents only
  describes the respondents.
- **Time matters.** A cumulative network over years joins people who were never in contact. Slice
  by window and say the width, or use a temporal model.
- **Context.** Two collaborators in a lab and two co-authors on a 400-author paper are not
  the same tie. Weight or filter by what the tie means.

## Measures that people use, and what they mean

| Idea | Measure | Reading |
|---|---|---|
| Visibility | degree, in-degree | how many ties, not how important |
| Brokerage | betweenness, constraint (structural holes) | who connects otherwise separate groups; depends on a shortest-path model of flow |
| Reach | closeness, k-step reach | speed to everyone under a spreading model |
| Cohesion | density, k-core, clique, transitivity | how tightly knit; the tie definition decides |
| Homophily | assortativity by attribute | whether similar people tie; needs a label-permutation null |
| Groups | communities, block models | an objective, so report stability |

Network homophily and contagion are confounded: people who tie are alike for reasons that
precede the tie, so a correlation between friends' outcomes does not show influence (Shalizi and
Thomas 2011). Causal claims need a design, not a measure.

## Where to go

- Build a network from text (co-mention, co-citation, who replies to whom): `social-science-text-as-data`
  to get the measurement, then `centrality-paths-and-communities.md` here.
- Bibliometric maps (co-citation, keyword co-occurrence): the same tools apply; a dedicated
  bibliometric skill is not part of this repository yet.
- Causal inference from observational network data: `causal-identification-gates`.

## References

- Shalizi CR, Thomas AC. Homophily and contagion are generically confounded in observational social
  network studies. Sociol Methods Res 2011;40:211-239. doi:10.1177/0049124111404820
