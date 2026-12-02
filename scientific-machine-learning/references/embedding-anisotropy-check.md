# Embedding anisotropy check

Adapted for Biorouter from the `embedding-anisotropy-check` skill in github/awesome-copilot (MIT; see
`LICENSE-UPSTREAM`). The guide text is rewritten here and the script is the upstream script with a header note.

Use this check before you report any cosine similarity computed over embeddings or transformer hidden states,
whether you produced the vectors or loaded them.

## Why the raw number misleads

Most sentence encoders and most hidden-state layers place every vector near one shared direction. Two unrelated inputs
can then score 0.6, 0.9 or 0.99. A matched pair at 0.9 proves nothing on its own, and a gap of 0.01 between two
conditions can be the whole signal or none of it. The check gives every comparison its own floor: the cosine that
unrelated pairs score in that same comparison.

## When it applies

- The same inputs through one model at two precisions, in two runtimes, or at two nearby layers. These share one
  coordinate space.
- A query and its passage, an image and its caption, or any paired evaluation inside one embedding space.
- Any sentence that calls a similarity high, says two conditions agree, or calls a small difference a null.

It does not apply to two independently trained models as they stand. A rotation of one space leaves its geometry
alone and changes every cosine against the other, and centring does not align two bases. Fit an explicit map first,
for example orthogonal Procrustes on a training split of paired rows, and compare the mapped rows. Or compare each
model's own within-space similarities.

## Procedure

1. Save the compared rows as two `.npy` arrays of shape `(n, d)`, row `i` of A paired with row `i` of B.
2. Choose where the centring means come from. The best source is a training split from the same domain, model and
   modality as the compared rows. A mean fitted on another domain mis-centres: it can leave part of the shared
   direction in place, remove too much, or add a direction of its own.
3. Run the script:

   ```bash
   python scripts/anisotropy_check.py A.npy B.npy --fit-a trainA.npy --fit-b trainB.npy
   ```

   Add `--shared` when A and B come from one model and one population, so both sides are centred by one mean.
   Without `--fit-a` and `--fit-b` the means are fitted on the compared rows themselves, and the `means` field of
   the output says so for each side.
4. Report side by side: the anisotropy of each side, the matched cosine against the floor before centring, the
   matched cosine against the floor after centring, and `partner_ranked_first` against its chance rate `1/n`.

## Reading the output

- `anisotropy` is the mean cosine between different rows of one side. It measures how much the rows share one
  direction, which is what centring removes. It does not detect every departure from isotropy: rows spread along one
  axis in both directions score near 0 and still give raw cosines of +1 and -1. A value near 0 means little mean
  direction to remove, not that a raw cosine can be read without its floor. Above about 0.3 the script warns that the
  rows cluster around a mean direction.
- `raw.floor` is what an unrelated pair scores here. A matched cosine means something only through its distance from
  this floor.
- `centred.gap_over_floor_sd` and `centred.cohens_d` say whether matched pairs separate from unrelated ones at all.
  When unrelated pairs all score alike, the floor has no spread, the first is `null`, and the plain `gap` is the
  figure to read.
- `partner_ranked_first` is the retrieval view of the same pairs. Centring can move a ranking either way, so report
  it both ways. If an index searches by raw cosine, report the raw reading, because centring changes the scoring
  function and does not replace evaluating the index as it runs.

## Worked example on invented data

`scripts/make_demo_embeddings.py` writes 200 invented pairs in 64 dimensions that share one strong direction, plus a
separate training population drawn the same way (seed 0):

```bash
python scripts/make_demo_embeddings.py demo
python scripts/anisotropy_check.py demo/A.npy demo/B.npy --fit-a demo/trainA.npy --fit-b demo/trainB.npy
```

| | matched | floor (unrelated rows) |
| --- | ---: | ---: |
| raw cosine | 0.7436 | 0.5814 |
| centred cosine | 0.3882 | 0.0023 |

The anisotropy is 0.580 on A and 0.582 on B, so before centring an unrelated pair already scores 78% of what a
matched pair scores. After centring the matched pairs sit 3.11 floor standard deviations above the floor, and the
partner ranks first for 58% of rows raw and 69% centred, against 0.5% by chance. A raw 0.74 looked like strong
agreement. The floor shows that most of it was the shared direction. These numbers come from invented data and are a
demonstration of the output, not a benchmark.

## Rules that go with the numbers

- Average the signed difference across seeds or items, then take the absolute value. Averaging absolute differences
  is biased upward, most when the gap is small relative to its noise.
- Give a gap with its spread and the smallest effect the test could have detected. An underpowered comparison is not
  a refutation, and the report should say which of the two it is (`comparing-runs.md`).
- Put the floor from the same comparison beside every result. A floor copied from another run, model or domain does
  not correct this one.
