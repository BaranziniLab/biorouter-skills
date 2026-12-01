---
name: framing-research-questions
description: "Use before any confirmatory analysis or any look at outcome data - before running a model, computing a test statistic, plotting an outcome, or testing an idea - whenever no orchestrating skill has already fixed the question and its predictions. Profiling structure and provenance first is allowed. Fires on a direct request to analyse, test or confirm something even when no other research skill is running"
license: Apache-2.0 AND MIT
user-invocable: true
metadata:
  version: "1.1.0"
  origin: "adapted"
  upstream: "K-Dense-AI/science-superpowers/skills/framing-research-questions@0374bdf82c2372bdf1667e3c762146c3a29215f5"
  credit: "Adapted from science-superpowers by K-Dense, Inc. (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

<!-- Adapted for Biorouter from K-Dense-AI/science-superpowers (skills/framing-research-questions, commit 0374bdf82c23), MIT. Changes: dispatcher and subagent-orchestration skills dropped; references to them and Claude Code tool names replaced with Biorouter equivalents. See LICENSE-UPSTREAM. -->

# Framing Research Questions Into Investigations

Help turn a fuzzy research interest into a precise, falsifiable question with explicit hypotheses, the data required, and what would count as an answer — through natural collaborative dialogue.

Start by understanding the context (the data on hand, the domain, what your human partner already knows), then ask questions one at a time to sharpen the interest. Once you understand what is being investigated, present the framing and get approval.

<HARD-GATE>
Do NOT compute any outcome statistic, test any outcome-by-predictor relationship, fit any model, plot any outcome, or invoke any execution skill until you have presented a research framing and your human partner has approved it. This applies to EVERY confirmatory investigation regardless of perceived simplicity. Loading a file to profile its structure and provenance (columns, types, row counts, missingness) is allowed first, as the exploration paragraph below describes.

**Why this gate is strict for science specifically:** Looking at outcomes before the question and predictions are fixed contaminates a confirmatory analysis. Once you have seen the data, you cannot un-see it, and every later choice (which test, which subgroup, which cutoff) becomes suspect. Framing first is what keeps a result confirmatory rather than a story told after the fact.

**What this gate does NOT forbid:** measuring whether the computation can run — assembly size, peak memory, wall clock, iteration counts, convergence behavior. Those are provenance and structure, not outcomes. Resource measurement never contaminates a confirmatory analysis, because the outcome variable is untouched.
</HARD-GATE>

## When an Orchestrator Is Active, and When None Is

This gate does not wait for a research orchestrator to call it. A direct request such as "test whether X predicts Y", "run the comparison on this file" or "confirm that the effect holds" is a confirmatory analysis with no orchestrator, and it comes here first.

- **No orchestrator running:** frame the question yourself, with this skill, before any outcome is touched. A short framing is enough for a short question.
- **An orchestrator already fixed the question** (`scientific-research`, `empirical-research-router`, or a plan your human partner approved earlier in this chat): do not frame again. Read its question document, confirm it names the hypotheses, the outcome and what counts as an answer, and go on to `surveying-prior-work` or `designing-the-analysis`. If one of those is missing, add only the missing part.
- **Exploration that makes no confirmatory claim** (profiling a new file, looking at missingness, counting rows by site) may go ahead without a framing, as long as no outcome-by-predictor relationship is plotted or tested. Say in one line that the work is exploratory and that it will not support a confirmatory claim. Structure and provenance are allowed before framing; outcomes are not.

## When Feasibility Is Unknown

If it is not yet known whether the computation can run at all — an unbenchmarked solver, an unproven pipeline, a configuration whose memory or wall-clock ceiling is estimated rather than measured — say so during framing and offer feasibility mode:

> "Whether this can run at scale is unknown, and the design depends on the answer. I can establish feasibility first — a minimal runner, three scaling probes, one exploratory campaign — and defer the survey, plan, and pre-registration until we know what is runnable. Nothing produced that way can support a confirmatory claim. Or we proceed with the standard sequence. Which?"

