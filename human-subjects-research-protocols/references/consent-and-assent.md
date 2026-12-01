# Consent, assent and authorisation documents

> **What this is.** How to draft and check consent, assent and HIPAA authorisation text, with the
> required elements, key information first, and a readability check.
> **Status:** Current as of 2026-12-01; citations in `sources.md`.
> **Audience:** the agent drafting or reviewing participant-facing text.

Consent is a process, not a form. A well-written document supports a conversation in which a person
has time to ask questions and say no. Check the process the protocol describes as well as the page.
The institution's consent template, which carries its required language, takes priority over this
skeleton.

## Working on templates only

Draft and check consent text, templates and scripts. Do not open signed consent forms, participant
files or notes that name a person. The readability script reads a text file you name and prints
statistics and sentences from that text, so give it template or draft language only.

## Structure that works

1. **Key information first.** Under 45 CFR 46.116(a)(5)(i), consent for most Common Rule research
   begins with a concise and focused presentation of the key information most likely to help a
   person understand why they might or might not want to take part. Cover: that this is research
   and that taking part is voluntary; what the purpose is; what the person will do and for how
   long; the main foreseeable risks and the main possible benefits; and the alternatives to taking
   part. Keep it to about one page. Broad consent for storage and secondary use (46.116(d)) has its
   own required elements.
2. **Then the full information,** organised so that it explains reasons rather than listing
   isolated facts (46.116(a)(5)(ii)): procedures, risks and discomforts, benefits, alternatives,
   confidentiality, compensation and treatment for injury where the risk is more than minimal,
   whom to contact, voluntariness and withdrawal.
3. **Plain headings and short sections.** Questions as headings ("What will happen if I join?")
   help many readers.
4. **No exculpatory language.** Nothing may make a person waive or appear to waive legal rights, or
   release the investigator, sponsor or institution from liability for negligence (46.116(a)(6)).

## Required elements checklist

Use as a check, not as a template to fill blindly. Mark each as present, thin, missing or not
applicable.

**Basic elements, 45 CFR 46.116(b):**

1. a statement that the study is research, its purposes, expected duration, procedures and which
   procedures are experimental;
2. reasonably foreseeable risks or discomforts;
3. benefits to the person or others that may reasonably be expected;
4. appropriate alternative procedures or courses of treatment;
5. the extent to which confidentiality of identifying records will be kept;
6. for research with more than minimal risk, whether compensation and medical treatment are
   available if injury occurs, and where to learn more;
7. whom to contact with questions about the research and participants' rights, and about a
   research-related injury;
8. that taking part is voluntary, refusing carries no penalty or loss of benefits, and the person
   can stop at any time;
9. for identifiable private information or biospecimens, one of two statements: identifiers might
   be removed and the information or specimens used or shared for future research without further
   consent, or they will not be used or shared for future research.

**Additional elements when appropriate, 46.116(c):** unforeseeable risks (including to an embryo or
fetus); circumstances in which the investigator may end participation; added costs to the person;
consequences of withdrawing and how to withdraw in an orderly way; that significant new findings
that may change willingness to continue will be shared; the approximate number of participants;
whether specimens may be used for commercial profit and whether the person will share in it;
whether clinically relevant results will be returned and under what conditions; and, for research
involving biospecimens, whether it will or might include whole genome sequencing. Confirm the exact current wording in the
regulation.

**FDA-regulated research:** check 21 CFR 50.25 as well, which has its own required statements,
including a statement about clinical trial registration on ClinicalTrials.gov where it applies.
Confirm the current text before quoting it.

**Documentation and waivers:** 46.117 sets the documentation of consent (a signed form, a short
form with a witness, or a waiver of documentation under stated conditions). 46.116(e) and (f) set
waiver or alteration of consent. Report whether the protocol asks for either and whether the
reasons given track the criteria; the IRB decides.

## Consent process questions

- Who obtains consent, and is it someone with power over the person (their doctor, teacher or
  employer)? What separates care from research?
- How much time do people have to decide and discuss?
- Which language, and who checked the translation? What if the person cannot read?
- For online consent: how is understanding checked, how does a person ask a question, and what
  happens if they quit midway?
- What changes during the study, and how are people told? (New findings, amendments.)
- Compensation: reasonable, prorated, not so large it overrides judgment, no penalty for leaving.

## Assent, parental permission and authorised representatives

- **Children (45 CFR 46 subpart D, 46.408; 21 CFR 50 subpart D):** the IRB decides whether to
  require permission of one or both parents and whether assent is required, based on age,
  maturity and psychological state, and the research. Write assent text for the youngest age band
  in the protocol, in words that band uses, one page or less, and separate bands for different
  ages. Note when assent may be waived by the IRB and when a child's refusal is to be respected.
- **Adults who cannot consent:** a legally authorised representative (46.102(i)), as state law and
  institutional policy allow. Describe capacity assessment, and how ongoing assent is sought.
  State law varies; ask the institution.
- **Other groups:** prisoners (subpart C), pregnant women and fetuses (subpart B), students or
  employees of the investigator, non-English speakers, and people with sensory or literacy needs
  each add safeguards. List them and send details to the IRB.

## HIPAA authorisation and waiver text

If protected health information is used or disclosed for the study and no waiver applies, the
authorisation (45 CFR 164.508) must be a plain-language document with these core elements (check the
current text): a specific description of the information; who may disclose it; who may receive it;
the purpose; an expiration date or event (for research, "end of the research study" or "none" are
permitted forms); and the person's signature and date. It must also state the right to revoke in
writing and how, whether treatment, payment or enrolment can be conditioned on signing (for research
treatment, it may be), and the potential for redisclosure. The authorisation may be combined with
the consent document where the rules allow. If the investigator will ask the IRB or a privacy board
for a waiver or alteration instead, draft the justification text addressing each criterion in
164.512(i)(2)(ii), and leave the finding to the board. Do not tell the person a waiver "will be
granted" or is "justified".

## Readability

Run the local script on the participant-facing text:

```
python3 -I scripts/readability.py consent-draft.txt --target-grade 8
```

It prints the Flesch-Kincaid grade level, the Flesch reading ease score, average sentence and word
length, a count of long words, up to ten of the longest sentences, and plain-word suggestions for
a short list of common consent terms (for example "randomised", "adverse", "confidentiality").
Treat a grade near or below the institution's target as a screening result. It is a statistical
proxy for sentence and word length. It cannot tell whether a document is understandable, accurate,
culturally suited or complete, and its syllable counts are approximate. Many institutions suggest a
grade near 8 or lower for adult participants; use the institution's own target. Test the final
text with people from the intended population when the study allows it.

Fixes that help: split sentences, use the active voice, name the person ("you") and the researcher
("we"), replace technical words with ordinary ones and define those that must stay on first use,
give numbers as natural frequencies ("2 of 100 people") and not as percentages alone, and put the
decision-relevant facts first.

## Related documentation

- `protocol-completeness.md`
- `data-security-plan.md`
- `sources.md`
