# Primer and tail rules

The calculations of melting temperature, hairpins, dimers and specificity live in the
`primer-design` bundle (`primer-basics`, `primer-validation`, `primer-specificity`). This page
holds the rules a cloning plan adds around them. Starting values below are screening defaults, not
claims about any vendor's mix.

## Binding part of a primer

- Length about 18 to 28 bases, melting temperature about 60 degrees C within 3 degrees, GC content
  within 30 to 70 percent, a G or C within the last bases at the 3' end (a clamp), and no long
  homopolymer runs.
- Melting temperature depends on salt, primer concentration and the method. Report the method and
  conditions with the number, and tell the person to confirm it with the oligo vendor's own
  calculator and the polymerase's rules. A pair should have melting temperatures within a few
  degrees of each other.
- Check hairpins, self-dimers and cross-dimers of the whole primer, tail included. A tail can
  create structure that the binding part does not have.
- Check that the binding part matches the intended template once, and report anything else it
  matches in the template or the host genome the person names.

## Tails

- A restriction-cloning tail has a few extra bases at the 5' end before the site, because many
  enzymes cut poorly at the very end of a fragment. Six extra bases is a common starting point, and
  the vendor sheet for the enzyme gives the real requirement.
- A Golden Gate tail places the recognition site, a spacer base or bases and the planned overhang so
  that the cut exposes the overhang and removes the site. For a one-base spacer enzyme such as BsaI
  the pattern is extra bases, site, one spacer base, overhang, then the binding part. The spacer
  length differs by enzyme and is taken from the vendor sheet.
- An overlap tail copies the neighbour's end (see `gibson-overlap-rules.md`).
- Write each full primer as tail plus binding part, with both lengths and the order sequence.
- Do not state an enzyme's overhang, temperature or sensitivity from memory when writing a tail.
  Earlier tables in a public code base contained wrong statements about enzymes of this kind, and
  they were found only by a reviewer who checked each against a vendor sheet.

## Sequencing and colony PCR primers

- Prefer a primer from a standard set that reads across the junction, and place it so the region of
  interest falls inside the part of the read that can be trusted: reads are poor for roughly the
  first 30 to 50 bases and fall in quality after roughly 700 to 900 bases. A plan that assumes
  800 clean bases from the primer is too optimistic.
- Some commonly used sequencing primers, written 5' to 3'. Confirm each against the vector map
  before use, because vectors differ and a primer must exist in the vector in hand:

| Name | Sequence |
| --- | --- |
| T7 promoter | TAATACGACTCACTATAGGG |
| T7 terminator | GCTAGTTATTGCTCAGCGG |
| T3 | ATTAACCCTCACTAAAGGGA |
| SP6 | GATTTAGGTGACACTATAG |
| M13 forward (-20) | GTAAAACGACGGCCAG |
| M13 reverse | CAGGAAACAGCTATGAC |
| U6 forward | GACTATCATATGCTTACCGT |
| CMV forward | CGCAAATGGGCGGTAGGCGTG |
| BGH reverse | TAGAAGGCACAGTCGAGG |

- Choose the fewest primers that cover the whole region of interest on both strands, in the order
  the vector gives. Name any gap that needs a custom primer and design it with the rules above.
- Colony PCR uses one primer outside the insert and one inside, or two outside. Write the expected
  band size for the correct clone, for the empty vector and for any known wrong product, so the gel
  can tell them apart.

## Ordering

Before the person orders oligos or a synthesised fragment, note any step that needs the gate in
`biosecurity-dual-use-screening`. This skill does not check a sequence against any list and never
reports that a sequence "would pass".