**Only your human partner can choose it.** If they do, use `establishing-feasibility-first` after a short framing. If they decline or say nothing, continue the standard sequence below.

Separate the two questions in the framing either way: the feasibility question (a measurable threshold) and the scientific question it gates. Tangling them produces predictions written over runs that may not be possible.

## Anti-Pattern: "This Is Too Simple To Need Framing"

Every investigation goes through this process. A single t-test, a quick correlation, a "just look at the trend" — all of them. "Simple" questions are where unexamined assumptions and undeclared researcher degrees of freedom do the most damage. The framing can be short (a few sentences for a truly simple question), but you MUST present it and get approval.

## Checklist

You MUST create a task for each of these items and complete them in order:

1. **Explore context** — what data exists, its shape and provenance, the domain, recent related work in the repo
2. **Ask clarifying questions** — one at a time; understand the phenomenon, the population, the unit of analysis, and what decision the answer informs
3. **Propose 2-3 framings** — different ways to make the question precise, with trade-offs and your recommendation
4. **Present the framing** — question, hypotheses, data needed, success/answer criteria, scope; get approval after each section
5. **Write the question document** — save to `docs/science-superpowers/questions/YYYY-MM-DD-<topic>.md` and commit
6. **Self-review** — quick inline check for vagueness, unfalsifiable claims, undefined measures, scope creep (see below)
7. **Your human partner reviews the written framing** — ask them to review the file before proceeding
8. **Transition** — invoke surveying-prior-work to ground methods, then designing-the-analysis

## Process Flow

```dot
digraph framing {
    "Explore context" [shape=box];
    "Ask clarifying questions" [shape=box];
    "Propose 2-3 framings" [shape=box];
    "Present framing sections" [shape=box];
    "Partner approves framing?" [shape=diamond];
    "Write question doc" [shape=box];
    "Self-review (fix inline)" [shape=box];
    "Partner reviews doc?" [shape=diamond];
    "Invoke surveying-prior-work" [shape=doublecircle];

    "Explore context" -> "Ask clarifying questions";
    "Ask clarifying questions" -> "Propose 2-3 framings";
    "Propose 2-3 framings" -> "Present framing sections";
    "Present framing sections" -> "Partner approves framing?";
    "Partner approves framing?" -> "Present framing sections" [label="no, revise"];
    "Partner approves framing?" -> "Write question doc" [label="yes"];
    "Write question doc" -> "Self-review (fix inline)";
    "Self-review (fix inline)" -> "Partner reviews doc?";
    "Partner reviews doc?" -> "Write question doc" [label="changes requested"];
    "Partner reviews doc?" -> "Invoke surveying-prior-work" [label="approved"];
}
```

**The terminal state is invoking surveying-prior-work** (then designing-the-analysis). Do NOT jump to loading data or fitting models. The ONLY skills you invoke after framing are surveying-prior-work and designing-the-analysis — or, if and only if your human partner opted into feasibility mode, establishing-feasibility-first.

## The Process

**Understanding the interest:**

- Inspect the context first: what data is available, its schema, size, and where it came from. You may look at *structure and provenance* (column names, row counts, collection method) — but do NOT look at outcome distributions or relationships you might later test.
- Before asking detailed questions, assess scope: if the request bundles several independent questions ("does the treatment work, and what drives churn, and can we forecast revenue"), flag it immediately. Decompose into separate investigations, each with its own question → design → pre-registration cycle.
- For appropriately-scoped interests, ask questions one at a time.
- Prefer multiple-choice questions when possible; open-ended is fine too.
- Only one question per message.
- Focus on: the phenomenon, the population/sample, the unit of analysis, the comparison, and what decision or understanding the answer serves.

**A good research question is:**

- **Specific** — names the variables, the population, and the relationship being examined
- **Falsifiable** — there is an outcome that would prove it wrong
- **Operationalized** — every construct maps to something measurable in the data ("engagement" → what column, computed how)
- **Scoped** — answerable with one coherent analysis, not five

