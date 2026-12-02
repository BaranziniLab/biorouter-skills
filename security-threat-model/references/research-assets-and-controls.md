# Assets and controls for research systems

A starting checklist so models of different systems stay comparable. Keep only what applies, and replace generic wording with the system's own names.

## Asset categories

- Participant and patient data: identifiable records, genotypes, images, free text notes, linkage keys and re-identification tables.
- De-identified or derived data that could still be linked back.
- Unpublished results, manuscripts, grant text and analysis plans.
- Credentials: passwords, tokens, API keys, SSH keys, cloud roles, shared service accounts, notebook server tokens.
- Authorisation state: group membership, project permissions, data use agreements, consent scopes.
- Reference data and pipeline inputs whose silent change would alter results (annotation files, reference genomes, models, lookup tables).
- Models, weights and prompts, and the tools an AI agent may call.
- Code, containers, environments and build artifacts, including lock files and cached packages.
- Configuration and feature flags, including those that control data sharing.
- Audit logs, job logs and telemetry.
- Compute and storage budgets: queues, allocations, quotas, cloud spend.
- Instrument and device interfaces in the lab network.

## Where research systems differ

- Shared accounts and shared working folders are common. Ask who can read, write and run as whom.
- Notebooks and workflow engines run arbitrary code by design. The boundary is who may submit it and what it can reach.
- Large archives and unusual file formats are parsed all the time (images, sequence files, spreadsheets, compressed bundles). Parsers are entry points.
- Dependencies come from several package ecosystems at once and are often unpinned. Treat install steps as a boundary.
- Data moves between institutions, clouds and laptops. Each hop is a boundary with its own rules on consent and agreements.
- AI agents and tool interfaces add a boundary where text from files or the web can steer actions. Ask what the agent can read, write, run and send.
- Results must be reproducible, so integrity of inputs, seeds, versions and logs matters as much as secrecy.

## Control categories

- Identity and access: authentication, authorisation, session handling, key rotation, least privilege, separation of admin accounts.
- Input protection: schema validation, parser hardening, archive and path checks, upload limits, sandboxed parsing.
- Network: encryption in transit, network policy, firewall rules, rate limits, outbound restrictions.
- Data protection: encryption at rest, redaction, tokenisation, access logging for sensitive stores, retention and deletion.
- Isolation: process and container sandboxes, separate environments per project, tenant separation.
- Observability: audit logs, alerts, tamper resistance, log retention.
- Supply chain: pinned versions, lock files, checksums, provenance, signed releases, review of new dependencies.
- Change control: required review, protected branches, deployment approval, configuration guardrails.
- Recovery: backups, restore tests, incident contacts.

## Mitigation phrasing patterns

- Enforce a schema at the boundary between X and Y for payload Z before component W sees it.
- Require an authorisation check for action A on resource R in service S.
- Run parser P in a sandbox with limits on memory, time and file access.
- Limit endpoint E by key K, with burst caps.
- Keep dataset D encrypted at rest, with keys held outside the compute environment, and log every read.
- Pin and verify the checksum of reference data R before each run, and record it in the run log.
