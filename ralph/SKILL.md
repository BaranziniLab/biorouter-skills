---
name: ralph
description: Plan a feature end-to-end for the Ralph autonomous agent loop. Use when starting a new feature, writing requirements, drafting a PRD, or producing prd.json. Generates a markdown PRD from a feature description, then converts it to the prd.json format Ralph executes one story at a time.
license: Apache-2.0 AND MIT
user-invocable: true
metadata:
  version: "1.2.0"
  origin: "adapted"
  upstream: "snarktank/ralph@6c53cb0b831ebe8739c6a003e22af14902d8b0b5"
  credit: "Adapted from ralph by snarktank (MIT) and 2 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

<!-- Adapted for Biorouter from snarktank/ralph (Ryan Carson, MIT; licence text in LICENSE-UPSTREAM), itself based on Geoffrey Huntley's Ralph pattern (https://ghuntley.com/ralph). -->

# RALPH

End-to-end planning skill for the Ralph autonomous agent loop. Takes a feature idea and produces two artifacts:

1. **`tasks/prd-[feature-name].md`** — a structured Product Requirements Document
2. **`prd.json`** — the same plan, sized and ordered for one-story-per-iteration execution by Ralph

Run both phases together, or just one. Phase 1 alone is useful when you only want a PRD. Phase 2 alone is useful when a PRD already exists and you need to wire it up to Ralph.

The autonomous agent prompt that consumes `prd.json` lives in [`agent-instructions.md`](agent-instructions.md). An example output is in [`prd.json.example`](prd.json.example).

---

## When to Run Each Phase

| You have… | Run |
|---|---|
| A feature idea, no PRD | Phase 1 → Phase 2 |
| A PRD (markdown or pasted text) | Phase 2 only |
| A PRD that needs revision | Phase 1 (refine) → Phase 2 |

Ask the user which they want if it is ambiguous.

---

# Phase 1 — Generate the PRD

Receive a feature description and produce a markdown PRD at `tasks/prd-[feature-name].md`.

**Do NOT start implementing in this phase. Just produce the PRD.**

## Step 1.1 — Clarifying Questions

Ask 3–5 essential questions only where the initial prompt is ambiguous. Use lettered options so the user can answer fast (e.g. "1A, 2C, 3B").

Cover:

- **Problem / Goal** — what does this solve?
- **Core Functionality** — what are the key actions?
- **Scope / Boundaries** — what should it explicitly NOT do?
- **Success Criteria** — how do we know it is done?

### Format

```
1. What is the primary goal of this feature?
   A. Improve user onboarding experience
   B. Increase user retention
   C. Reduce support burden
   D. Other: [please specify]

2. Who is the target user?
   A. New users only
   B. Existing users only
   C. All users
   D. Admin users only

3. What is the scope?
   A. Minimal viable version
   B. Full-featured implementation
   C. Just the backend / API
   D. Just the UI
```

## Step 1.2 — PRD Structure

Generate the PRD with these sections:

### 1. Introduction / Overview
Brief description of the feature and the problem it solves.

### 2. Goals
Specific, measurable objectives (bullet list).

### 3. User Stories
Each story:

- **Title** — short descriptive name
- **Description** — "As a [user], I want [feature] so that [benefit]"
- **Acceptance Criteria** — verifiable checklist of what "done" means

Each story must be implementable in one focused session.

```markdown
### US-001: [Title]
**Description:** As a [user], I want [feature] so that [benefit].

**Acceptance Criteria:**
- [ ] Specific verifiable criterion
- [ ] Another criterion
- [ ] Typecheck / lint passes
- [ ] **[UI stories only]** Verify in browser
```

Acceptance criteria must be verifiable, not vague. "Works correctly" is bad. "Button shows confirmation dialog before deleting" is good. UI stories must always include "Verify in browser."

### 4. Functional Requirements
Numbered list:
- "FR-1: The system must allow users to…"
- "FR-2: When a user clicks X, the system must…"

### 5. Non-Goals (Out of Scope)
What this feature will NOT include. Critical for managing scope.

### 6. Design Considerations (Optional)
UI / UX requirements, mockup links, components to reuse.

### 7. Technical Considerations (Optional)
Constraints, dependencies, integration points, performance requirements.

### 8. Success Metrics
How success will be measured.

### 9. Open Questions
Remaining questions or areas needing clarification.

## Step 1.3 — Output

- **Format**: Markdown (`.md`)
- **Location**: `tasks/`
- **Filename**: `prd-[feature-name].md` (kebab-case)

## Phase 1 Checklist

- [ ] Asked clarifying questions with lettered options
- [ ] Incorporated user answers
- [ ] User stories are small and specific
- [ ] Functional requirements are numbered and unambiguous
- [ ] Non-goals section defines clear boundaries
- [ ] Saved to `tasks/prd-[feature-name].md`

---

# Phase 2 — Convert the PRD to `prd.json`

Take a PRD (the file from Phase 1, or a markdown / pasted PRD the user already has) and emit `prd.json` to the project root (or a user-specified location).

## Output Format