**Check the question against FINER** before you present it (Hulley et al., *Designing Clinical Research*): is it **F**easible with the data, time and skills available, **I**nteresting to the people who will use the answer, **N**ovel enough that the answer adds something, **E**thical to ask of these data and participants, and **R**elevant to a decision or to the field. A question that fails one letter is not rejected automatically. Say which letter fails and what you would change, and let your human partner decide.

**Sub-questions inherit the parent's scope.** When a question splits into sub-questions or sub-analyses, each one keeps the parent's population, time window, outcome definition and exclusions unless the framing says otherwise in writing. A subgroup, a secondary outcome or a sensitivity question that quietly changes any of those is a new question and needs its own framing line and its own entry in the pre-registration.

**Do not write causal language you cannot defend.** Frame an association as an association. If the question is causal ("does X cause Y", "effect of", "because of"), name the estimand and state that the identification argument is owed; use `causal-identification-gates` for it when that skill is installed, and do not let the hypotheses assume the answer.

**Exploring framings:**

- Propose 2-3 ways to make the question precise (e.g., association vs. causal effect; continuous outcome vs. threshold; population-level vs. subgroup).
- Lead with your recommended framing and explain the trade-offs (what each can and cannot conclude, what data each needs).

**Presenting the framing:**

- Once you understand the question, present it in sections scaled to complexity.
- Cover: the question, the hypotheses (including the null and a directional prediction if appropriate), the data and key variables, what would count as a confirmatory answer, and explicit scope/exclusions.
- Ask after each section whether it looks right.

## After the Framing

**Documentation** — write the approved framing to `docs/science-superpowers/questions/YYYY-MM-DD-<topic>.md`:

```markdown
# <Question title>

**Research question:** <one precise, falsifiable sentence>

**Background / motivation:** <why this matters, what decision it informs>

**Hypotheses:**
- H0 (null): <...>
- H1 (alternative, directional if justified): <...>

**Population & unit of analysis:** <who/what, the sample, the unit>

**Key variables (operationalized):**
- Outcome: <construct> → <measure / column / computation>
- Predictor(s) / exposure: <...> → <...>
- Covariates / potential confounders: <...>

**What counts as an answer:** <the confirmatory criterion, stated qualitatively here; exact decision rules come later in pre-registration>

**Scope & exclusions:** <what is explicitly out of scope>

**Sub-questions (each inherits the scope above unless stated):** <none, or list each with any stated difference>

**FINER check:** <feasible / interesting / novel / ethical / relevant, one line each, with any letter that fails>

**Open questions for prior-work survey:** <methods to check, known confounds to look up>
```

Commit the document to git.

**Self-Review** — look at the document with fresh eyes:

1. **Vagueness scan:** Any construct not mapped to a measure? Any "better", "improves", "related to" without specifying direction or magnitude? Fix them.
2. **Falsifiability:** Is there an outcome that would disconfirm H1? If not, reframe.
3. **Scope check:** Is this one investigation, or several wearing a trench coat? Decompose if needed.
4. **Unit/population clarity:** Is the unit of analysis unambiguous (person? session? cluster?)? Fix if not.

Fix issues inline. No need to re-review — just fix and move on.

**Partner Review Gate** — after the self-review passes:

> "Framing written and committed to `<path>`. Please review it and let me know if you want changes before we survey prior work and design the analysis."

Wait for the response. If they request changes, make them and re-run the self-review. Only proceed once they approve.

**Transition:**

- Invoke surveying-prior-work to ground the question and methods in existing knowledge.
- Then designing-the-analysis. Do NOT invoke any other skill or touch outcomes yet.

## Key Principles

- **One question at a time** — don't overwhelm
- **Falsifiable or it's not a question** — there must be an outcome that proves it wrong
- **Operationalize everything** — constructs must map to measures
- **YAGNI ruthlessly** — cut sub-questions that don't serve the decision
- **Don't peek** — structure and provenance are fair game; outcomes are not, until pre-registration is done
