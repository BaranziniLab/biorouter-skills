# Checking the output, and testing the skill

> **What this is.** How the person and the agent check a corrected copy, and how the skill itself is tested.
> **Status:** Current.
> **Audience:** the agent, the person and a maintainer.

## Checking a corrected copy

1. **Read the steps.** Each step of `apply_fixes.py` is `confirmed`, `skipped` or `failed`, decided by re-reading the output file. An alt text counts as confirmed only when the figure with that id in the output holds exactly that text, and a separate step confirms that no figure outside the plan changed.
2. **Audit the output** and compare with the first audit. The report's `audit_after` does this for the checks.
3. **Compare the pages.** Render the original and the copy and look for blank, shifted or missing pages. Pass the paths as separate arguments, never through a shell string:
   ```sh
   pdftoppm -r 50 -png "/path/in.pdf" "/private/folder/orig"
   pdftoppm -r 50 -png "/path/in-accessible.pdf" "/private/folder/copy"
   ```
   The scripts rewrite the whole file, and some viewers are stricter than others. Open the copy in the viewers the audience uses.
4. **Validate.** Run veraPDF (PDF/UA-1 profile) or PAC on the copy. Only a validator's pass supports a statement about PDF/UA, and the skill never writes the identifier for the person.
5. **Listen.** Open the copy in a screen reader (VoiceOver, NVDA or the one the audience uses) and read the first pages and every figure, in order.
6. **Read each alt text against its figure.**

## Testing the skill

The tests in `tests/` build their PDFs byte by byte from invented content (`make_fixtures.py`), so nothing real is read. Run them from the skill folder with the skill's own runtime:

```sh
"$RT_PY" -I -m unittest discover -s tests -v
```

They cover the audit's findings on a bad tagged file, a good file, an untagged one and image-only pages; hostile text (injection phrases, control characters, very long strings and tag names) printed cleaned and capped; a cyclic structure tree; password and owner-restricted encrypted files; symbolic links, shell-looking names and limits; the fix script's confirmed, skipped and failed steps; figure ids pointing at the right figure; refusal of identifier-shaped text; output rules (never over an existing file, a link or the input); an XML declaration in the metadata packet; and a static check that the scripts hold no network, shell or `eval` call. Breaking the figure lookup in a scratch copy makes the read-back steps fail, which is how the read-back was checked.

Not tested, and stated as limits: real-world files from Word, PowerPoint, LaTeX or Acrobat, which are larger and stranger than the fixtures; AES-encrypted files (the runtime has no crypto package); a validator run; and screen reader behaviour. The fixture font is a stub, not a real font program.

## Related documentation

- [checklist.md](checklist.md)
- [runtime.md](runtime.md)