```json
{
  "project": "[Project Name]",
  "branchName": "ralph/[feature-name-kebab-case]",
  "description": "[Feature description from PRD title / intro]",
  "userStories": [
    {
      "id": "US-001",
      "title": "[Story title]",
      "description": "As a [user], I want [feature] so that [benefit]",
      "acceptanceCriteria": [
        "Criterion 1",
        "Criterion 2",
        "Typecheck passes"
      ],
      "priority": 1,
      "passes": false,
      "blocked": false,
      "notes": ""
    }
  ]
}
```

`blocked` is `false` until a person is needed to unblock the story (see [`agent-instructions.md`](agent-instructions.md), "Blocked stories"). `passes` and `blocked` are never both useful: a story that passes is done.

## Story Size: The Number One Rule

**Each story must fit inside ONE iteration (one context window).**

Ralph spawns a fresh agent per iteration with no memory of previous work. Oversized stories run out of context and produce broken code.

### Right-sized
- Add a database column and migration
- Add a UI component to an existing page
- Update a server action with new logic
- Add a filter dropdown to a list

### Too big — split
- "Build the entire dashboard" → schema, queries, UI components, filters
- "Add authentication" → schema, middleware, login UI, session handling
- "Refactor the API" → one story per endpoint or pattern

**Rule of thumb:** if you cannot describe the change in 2–3 sentences, it is too big.

## Story Ordering: Dependencies First

Stories execute in priority order. Earlier stories must not depend on later ones.

1. Schema / database changes (migrations)
2. Server actions / backend logic
3. UI components that consume the backend
4. Dashboard / summary views that aggregate data

## Acceptance Criteria: Must Be Verifiable

Each criterion must be something the agent can CHECK.

### Good
- "Add `status` column to tasks table with default 'pending'"
- "Filter dropdown has options: All, Active, Completed"
- "Clicking delete shows confirmation dialog"
- "Typecheck passes"
- "Tests pass"

### Bad
- "Works correctly"
- "User can do X easily"
- "Good UX"
- "Handles edge cases"

### Research stories

For analysis and data work, "tests pass" is not enough, and "the result looks right" cannot be checked. Write criteria a later reader can verify on invented or public data:

- "Running `scripts/summarise.py` on `fixtures/synthetic.csv` writes `out/summary.csv` with the columns `group`, `n`, `mean`"
- "The mean of group A on the synthetic fixture equals 4.2 within 1e-6"
- "Two runs with the same seed write byte-identical files (same SHA-256)"
- "The script exits with a message, and writes no output, when the input has a missing column"
- "No output file contains an identifier column"

A criterion is a deliverable carried out as specified, never a particular scientific result. Do not write "p is below 0.05" or "the effect is positive" as acceptance criteria, because a story could then pass only by changing the analysis until the result appears. Real patient or participant data stays out of the loop: stories run on fixtures, and the person runs the real data by hand.

### Always add as final criterion
```
"Typecheck passes"
```

For stories with testable logic, also include:
```
"Tests pass"
```

For stories that change UI, also include:
```
"Verify in browser"
```

Frontend stories are NOT complete until visually verified.

## Conversion Rules

1. Each user story in the PRD becomes one JSON entry
2. IDs are sequential — `US-001`, `US-002`, …
3. `priority` reflects dependency order, then document order
4. All stories start with `passes: false`, `blocked: false` and empty `notes`
5. `branchName` is derived from the feature name, kebab-case, prefixed `ralph/`
6. Always append `"Typecheck passes"` to every story's acceptance criteria (for a project with no type checker, use the project's own check, such as `"Lint passes"`)
7. Every story starts with `blocked: false`

## Splitting Large PRDs

**Original:**
> "Add user notification system"

**Split:**
1. US-001: Add notifications table to database
2. US-002: Create notification service for sending notifications
3. US-003: Add notification bell icon to header
4. US-004: Create notification dropdown panel
5. US-005: Add mark-as-read functionality
6. US-006: Add notification preferences page

## Example

**Input PRD:**
```markdown
# Task Status Feature

Add ability to mark tasks with different statuses.

## Requirements
- Toggle between pending / in-progress / done on task list
- Filter list by status
- Show status badge on each task
- Persist status in database
```

**Output `prd.json`:**
```json
{
  "project": "TaskApp",
  "branchName": "ralph/task-status",
  "description": "Task Status Feature - Track task progress with status indicators",
  "userStories": [
    {
      "id": "US-001",
      "title": "Add status field to tasks table",
      "description": "As a developer, I need to store task status in the database.",
      "acceptanceCriteria": [
        "Add status column: 'pending' | 'in_progress' | 'done' (default 'pending')",
        "Generate and run migration successfully",
        "Typecheck passes"
      ],
      "priority": 1,
      "passes": false,
      "notes": ""
    },
    {
      "id": "US-002",
      "title": "Display status badge on task cards",
      "description": "As a user, I want to see task status at a glance.",
      "acceptanceCriteria": [
        "Each task card shows colored status badge",
        "Badge colors: gray=pending, blue=in_progress, green=done",
        "Typecheck passes",
        "Verify in browser"
      ],
      "priority": 2,
      "passes": false,
      "notes": ""
    },
    {
      "id": "US-003",
      "title": "Add status toggle to task list rows",
      "description": "As a user, I want to change task status directly from the list.",
      "acceptanceCriteria": [
        "Each row has status dropdown or toggle",
        "Changing status saves immediately",
        "UI updates without page refresh",
        "Typecheck passes",
        "Verify in browser"
      ],
      "priority": 3,
      "passes": false,
      "notes": ""
    },
    {
      "id": "US-004",
      "title": "Filter tasks by status",
      "description": "As a user, I want to filter the list to see only certain statuses.",
      "acceptanceCriteria": [
        "Filter dropdown: All | Pending | In Progress | Done",
        "Filter persists in URL params",
        "Typecheck passes",
        "Verify in browser"
      ],
      "priority": 4,
      "passes": false,
      "notes": ""
    }
  ]
}
```

