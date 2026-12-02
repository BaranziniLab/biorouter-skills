# Choosing a cloning method

Pick the method from the project, not from habit. Write the choice and the reason into the plan.

## First questions

1. How many pieces join, and in what order? One insert into a cut vector, or several parts in a
   fixed order.
2. Must the junctions be scarless? A scar of a few bases may or may not be acceptable inside a
   coding sequence or between tags.
3. Is the insert or vector large, repetitive or very GC-rich? Those are hard for every method and
   are worth saying early.
4. Will the same parts be reused in many constructs? A standard part library points to Golden Gate.
5. What can the person verify afterwards, and how fast?

## Comparison

| Method | Good fit | Watch for |
| --- | --- | --- |
| Restriction and ligation | One or two pieces, sites already in the vector, a small part | Internal sites in the insert or vector, methylation blocking a cut, ends that re-ligate, scars at junctions |
| Golden Gate (Type IIS, one pot) | Several parts in a fixed order, scarless joins, reusable part libraries | Internal sites of the assembly enzyme in any part (domestication), overhang sets with poor fidelity, enzyme and ligase conditions that differ from the data used to score the set |
| Gibson (overlap assembly) | Pieces that can carry overlapping ends, joins that need no site at all | Repeats or hairpins inside overlaps, very small fragments, many fragments at once, overlaps that match more than one place |

## Decision order

1. If the pieces already carry usable, unique sites and one or two joins are enough, restriction
   and ligation is the simplest plan. Check the sites with `references/restriction-cloning-rules.md`.
2. If three or more parts must join in order, or the joins must be scarless and the parts will be
   reused, plan Golden Gate. Check domestication first. A part that cannot be domesticated, or an
   overhang set that scores poorly under the person's real conditions, moves the plan to Gibson.
3. If the pieces can be made with overlapping ends by PCR or synthesis and no enzyme site is wanted
   in the final product, plan Gibson.
4. Oligo pairs annealed into a cut vector suit very short inserts such as guides or linkers. Treat
   the vector ends exactly as in restriction cloning.

State a fallback. Most failed clonings are fixed by switching method or redesigning one junction,
and the person should know which one comes next.

## What to write down

- The chosen method, the one-line reason, and the fallback.
- The list of pieces with their sources and lengths.
- The enzymes, ligase, polymerase or assembly mix, with product names or catalogue numbers if the
  person has them. Leave a blank where the person has not said, rather than guessing.
- The host strain, the marker and the growth conditions the person plans to use.
