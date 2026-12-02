# Electronic records, signatures and computerised-system validation

Native text. Structure and pointers only; confirm status and wording at the issuer. Research
basis: author's working knowledge, 2026-12-01, not re-fetched.

## 21 CFR Part 11 (US)

Source: the regulation on eCFR (title 21, part 11) and FDA's guidance on its scope and
application, which states how FDA exercises enforcement for the part. Read the regulation
text itself; do not rely on a summary, including this one.

Structure to expect:

- **Subpart A**: scope, implementation and definitions. First decide whether a record is
  required by a predicate rule (the underlying FDA requirement) and kept in electronic form,
  because that decides whether the part reaches it.
- **Subpart B, electronic records**: controls for closed systems and for open systems; the
  expected topics are system validation, accurate and complete copies, protection and
  retrieval through the retention period, limiting access to authorised individuals, secure
  computer-generated audit trails, operational and authority checks, device checks,
  personnel training, accountability for actions under signatures, and control of system
  documentation. Also signature manifestations and the link between a signature and its
  record.
- **Subpart C, electronic signatures**: general requirements, signature components and
  controls, and controls for identification codes and passwords. Certification to FDA of
  the intent to treat electronic signatures as binding is a separate step.

Evidence to hold: validation record, access matrix and review log, audit-trail design and
review procedure, copy and export procedure, retention and retrieval test, signature
manifestation example, training records, and the procedures that make people accountable.

Also note FDA's guidance on electronic systems, records and signatures in clinical
investigations, and on data integrity in drug manufacturing records (ALCOA themes:
attributable, legible, contemporaneous, original, accurate, with complete, consistent,
enduring and available as common extensions).

## Other regimes to name, not to assume

- **EU GMP Annex 11** (computerised systems) and the Annex 22 work on artificial
  intelligence in GMP: confirm whether Annex 22 has been finalised and what it covers.
- **PIC/S** good practices for computerised systems in regulated GxP environments.
- **ICH E6 (GCP)** expectations for computerised systems in clinical trials, and national
  equivalents. Ask the sponsor and the ethics or regulatory body what applies.
- **ISO 13485 and 21 CFR 820 (QMSR)** require validation of software used in the quality
  system and in production; see `iso-standards-readiness/references/iso-13485.md`.

## GAMP 5 and computer software assurance

- **ISPE GAMP 5 (second edition)** is an industry guide, not a regulation. It organises a
  risk-based lifecycle for GxP computerised systems: planning, specification, configuration
  or coding, verification, reporting, operation, change control and retirement, scaled to
  system criticality and to how much of the system is configured versus custom. Software
  category schemes in the guide change between editions; use the category scheme of the
  edition you hold and record which it is.
- **Supplier assessment** decides how much of a vendor's testing can be leveraged. Leveraging
  needs evidence you can inspect, not a certificate alone.
- **FDA computer software assurance (CSA)** guidance for production and quality-system
  software (US device manufacturers) frames assurance by risk to product quality and
  patient safety and encourages unscripted and exploratory testing where risk is low.
  Confirm its current status and scope; it does not cover device software functions
  themselves, which follow the premarket software guidance.
- A risk-based approach reduces effort on low-risk functions; it never removes the need
  to document why.

## Validation evidence map

| Stage | Typical evidence |
| --- | --- |
| Plan | Validation plan, roles, intended use, risk assessment, supplier assessment |
| Specify | User requirements, functional specification, configuration specification |
| Verify | Test protocols and results, with deviations resolved and justified |
| Release | Validation summary report, release approval, training |
| Operate | Change control, periodic review, backup and restore tests, incident handling |
| Retire | Data migration or archive, readability test, decommission record |

A periodic review that finds nothing to change is still a record. A cloud or vendor-hosted
system needs the same evidence plus an agreement on who controls updates, logs and exit.
