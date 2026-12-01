# Phase 3: patentability

The matrices follow the novelty and combination method of wanshuiyin's ARIS patent novelty check. The legal statements are corrected and extended for biomedicine, and each is a pointer to check against the current text with the attorney. Patentability depends on the claim as drafted, the country and the evidence; this phase lists strengths and risks.

## Order of questions

1. Is the subject matter eligible?
2. Is it new (novelty)?
3. Is it non-obvious or does it involve an inventive step?
4. Is it useful or industrially applicable, and is the disclosure sufficient and the claim supported?
5. What do grace periods and deadlines allow?

## 1. Eligibility

**United States, 35 USC 101.** Laws of nature, natural phenomena and abstract ideas are not eligible. The Supreme Court applies a two-step test: is the claim directed to such a judicial exception, and if so, does it add significantly more than the exception (Mayo Collaborative Services v. Prometheus Laboratories, 566 U.S. 66 (2012); Alice Corp. v. CLS Bank International, 573 U.S. 208 (2014)). Isolated naturally occurring DNA is not eligible, while cDNA is (Association for Molecular Pathology v. Myriad Genetics, 569 U.S. 576 (2013)); a human-made microorganism is eligible (Diamond v. Chakrabarty, 447 U.S. 303 (1980)). Risk areas for biomedical filings: diagnostic correlations and biomarkers, natural products and isolated natural molecules, and data-processing or AI methods. The USPTO's manual of patent examining procedure, section 2106, explains how examiners apply the test. Methods of treatment are eligible in the US.

**European Patent Convention.** Article 52(1) requires an invention that is new, involves an inventive step and is industrially applicable; Article 52(2) lists things not regarded as inventions as such (including discoveries, scientific theories, mathematical methods, programs for computers and presentations of information). Article 53(a) excludes inventions contrary to public order or morality, and Article 53(b) plant and animal varieties and essentially biological processes for producing them (Rule 28 EPC adds limits for biotechnological inventions). Article 53(c) excludes methods for treatment of the human or animal body by surgery or therapy and diagnostic methods practised on the human or animal body; this does not apply to products, in particular substances or compositions, for use in those methods. Consequences: method-of-treatment claims are not available in Europe, and claims to a substance for use in treatment are.

**China, Patent Law (as amended in 2020).** Article 25 excludes scientific discoveries, rules and methods for mental activities, methods for the diagnosis or treatment of diseases, animal and plant varieties (their production methods can be protected), and some other categories. Article 26, paragraph 5 requires an application on an invention that relies on genetic resources to state the direct source and the original source of the resources, or give the reason if the original source cannot be stated. Practice on medical-use claims differs from the EPO; ask the attorney.

## 2. Novelty: anticipation matrix

A claim is not new if a single reference discloses every element of it, explicitly or inherently. Draft two or three preliminary independent claims (use `claims.md`), then fill a table: one row per claim element, one column per close reference, each cell "yes" with the passage and location, "no", or "unclear".

| Claim element | Ref 1 | Ref 2 | Ref 3 |
|---|---|---|---|
| Element A | yes, p. 3 lines 4 to 9 | no | unclear |

Verdict per reference per claim: anticipated (every element present) or not anticipated (at least one element missing). Research novelty ("has anyone published this?") is not patent novelty ("does one reference disclose each element of this claim?"), and the second is judged claim by claim.

Disclosure counts when it is available to the public before the date that matters: in the US the effective filing date (35 USC 102(a)(1)); at the EPO the date of filing or priority (Article 54 EPC); in China the date of filing or priority (Article 22). Earlier filed but later published applications also count against novelty (35 USC 102(a)(2); Article 54(3) EPC, which is not used for inventive step; the Chinese equivalent in Article 22).

## 3. Inventive step: combination matrix

If a claim is new, ask whether it would have been obvious.

- **US, 35 USC 103.** Obviousness is judged on the factual inquiries in Graham v. John Deere Co., 383 U.S. 1 (1966): the scope and content of the prior art, the differences from the claim, the level of ordinary skill and objective indicia such as commercial success, long-felt need and unexpected results. KSR International Co. v. Teleflex Inc., 550 U.S. 398 (2007), rejected a rigid teaching-suggestion-motivation test: a combination of familiar elements by known methods that yields predictable results is likely obvious, and a single reference can render a claim obvious. A rationale for combining need not appear in the references.
- **EPO, Article 56.** The problem-solution approach (Guidelines for Examination, Part G, Chapter VII): choose the closest prior art; find the differences from the claim; define the objective technical problem solved by those differences; ask whether the skilled person, starting from the closest prior art and the problem, would have arrived at the claimed solution (the could-would question). How data produced after filing is treated differs by office; ask the attorney, and put the data you have into the application.
- **China, Article 22(3) and the Guidelines for Patent Examination, Part II, Chapter 4.** Three steps: determine the closest prior art; determine the distinguishing features and the technical problem actually solved; judge whether the claim is obvious to the skilled person.

Table for the matrix: combination, closest reference, secondary reference, elements still missing, reason a skilled person would or would not combine, and the technical effect or unexpected result that argues against obviousness, with the data that supports it.

## 4. Utility, sufficiency and support

- US: a claimed invention needs a specific, substantial and credible utility (35 USC 101) and the specification must satisfy 35 USC 112(a): written description and enablement. For genus claims defined by function, enablement requires teaching how to make and use the full scope without undue experimentation (Amgen Inc. v. Sanofi, 598 U.S. 594 (2023)); written description requires showing possession of the claimed scope (Ariad Pharmaceuticals v. Eli Lilly, 598 F.3d 1336 (Fed. Cir. 2010) (en banc)).
- EPO: sufficiency of disclosure is Article 83; clarity and support are Article 84; added matter is Article 123(2).
- China: sufficiency is Article 26(3); support and clarity of claims are Article 26(4); amendments beyond the original disclosure are barred by Article 33.
- Unpredictable arts (most of biology and chemistry) need working examples or well-grounded predictions; see `specification.md`.

## 5. Grace periods and deadlines

- **United States.** A disclosure made one year or less before the effective filing date by the inventor, a joint inventor, or someone who obtained the subject matter from them is not prior art under 35 USC 102(b)(1)(A). It does not help abroad.
- **EPO.** Article 55: only disclosure due to evident abuse against the applicant, or display at an officially recognised international exhibition, within six months before filing; there is no general grace period for the inventor's own paper or talk.
- **China.** Article 24: six months, in listed cases only (display at certain international exhibitions, presentation at certain prescribed academic or technical meetings, disclosure by others without consent, and, since the 2020 amendment, a first disclosure in the public interest during a national emergency or extraordinary situation). The applicant must declare it on filing and provide proof within the time set by the rules.
- **Priority.** An application claiming priority to an earlier first filing must be filed within twelve months of it (Paris Convention; 35 USC 119; Article 87 EPC; Chinese Patent Law Article 29). A US provisional application is not examined and lapses twelve months after filing (35 USC 111(b)); its benefit holds only for what it supports under 35 USC 112(a), so a provisional needs a real disclosure, with data.
- Treat these as a list for the attorney; compute no deadline yourself and never state one as final.

## Output

A patentability note: for each preliminary claim, the eligibility risks by country, the anticipation matrix, the combination matrix, the support and utility risks, the disclosure log against the grace-period rules above, strengths (with the evidence behind them), risks, and what data would help. State that freedom to operate is not assessed and that a professional search is advised.
