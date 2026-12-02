# The placeholder grammar and the key file

> **What this is.** The exact forms of a placeholder and of the key file, and the rules the restore script applies.
> **Status:** Current, for version 1.0.0.
> **Audience:** the person who keeps keys, and anyone who reviews the scripts.

## A placeholder

```
{{CTD-3f9a2c-PERSON-0001}}
```

- `CTD` marks the skill.
- `3f9a2c` is a random tag of six hexadecimal digits, made fresh for each file. It is also in the key and in the output file's name. A key from one file cannot restore an analysis of another, because the tags differ.
- `PERSON` is the type: PERSON, ORG, PLACE, ADDRESS, ZIP, DATE, AGE, PHONE, EMAIL, URL, IP, ID, SSN or TERM.
- `0001` counts from 1 within each type, in order of first appearance.

One exact value of one type is one placeholder, wherever it appears: `Jane Doe` and `Jane` are different values and get different placeholders, and the same `Jane Doe` twice gets the same one. A file that already holds the text `{{CTD-` is refused as an input, so a placeholder in an output can only be one the script wrote.

## The key file

A JSON file, mode 0600, created without overwriting anything (`O_EXCL`, never following a link) in the folder the person named, never in the output folder and never in synced storage:

```
{ "format": "ctd-key/1", "doc_tag": "3f9a2c", "placeholders_sha256": "<64 hex digits>",
  "created": "YYYY-MM-DD", "entries": [ { "placeholder": "...", "type": "PERSON", "original": "Jane Doe" } ] }
```

`placeholders_sha256` is the SHA-256 of the placeholder copy as written. The key holds every original value and is as sensitive as the source. Keep it where the source is kept; do not email or upload it.

## What `rehydrate.py` checks

1. The key has exactly these fields, a tag of six hexadecimal digits, and for each entry a placeholder that fits the tag and the type, a non-empty text value that does not itself contain `{{CTD-`, and no repeated placeholder. It belongs to the person and no other account can read it.
2. The placeholder copy hashes to `placeholders_sha256`.
3. Every placeholder in the analysis carries the key's tag, is in the key, and appears in the placeholder copy. A placeholder an assistant invented, or one from another file, stops the run.
4. The analysis holds at least one placeholder.

Then it replaces a placeholder only in prose, in one pass, so a restored value is never searched again. A placeholder inside a fenced or inline code span, a link or image target, a reference definition, a web address or an HTML tag is left as written and counted. Images are replaced by `[image not loaded: ...]`. A `<` that opens an HTML tag, in the analysis or in a restored value, is written `&lt;`. Whitespace around a placeholder is never touched. A mangled placeholder (the wrong case, spaces inside, the braces missing) is counted as a near miss and is not restored. The result is a plain-text file, `restored-<tag>.restored.txt`, 0600, created without overwriting.

Printed: counts only. Never a path, a value or a text.

## Why these choices

A short tag in each placeholder and a digest in the key make the pairing check mandatory and fatal, since numbering that restarts at 0001 in every file would make any key fit any analysis and put one patient's name into another's analysis. The key lives apart from the output because the output is the thing that goes to a model; the key must not travel with it. Nothing is overwritten, because rerunning a file with a different set of finds would make `PERSON-0001` mean someone else.