## Archiving Previous Runs

Before writing a new `prd.json`, check if there is an existing one from a different feature:

1. Read the current `prd.json` if it exists
2. Compare `branchName` against the new feature's
3. If different:
   - Create archive folder `archive/YYYY-MM-DD-feature-name/`
   - Copy current `prd.json` and `progress.txt` into it
   - Reset `progress.txt` with a fresh header

## Phase 2 Checklist

- [ ] Previous run archived (if `prd.json` exists with a different `branchName`)
- [ ] Each story fits in one iteration
- [ ] Stories are ordered by dependency (schema → backend → UI)
- [ ] Every story has `"Typecheck passes"` as a criterion
- [ ] UI stories have `"Verify in browser"`
- [ ] Acceptance criteria are verifiable, not vague
- [ ] No story depends on a later story

---

# Running the Loop

Once `prd.json` is in place, point Ralph at it with the prompt in [`agent-instructions.md`](agent-instructions.md). Each iteration:

1. Reads `prd.json` and `progress.txt`
2. Picks the highest-priority story with `passes: false` that is not blocked
3. Implements, runs quality checks, commits only the files it changed
4. Marks `passes: true` with evidence a later reader can check, and appends a summary to `progress.txt`

The loop stops when every story is `passes: true` or `blocked: true`, when an iteration meets a refusal, or when the same story fails for the same reason three iterations running.

## A loop in Biorouter

An iteration is one fresh run with no memory except `prd.json`, `progress.txt` and `AGENTS.md`. Two ways to run it:

**In the chat.** Ask Biorouter to work through the stories, one at a time, with the Ralph prompt. It is the simplest route and keeps everything in the chat's privacy tier and permission mode. Nothing leaves the chat, and each approval the mode asks for still appears.

**In your own terminal.** For many unattended iterations, you can run the loop yourself, with a cap and the status helper:

```bash
SKILL_DIR=path/to/ralph        # the folder this skill was installed into
for i in $(seq 1 20); do       # a hard cap on iterations
  python3 -I "$SKILL_DIR/scripts/prd_status.py" prd.json; status=$?
  [ "$status" -eq 0 ] || break
  biorouter run -i "$SKILL_DIR/agent-instructions.md" --max-turns 60 || break
done
echo "stopped at iteration $i, helper status $status (10 finished, 11 only blocked stories left)"
```

`prd_status.py` prints the next story and exits 0, exits 10 when every story passes and 11 when only blocked stories remain, and exits 2 on a file it cannot read. The loop runs in the model and permission mode you started `biorouter run` with, so start it yourself, in your own terminal, with the model you chose. An agent should not start it from a chat's shell, because a run started that way is a new process outside the chat's privacy checks.

Always cap the iterations. After a restart of the computer, the loop stays stopped until you start it again. It never pushes: you review the branch and push it yourself. Read any change to an `AGENTS.md` file before you start the next iteration.

# Where the stop rules come from

The blocked state, the no-progress check and the refusal stop are adapted from the goal continuation prompt of OpenAI Codex (Apache-2.0) and the goal-loop prompts of opencode (MIT), reworded for Biorouter. See `LICENSE-UPSTREAM`.

# Related skills

- `superpowers` → `writing-plans` writes a step-by-step implementation plan for work a
  person or agent carries out in one session; `executing-plans` and
  `subagent-driven-development` carry such a plan out with review checkpoints. Use them
  when the work is one feature in one sitting. Use Ralph when the work should run as
  many unattended iterations, one story per fresh context, with `prd.json` as the only
  memory between them.
- `superpowers` → `brainstorming` turns a vague idea into a design. Run it before Phase 1
  when the feature itself is still unclear.
- `superpowers` → `verification-before-completion` and `test-driven-development` are the
  habits each Ralph iteration should follow before it marks a story `passes: true`.
- `independent-review-loop` revises research, a manuscript or code until an independent
  reviewer judges it ready. Ralph's `passes: true` records that a story's checks ran,
  which a machine can answer. It does not say the work is sound. When a story's
  acceptance depends on judgment of merit, run that loop on the result. It also carries
  the stall rule Ralph lacks: after two flat rounds change the frame, after four stop
  and ask the person.
