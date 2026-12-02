# Gibson and other overlap assembly

Overlap assembly joins pieces whose ends share a stretch of identical sequence, with no enzyme
site needed in the final product. The planning is mostly about the overlaps and the ends of the
vector. The numbers on this page are typical working ranges to start a design. Take the exact
amounts, lengths and temperatures from the instructions of the assembly mix the person has.

## Design rules

1. **Linearise the vector cleanly.** Cut with enzymes whose sites are checked as in
   `restriction-cloning-rules.md`, or amplify the backbone by PCR. A PCR-amplified backbone needs
   a way to remove the template plasmid, for example a digest that cuts only the template, and the
   plan says which.
2. **Give every join an overlap.** A typical overlap is about 20 to 40 bases for two or three
   pieces. Longer overlaps help when many pieces join. Say the length chosen for each join.
3. **Make each overlap unique.** An overlap that matches elsewhere in the vector or in another
   piece can join the wrong ends. Check each overlap against the whole planned mixture, both
   strands.
4. **Avoid structure in overlaps.** Hairpins, long repeats, homopolymer runs and very high or very
   low GC content in an overlap lower the yield. Use the hairpin and dimer checks of the
   `primer-design` bundle on the overlap sequences, and report their result.
5. **Keep the junction sequence what you want.** The overlap is part of the final product. Write
   out the junction sequence and the reading frame across it.
6. **Mind small pieces.** Very short fragments are easy to lose in clean-up and may need a different
   plan, such as a longer overlap, extending a primer tail, or annealing oligos in place.
7. **Limit the piece count.** More pieces mean lower efficiency. If the plan needs many joins,
   consider assembling in two rounds, or consider Golden Gate for the ordered part set.

## Primers for overlap assembly

Each primer carries a 5' tail that matches its neighbour followed by the binding sequence for its
template. The binding part is checked with the primer rules in `primer-and-tail-rules.md`. The tail
is checked as part of the overlap above. Record both lengths for every primer.

## What to write down

- The pieces in order with lengths, and where each end comes from (PCR, digest, synthesis).
- The overlap sequence and length for every join, with its uniqueness and structure checks.
- The vector preparation and the way the template is removed.
- The expected product size and the diagnostic digest or colony PCR that distinguishes it from the
  empty vector and from a partial assembly.
- The mix, the amounts and the incubation, copied from the instructions of the mix in hand.
