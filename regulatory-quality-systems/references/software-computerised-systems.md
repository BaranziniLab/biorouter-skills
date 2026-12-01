# Software and computerised-systems lane

Made by the Baranzini Lab (Wanjun Gu, UCSF). Native text: structure and clause pointers only.
No standard, guidance or regulation text is reproduced, and no clause is summarised line by
line. Obtain the documents named here from their issuers and work from those.

This lane answers a different question from the other guides in this skill. The ISO 13485,
ISO 14971, ISO/IEC 17025 and ISO 15189 guides ask whether an organisation's quality system is
ready. This lane asks what evidence a piece of **software or a computerised system** needs,
and which framework decides that. Typical triggers: software that is, or is part of, a medical
device; software that makes or keeps regulated records; software that runs a laboratory or
nonclinical study; a machine-learning model whose updates a regulator may have to clear.

## Boundaries (read first)

- **Not legal, regulatory or compliance advice or approval.** The output is an internal
  evidence plan and a draft for the quality owner and, where needed, regulatory counsel. A
  clean script result is not a finding of compliance.
- **Jurisdiction decides.** US federal rules (21 CFR), EU rules (MDR, IVDR, Annex 11, AI Act)
  and other national regimes differ, and guidance changes. Every pointer below carries a
  "confirm status at the issuer" step. The pointer list was written from the author's
  working knowledge and was not re-fetched when this guide was written
  (`software-computerised-systems/references/source-ledger.md`).
- **Fail closed.** If it is unclear whether the software is a device function, makes
  regulated records, or supports a GLP study, treat it as if it does until the accountable
  owner decides otherwise in writing. A research-only label needs a recorded rationale.
- **Clinical use is out of scope.** Nothing here sets a clinical threshold, dose or care
  decision, and no software is declared safe or effective by this skill.
- **Invented data only in examples.** Do not put real patient, subject, study or company
  data into the register template or the checker.

## Choose the lane

| Question | Framework to start from | Guide |
| --- | --- | --- |
| Is our software a medical device or a device software function; what lifecycle, safety class and usability evidence does it need | IEC 62304 (software lifecycle and safety classes), IEC 62366-1 (usability engineering), ISO 14971 (risk), IMDRF SaMD documents, FDA software guidance | `software-computerised-systems/references/device-software-lifecycle.md` |
| Our AI-enabled device software will change after release; can we plan the changes in advance | FDA predetermined change control plan (PCCP) for AI-enabled device software functions, Good Machine Learning Practice principles | `software-computerised-systems/references/device-software-lifecycle.md` |
| Do our electronic records and signatures meet US expectations; do we need audit trails, access control and signature controls | 21 CFR Part 11 and FDA's scope and application guidance; EU Annex 11 for GMP | `software-computerised-systems/references/electronic-records-and-validation.md` |
| How much validation does this computerised system need; what is a risk-based approach; configured versus custom software | ISPE GAMP 5, FDA computer software assurance guidance for production and quality-system software, PIC/S computerised-systems guidance | `software-computerised-systems/references/electronic-records-and-validation.md` |
| Does the software generate, process or store data for a nonclinical laboratory study | 21 CFR Part 58 (GLP), OECD Principles of GLP and its advisory document on computerised systems | `software-computerised-systems/references/glp-computerised-systems.md` |

A single system can sit in several rows: a laboratory information system may be a GxP
computerised system, hold Part 11 records and feed a GLP study. Record each lane separately
and cross-reference.

## Workflow

1. **Declare the system and its role.** Name, version, owner, intended use, users, data it
   creates or changes, and which of these roles apply: device software function, production
   or quality-system software, laboratory or study data system, research-only tool.
2. **Declare the jurisdiction and the decision-maker** for each lane (the regulator, the
   notified body, the sponsor, the quality unit). Do not assume the US rules apply abroad.
3. **Classify with a recorded rationale.** Software safety class for device software,
   GAMP software category and criticality for GxP systems, record and signature scope for
   Part 11, study-data scope for GLP. The classifier is a named person, not a script.
4. **Plan the evidence before building it.** Lifecycle plan, requirements, risk link,
   verification and validation approach, change and configuration control, supplier and
   third-party component (SOUP or commercial off-the-shelf) handling, retirement.
5. **Fill the register** (`software-computerised-systems/assets/software-register-template.json`)
   and run the structural check below. Fix the gaps it names.
6. **Write a bounded readiness note**: findings with evidence references, owner and date,
   what was out of scope, and which decisions belong to someone else.

## Structural check

`software-computerised-systems/scripts/check_software_register.py` reads one JSON register
(standard library only, no network, bounded input, symbolic links refused) and reports
missing evidence per system, given the declared role and classification. It checks that
evidence is named, not that it is adequate, and it never decides applicability.

```
python3 -I references/software-computerised-systems/scripts/check_software_register.py register.json
```

### Evidence keys the checker can require

Each key names a record in the register (a document number, report or procedure id). The
template shows a device system (SYS-001) and a GLP system with signatures (SYS-002).

| Key | When required | Meaning |
|---|---|---|
| `lifecycle_plan`, `requirements`, `risk_link`, `system_test`, `release_record`, `change_and_problem_procedure` | Device software function, any class | Lifecycle plan, software requirements, link to the risk file, system-level test report, release record, change and problem-resolution procedure |
| `architecture`, `detailed_design`, `unit_verification`, `integration_test`, `soup_list` | Device software class B and C | Architecture, detailed design, unit verification, integration test report, list of software of unknown provenance |
| `unit_acceptance_criteria` | Device software class C | Documented acceptance criteria applied to each software unit |
| `usability_file` | Any device software function | Usability engineering file |
| `lifecycle_plan`, `requirements`, `validation_summary`, `change_and_problem_procedure`, `release_record` | Production, quality or laboratory and study data systems | Validation evidence for a controlled computerised system |
| `backup_restore_test` | `glp_study_data` is yes | Record of a tested backup and restore |
| `qa_unit_coverage` | `glp_study_data` is yes | Evidence that quality assurance covers the system |
| `archive_statement` | `glp_study_data` is yes | Statement of how study data are archived and retrieved |
| `access_control`, `audit_trail`, `record_copies`, `retention_and_retrieval`, `training` (under `part11_controls`) | `records_regulated` is yes | Controls for regulated electronic records |
| `signature_manifestation`, `signature_record_link` (under `part11_controls`) | `electronic_signatures` is yes | Signed-record display of name, date and meaning, and the link between signature and record |

Exit codes: 0 no structural gaps, 1 gaps found, 2 input refused. The required-evidence tables
inside the script are a starting profile written for Biorouter. The quality owner confirms or
edits them against the licensed standards before relying on them.

## Handing off

- Clinical model development, calibration, bias and validation design belong to
  `clinical-ai-modeling`; this lane covers the regulatory evidence wrapped around a device
  software function, not how to build the model.
- Tests, determinism and numerical checks for research code belong to
  `research-code-hardening`; this lane starts when a regulator or quality unit needs
  controlled, auditable evidence.
- Containers, environments and continuous integration belong to the environment and CI
  skills; this lane says what validation evidence a controlled pipeline must leave.
- Measurement uncertainty and the statistics of method validation stay with the analytical
  method validation guide and `statistical-modeling-bayes`.
