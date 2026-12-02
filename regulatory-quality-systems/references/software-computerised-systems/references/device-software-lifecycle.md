# Device software lifecycle: IEC 62304, IEC 62366-1, SaMD and PCCP

Native text. Structure and pointers only; obtain the standards and guidance from their
issuers. Confirm the current edition, amendment and status of every item before use.
"Research basis" for this file: author's working knowledge, 2026-12-01, not re-fetched.

## What decides what

| Topic | Issuer and instrument | What it organises |
| --- | --- | --- |
| Medical device software lifecycle | IEC 62304 (with its first amendment), recognised in the US by FDA and cited in Europe through harmonised standards | Processes for planning, requirements, design, implementation, verification, release, maintenance, risk, configuration and problem handling |
| Usability engineering | IEC 62366-1 (with its first amendment), guidance in IEC/TR 62366-2 | A process that links use, user interface and use-related risk to evaluation |
| Risk management | ISO 14971 (see `iso-standards-readiness/references/iso-14971.md`) | The risk file that software safety classes and hazard analysis feed |
| Software as a medical device | IMDRF SaMD documents (definitions, risk framework, quality management, clinical evaluation) | Common vocabulary; not a law |
| US premarket content | FDA guidance on content of premarket submissions for device software functions; cybersecurity in premarket submissions; clinical decision support software scope | What a US submission is expected to hold for software |
| Planned changes to AI-enabled software | FDA guidance on predetermined change control plans for AI-enabled device software functions (statutory basis: FD&C Act section 515C); the PCCP guiding principles issued jointly by FDA, Health Canada and the UK MHRA | How to describe, validate and implement modifications without a new submission each time, if authorised |
| Machine-learning practice | Good Machine Learning Practice guiding principles (FDA, Health Canada, MHRA) | Practice themes, not requirements |
| EU | MDR and IVDR general safety and performance requirements; EU AI Act for high-risk systems | Route and obligations differ from the US; ask the notified body or counsel |

## IEC 62304 structure (pointers)

Work from the licensed copy. The shape to expect:

- **Software safety classes A, B and C**, assigned from the possible harm if the software
  contributes to a hazardous situation after considering risk controls outside the software.
  Class drives how much process evidence is expected. Record the rationale and revisit it
  when the risk file changes. Do not lower a class by assuming a control that is not itself
  verified.
- **Development processes**: planning, requirements analysis, architecture, detailed design,
  unit implementation and verification, integration and integration testing, system testing,
  release. Which activities are required depends on the class.
- **Supporting processes**: maintenance, software risk management, configuration management,
  problem resolution. These run for the life of the product, not only before release.
- **Software of unknown provenance (SOUP)**: a list of third-party components with version,
  intended use, known anomalies, and the risk review of each. Keep it current; a library
  upgrade is a change.
- **Traceability**: requirements to risk controls to verification. The traceability check in
  this skill (`iso-standards-readiness/scripts/check_traceability.py`) applies.
- **Legacy software**: a documented route exists for software that predates the process;
  it still needs a recorded risk basis.

## IEC 62366-1 structure (pointers)

Use specification; user interface characteristics related to safety; known and foreseeable
hazards and hazardous situations; hazard-related use scenarios; user interface specification;
formative evaluation; summative evaluation of the final design; the usability engineering
file. Software changes that alter the user interface reopen the affected steps. Ask the
regulator's own human factors guidance which submissions expect summative results.

## SaMD and AI-enabled functions

- Establish whether the function is a device at all: intended use and the claims made drive
  that, not the technology. Decision-support exclusions are narrow and jurisdiction-specific;
  leave the determination to regulatory counsel or the regulator.
- For a learning or retrained model, record: data provenance and representativeness, split
  discipline between development and testing, performance claims by subgroup, monitoring,
  the locked or adaptive state at release, and who may retrain.
- A **PCCP** is a plan for specified future changes: a description of the modifications, a
  modification protocol (data, verification and validation, acceptance criteria, update
  procedure), and an impact assessment. It is authorised only as part of a cleared or
  approved submission. Writing one is planning; the regulator decides whether it stands.
  A change outside the authorised plan is a normal change and needs its own assessment.
- Cybersecurity and software bill of materials expectations come with the premarket
  guidance; link them to the SOUP list and the risk file.

## Evidence to leave in the register

For each device software function: intended use, safety class and rationale, plan,
requirements, architecture and design evidence as the class requires, SOUP list, risk file
link, verification and system test records, usability file, release record with the exact
build, a change and problem-resolution procedure, and any PCCP reference. The checker
(`../scripts/check_software_register.py`) names which of these are missing for the declared
class.

## Limits

This guide cannot decide device status, classification, submission route, safety class
adequacy or acceptability of residual risk. Those belong to the manufacturer's accountable
owners and the regulator.
