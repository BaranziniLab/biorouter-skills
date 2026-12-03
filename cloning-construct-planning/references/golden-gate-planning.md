# Golden Gate planning

A Type IIS enzyme cuts outside its recognition site, so the overhang it leaves is set by the DNA
next to the site, and the site is designed to disappear from the finished product. Digestion and
ligation then run together in one tube. The planning work is making sure of three things: no part
carries an unwanted copy of the site, every junction has its own overhang, and the overhang set
ligates faithfully under the conditions the person will really use.

For the enzyme tools, the Type IIS site search and the domestication helpers, use
`restriction-golden-gate-assembly` in the `restriction-analysis` bundle. This page is the plan
around them.

## 1. Domestication, checked on the whole assembly

- Search every part, the vector backbone and each tail added by a primer for the assembly enzyme's
  recognition site on both strands, including across the ends of a circular piece.
- A part with an internal site is either domesticated (a silent change that removes the site) or
  the plan moves to another enzyme or to Gibson. A change inside a coding sequence must be checked
  to leave the protein unchanged, and the change is written down.
- Search the planned final product too. The assembly enzyme's site must be absent from the
  finished plasmid, or it will cut the product the way it cut the parts. In a notebook-style check
  the closing step is "the assembly enzyme does not cut the final construct".
- If the search could not finish (a size or work limit, an unreadable sequence), the answer is
  "not checked", not "no sites". See `restriction-cloning-rules.md`.

## 2. Overhang rules for a junction set

- Every junction has its own overhang, and no overhang is the reverse complement of another in the
  set. An overhang that is its own reverse complement (palindromic) can ligate to itself and is
  not used.
- Overhangs within a set should differ from each other at more than one position. Count a pair as
  a near-match when it differs at one position or can pair with a one-base mismatch, and say so.
- Keep the overhang at an in-frame junction compatible with the reading frame and with codons the
  person wants, and say what amino acid or stop it creates.
- Orientation matters. The two ends of a junction are two different 5' to 3' strings, and a score
  or a table must be read in the orientation of the assembly, not mirrored.
- Use the overhang length the enzyme gives: four bases for BsaI, BsmBI, Esp3I and BbsI, three for
  SapI, taken from the vendor sheet for the enzyme version in hand.

## 3. Ligation fidelity from data that matches the conditions

Fidelity says how likely each junction is to join to its intended partner rather than to another
end in the same tube. It is measured, not derived from sequence alone.

The method that this skill follows is the one published by Pryor et al. (2020): ligation events
were counted in one-pot reactions for every pair of overhangs, and the count of the intended
pairing is compared with the counts of all pairings that involve the same ends. For one junction in
a proposed set:

    junction fidelity = intended count / (intended count + counts of the other pairings
                        among the ends present in this assembly)

The fidelity of the whole set is the product of its junction values, which assumes the junctions
behave independently. Say that assumption out loud. Counts are counted in both orientations of a
pair, and a count table is read as published, never mirrored or averaged to fill a gap.

### Use a table only for the conditions it was measured under

The published data cover five conditions. Their descriptions below are taken from the recorded
metadata of the motif project at its pinned version and were not re-checked against the paper's
supporting tables here, so confirm them in the paper before relying on a row.

| Enzyme | Ligase and buffer | Cycling | Overhang length |
| --- | --- | --- | --- |
| BsaI-HFv2 | NEB Golden Gate enzyme mix, T4 ligase buffer | 37 and 16 degrees C, 5 minutes each, 30 cycles, then 60 degrees C for 5 minutes | 4 |
| BsmBI-v2 | NEB Golden Gate enzyme mix, T4 ligase buffer | 42 and 16 degrees C, 5 minutes each, 30 cycles, then 60 degrees C for 5 minutes | 4 |
| Esp3I | T4 DNA ligase, T4 ligase buffer | 37 and 16 degrees C, 5 minutes each, 30 cycles, then 60 degrees C for 5 minutes | 4 |
| BbsI-HF | T4 DNA ligase, CutSmart buffer with DTT and ATP | 37 and 16 degrees C, 5 minutes each, 30 cycles, then 60 degrees C for 5 minutes | 4 |
| SapI | T4 DNA ligase, T4 ligase buffer | 37 and 16 degrees C, 5 minutes each, 30 cycles, then 60 degrees C for 5 minutes | 3 |

All five were run in 20 microlitre reactions at 100 nM of each substrate.

Rules for using them:

- The data are counts of observed ligation events under these conditions. They are not calibrated
  probabilities and they do not transfer to other enzymes, ligases, buffers, concentrations or
  cycling. If the person's enzyme, ligase, buffer or cycling differs, report fidelity as
  "no matching data" and fall back to the design rules above.
- Never borrow a neighbouring enzyme's table because it is close.
- The counts themselves are not reproduced in this skill. Take them from the paper's supporting
  tables (CC BY 4.0, see `licences-and-sources.md`), or use a vendor tool built on them, and record
  which source and which table was read. A tool that returns a score without naming its table and
  conditions is not evidence.
- When no table matches, a sequence-distance ranking (how many positions differ between overhangs)
  may still help choose between candidate sets. It is a heuristic. Label it as one and never call
  it a probability or a percentage.
- A set can be ranked as a whole: compare candidate sets by their whole-assembly estimate, not by
  the best single junction.

## 4. Ordering and checking the plan

- Draw the junction order: part, overhang, part, overhang, ending with the vector junctions.
- For every junction write the overhang, the two sequences it joins, the in-frame effect if any,
  and the fidelity result with its condition or "no matching data".
- List the primer tails (see `primer-and-tail-rules.md`) so that every part has the recognition
  site on the correct side and the cut exposes the planned overhang.
- Plan the verification before ordering anything: which diagnostic digest or colony PCR band sizes
  mean success, and which read covers each junction (see `construct-verification.md`).

## Hand-over

End with: the enzyme and conditions assumed, the domestication result and what was not checked,
each junction's fidelity result or the absence of matching data, the independence assumption, and
the fallback if the first assembly fails.
