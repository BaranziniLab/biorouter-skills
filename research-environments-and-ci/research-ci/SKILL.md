---
name: research-ci
description: "Use when research code needs continuous integration or when a CI setup must be hardened: GitHub Actions for R CMD check, pytest or Julia tests with actions pinned by commit SHA, release and publish workflows with trusted publishing, dependency-update review and lockfile checks, and agent jobs in CI. Triggers: add CI, GitHub Actions workflow, pin actions, harden workflow, permissions, pull_request_target, publish to PyPI, Dependabot or Renovate PR, lockfile diff, supply chain, zizmor, AI agent in CI."
license: Apache-2.0 AND BSD-3-Clause
user-invocable: true
metadata:
  version: "1.0.1"
  origin: "adapted"
  credit: "Adapted from savvy by UW-SSEC, University of Washington (BSD-3-Clause)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

<!-- Adapted for Biorouter from uw-ssec/savvy (plugins/supply-chain-security, commit dcfafa2439ac), BSD-3-Clause. The hardened workflow rules, the release workflow, the dependency rules and the ecosystem notes are rewritten from that plugin's skills; the agent job guidance uses ideas from anthropics/claude-code (proprietary, ideas only, no text or code taken). See LICENSE-UPSTREAM and PROVENANCE.md at the top of this bundle. -->

# Research CI

Give a research repository tests that run on every change, and keep the pipeline from becoming the easiest way into the project. Default mode: direct. Write or fix the workflow files, run the audit, and report what was not checked. Do not push, tag or publish: those are the person's actions.

**Core principle.** Every `uses:` step is third-party code running with your token. Pin it, scope its permissions, and keep publish credentials out of any job that installs, builds or runs code that is not yours.

## Workflow

1. **Read what exists.** List `.github/workflows/`, the lockfiles, and how the project is tested today. Match the project's tool (`research-environment-decision`).
2. **Start from a recipe.** Pick from `assets/` and `references/recipes.md`: `pytest.yml` (uv), `r-cmd-check.yml` (R package), `julia-test.yml`, `release-pypi.yml` (build, then publish with trusted publishing).
3. **Pin every action** to a full commit SHA with the release tag in a comment. Resolve with the commands in `references/hardened-workflows.md`; never copy a SHA from a web page or an older workflow without resolving it again.
4. **Audit.** `python3 -I scripts/workflow_audit.py .github/workflows` reads the workflow files as text and lists the findings by rule. Fix every FAIL. It is a reader of ordinary block-style files, not a substitute for `zizmor`, which reads the files properly: run `zizmor --pedantic .github/workflows/` as well when it is installed.
5. **Check the repository settings by hand.** Some controls live outside the files: the default `GITHUB_TOKEN` permission (read-only), whether Actions may approve pull requests (off), the fork pull request settings, environment reviewers, branch protection, and the trusted publisher entry on the package index. A workflow file cannot show these; say so in the report.
6. **Test the pipeline** on a branch or a throwaway repository before relying on it. A release workflow is tested without publishing.

## Rules in one table

| Rule | Violation | Fix |
|---|---|---|
| Pin to a commit SHA | `@v4`, `@main`, `@release/v1` | `@<40 hex>  # vX.Y.Z` |
| Deny by default | no top-level `permissions:`, or `write-all` | `permissions: {}`, then a grant per job |
| No pwn request | `pull_request_target` or `workflow_run` plus a checkout of pull request code | run untrusted code under `pull_request` |
| No expression injection | `${{ github.event.issue.title }}` inside a `run:` block | pass it through `env:` and quote the variable |
| Split build and publish | one job builds and uploads | build job, artifact, publish job with `needs: build` |
| Trusted publishing | `PYPI_TOKEN`, `NPM_TOKEN`, `password:` | OIDC trusted publisher; `id-token: write` in the publish job only |
| Gate publishing | publish job with no `environment:` | an environment with required reviewers |
| Checkout without the token | default `persist-credentials` | `persist-credentials: false` |
| Locked installs | `uv sync`, `pixi install`, `npm install` | `uv sync --locked`, `pixi install --locked`, `npm ci --ignore-scripts` |
| Limit egress | release job with open network | `step-security/harden-runner`: `audit` first, then `block` with an endpoint list |
| Timeouts | a job with no `timeout-minutes` | set one |

## What this skill does not do

- It does not review a dependency update: read `references/dependency-security.md` for that.
- It does not respond to a compromise. If a release, a token or a workflow is already compromised: revoke and rotate secrets first, then follow the provider's incident guidance. Treat the machines that ran the workflow as exposed.
- It does not decide what belongs in a package or whether its results reproduce: `r-package-development`, `scientific-python-development`, `replication-package-audit`.
- It does not run agent jobs against data it should not see: read `references/agent-jobs-in-ci.md` before adding one.

## Hand-offs

- Package layout, `pytest` mechanics, release notes: `scientific-python-development`. R package structure and `testthat`: `r-package-development`. Julia code and tests: `julia-development`.
- Which environment tool and lockfile CI installs from: `research-environment-decision`.
- Images built, scanned and published in CI: `research-containers`.
- A security pass over a diff, unpinned actions and expression injection in review: `code-review`. Threat modelling a system: `security-threat-model`.
- Sensitive files committed to a repository: `repo-sensitive-data-hygiene`.
