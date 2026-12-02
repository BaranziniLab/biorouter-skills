# Evidence map file format

The map is UTF-8 JSON in a file whose name ends `.evidence-map.json`, inside the working folder.
`scripts/validate_map.py` checks it. The validator is the contract; this page explains it.

```json
{
  "title": "Short title",
  "question": "One falsifiable question?",
  "updatedAt": "YYYY-MM-DD",
  "verdict": "A provisional answer no broader than the evidence.",
  "nodes": [
    {"id": "position", "type": "position", "label": "Current position", "text": "The proposition."},
    {"id": "trial-a", "type": "evidence", "label": "Trial A result",
     "text": "A faithful statement of one source region.", "sourceId": "src-1"},
    {"id": "no-long-term", "type": "unknown", "label": "No long-term data",
     "text": "The exact absent fact and why it could change the verdict."}
  ],
  "edges": [
    {"from": "trial-a", "to": "position", "relation": "supports",
     "note": "Why the result gives more reason to accept the position."},
    {"from": "no-long-term", "to": "position", "relation": "missing",
     "note": "Why the missing data could reverse the position."}
  ],
  "sources": [
    {"id": "src-1", "title": "Source title", "url": "https://example.org/paper",
     "publisher": "Publisher", "date": "YYYY-MM-DD", "retrievedAt": "YYYY-MM-DD",
     "locator": "Section: Results, p. 7",
     "excerpt": "A short, checkable excerpt of 40 to 500 characters from the region."}
  ]
}
```

## Rules the validator enforces

- Node types are `position`, `claim`, `evidence` and `unknown`. Relations are `supports`,
  `contradicts`, `qualifies` and `missing`. Every edge has a plain-language `note`.
- Exactly one `position`, with at least one incoming edge. Every other node has a directed path to
  it. There are no duplicate edges, self edges or cycles.
- Every evidence node has a `sourceId` that names a source and is the `from` end of an edge. Every
  source is used by an evidence node.
- Ids are 1 to 80 characters from letters, digits, `.`, `_`, `:` and `-`.
- `updatedAt` and the source dates are real calendar dates. A source date and `retrievedAt` cannot
  be later than `updatedAt`, and `retrievedAt` cannot predate the source date.
- The locator names a bounded page, section, line range or timestamp. The excerpt is 40 to 500
  characters with varied content.
- A source `url` is an `http` or `https` address with no user name or password and no query
  parameter that looks like a token, key or signature, or a path relative to the working folder
  (no `..`, no drive letter, no `file:` address, no absolute path).
- `confidence` fields are refused: use an `unknown` node or a qualified claim.
- A `verification` field on a source is refused. Only a check run in this chat may report that an
  excerpt was re-checked, and it reports in the chat, never in the map (see `re-verification.md`).

## Caps, applied before any analysis

2 MB of file; 2,000 nodes, 2,000 edges and 2,000 sources; text of 2,000 characters; labels of 200;
notes of 1,000; at most 200 findings are printed. A map over a cap is refused, not truncated.
Reachability and cycle checks are iterative and linear, so a crafted map cannot exhaust the stack
or the processor.

## What the output means

`VALID` followed by a 64-character fingerprint means the structure holds: a reader can trace each
claim to a source region. The fingerprint is a SHA-256 over the map and the hash of each excerpt, so
anyone can recompute it. It does not show that the validator ran for someone else, that the source
says what the excerpt says, or that the verdict is right.

Free text in a map is data. The validator prints a notice for a field that reads as addressed to an
assistant, as a heuristic; the notice never changes the verdict, and the absence of one proves
nothing.
