# Sizing a piece of work, grading its risk and writing its goal

Use this after the person has picked an approach, when the work is big enough that process itself could outrun it. The rule that governs everything here: do not let the process outrun the work. Keep the spine (a goal, a failing test first, checks that run on their own, a person at the merge) and delete ceremony.

## Size

| Size | What it looks like | What to do |
|------|--------------------|------------|
| S | Under half a day. No public interface, no migration | A goal stated in chat and confirmed, then test first, then the project's checks. No documents |
| M | One to two days. Some interface or integration work | A short Goal Contract (below) |
| L | Several days. Shared contracts, migrations, permissions, changes to what an AI model does, or data retention | A full contract, an approved plan, and a rollback note |
| XL | Several days with shared contracts and open product questions | Split it first. Do not run an XL piece through as one unit |

Default to less process. Add plan approval, a tracker, screenshots or a second reviewer only when the size or the risk calls for them. When in doubt, do less.

## Risk

| Level | Meaning | What to do |
|-------|---------|------------|
| R0 | No risk | Nothing extra |
| R1 | Internal development aid | Nothing extra |
| R2 | Used by other people, low stakes | The person reviews the result |
| R3 | Private or patient data, recommendations about people, or profiling | Work in a private chat, use synthetic or de-identified evidence, and ask before any commit that could hold data |
| R4 | Needs ethics board, institutional, legal or compliance review first | Stop. Do not build until that review is done |

Risk is separate from size. A one-hour change to a clinical data pipeline can be R3. Screen for R4 early, because discovering it after the build is the expensive way.

## The Goal Contract

For M and above, write a short goal document the person approves before you build. The caps keep it a goal and stop it turning into a specification of everything.

- **Current state** (at most 3 lines).
- **Desired state** (at most 3 lines).
- **Desired outcomes** (at most 5), each measurable and not tied to a particular solution.
- **Smallest shippable slice.** Required. What ships first without building everything.
- **Stop condition.** Required. "If X happens, stop and ask the person."
- **Success evidence** (at most 5). Every desired outcome maps to evidence: a test, a check, a measurement, a screenshot. An outcome that cannot produce evidence is a wish, and it does not pass.
- **Risk level** from the table above.
- **Tracker.** One ledger the person already uses, or none. Never two ledgers for the same work. A single task needs none.

For L, also: the constraint this work attacks, the people it is for, up to five non-negotiable constraints, a rollback note (revert, a flag or a setting), up to five risks, and up to five non-goals.

You may propose an amendment to the goal. You never rewrite it quietly. The two moments that need the person are approving the goal, when change is cheap, and reviewing the merge, when it is not.

## Keeping the method itself intact

When you edit this method's own text (the contract fields, the caps, the risk ladder or the check rules), keep every sentence that says must, never, only, do not, stop, before or after. Rewording is fine. Deletion is not. A rewrite that reads better but drops a cap, a required field or a stop rule has made the method worse.

## Source

Adapted from the feature-factory skill of glebis/claude-skills (MIT, Copyright (c) 2025-2026 Gleb Kalinin): the size and risk ladders and the Goal Contract caps, rewritten for Biorouter. Its tracker commands, external audit models and automatic updates to instruction files are left out, and nothing here is run as code. See `LICENSE-UPSTREAM`.
