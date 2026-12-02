# Phase 4: claims

Claim hierarchy, fallback and antecedent-basis practice follow wanshuiyin's ARIS claims drafting skill and its claims template; the biomedical claim forms, the corrected EP rule and the data rule are new. Claims define legal scope; everything else supports them. The attorney decides the final claims.

## Principles

- Draft independent claims first, then dependent claims that act as fallbacks. An independent claim should be as broad as the prior art and the disclosure allow, no broader and no narrower.
- Every element comes from the actual invention. Never write language the person has not supplied.
- Claims describe features (structure, composition, steps), not results to be achieved ("configured to achieve high accuracy"). A functional feature needs support in the specification for the whole scope (see Amgen v. Sanofi in `patentability.md`).
- A claim is one sentence. Use "comprising" (open) unless a closed list is intended on purpose ("consisting of" excludes unlisted elements; "consisting essentially of" excludes those that change the basic character).
- Antecedent basis: introduce an element with "a" or "an", then refer to it with "the". Define each relative term ("high", "about", "substantially") in the specification or drop it.
- Use one term for one thing throughout claims and specification.
- US practice: a claim in multiple dependent form refers to other claims in the alternative only (35 USC 112(e)). The USPTO base filing fee includes 20 total claims and 3 independent claims; extra claims add fees, so check the current schedule.
- Number claims continuously from 1. China numbers independent and dependent claims in one sequence as well.

## Hierarchy

1. Independent claim 1: the core features only, plus the minimum context.
2. A second independent claim in another category if the invention supports one (a composition and a method, a product and its use), each as broad as its own prior art allows.
3. Five to ten dependent claims per independent claim, each adding one real limitation: a preferred range, a specific sequence or embodiment, a variant, a use, a dose. Each is a fallback in a rejection. Do not stack cumulative limitations or repeat the parent.
4. Keep a table: claim, type, depends on, key limitation, what it adds over the closest prior art, and where the specification supports it (`assets/claims-worksheet.md`).

## Biomedical claim forms

- **Composition of matter.** A compound, nucleic acid, polypeptide, vector, cell or formulation, defined by structure or sequence. Markush groups define families by a core with variable groups; keep each alternative within what the specification enables. Sequences cited by SEQ ID NO need an ST.26 listing (`specification.md`).
- **Antibodies.** Define by the sequences of the complementarity-determining regions, a variable-region sequence, or the antigen and the epitope it binds. Claims defined only by function ("an antibody that binds target X") face the full-scope enablement problem in Amgen v. Sanofi; claim the embodiments the specification actually supports and keep functional genus claims for the attorney to decide.
- **Method of making.** Steps, reagents, conditions, with the product-by-process form only where the structure cannot be defined.
- **Method of treatment (US).** "A method of treating disease D in a subject in need, comprising administering a compound of formula I at a dose of ...". Allowed in the US (still subject to 35 USC 101 when the claim is a correlation or a natural-product use). Not available in Europe or China, where the forms below are used instead.
- **First and second medical use.** EPC Article 54(4) allows a known substance or composition to be claimed for use in a method excluded by Article 53(c) if that use is not in the state of the art; Article 54(5) allows a further, specific use of a known substance. EPO form: "Compound X for use in treating disease D". China commonly uses the form "use of X in the preparation of a medicament for treating D"; confirm current practice with the attorney.
- **Dosage regimens.** A dose, schedule, route or patient group as a limitation; their treatment as a basis for novelty differs by office. Flag them for the attorney.
- **Kits.** Components in a package with instructions, only where the combination is itself new.
- **Biomarker and companion diagnostic.** The marker, the sample, the measurement and the action taken on the result. Eligibility is the main risk in the US (Mayo; see `patentability.md`), and diagnostic methods practised on the body are excluded in Europe and China. Consider claims to the assay reagent, the kit, and a treatment method defined with the marker.
- **Cell lines and organisms.** Engineered cell lines and organisms defined by their genetic modification, and a deposit where the material cannot be described to be reproduced (`specification.md`).
- **Software and data methods.** Tie the method to a technical process and to specific steps; eligibility is a risk in the US and the EPC treats programs "as such" as not inventions (Article 52(2)).
- **Utility model (China).** Product shape or structure only, no methods; the attorney advises whether it fits.

## European two-part form

Rule 43(1) EPC says that, wherever appropriate, a claim has two parts: first the designation of the subject-matter and the technical features necessary for its definition that in combination form part of the prior art, then, after "characterised in that" or "characterised by", the features for which protection is sought. It is "wherever appropriate", not mandatory, and the Guidelines list cases where it is not suitable (for example a combination of known elements, or a claim that cannot be fairly split). The first part is the prior-art (preamble) part; only the second is the characterising portion. Rule 43(2) allows more than one independent claim in the same category only in listed situations. Reference signs in claims go in parentheses (Rule 43(7)). Draft in the US open form first; the attorney converts.

## Checking the draft

Run `python3 -I scripts/claims_lint.py claims.txt` on a text file of numbered claims. It reports non-continuous numbering, references to missing or later claims, "and" in multiple dependencies, more than 20 claims or 3 independent claims, claims with more than one sentence, relative terms, and "the X" phrases with no earlier "a X" in the claim or its parents. It is a heuristic, makes no network call and changes nothing; a clean run proves nothing about definiteness, support or patentability.

## Output

`CLAIMS.md` with independent and dependent claims, the worksheet table, and the open questions for the attorney (claims not supported yet, features that need data, forms to consider by country).
