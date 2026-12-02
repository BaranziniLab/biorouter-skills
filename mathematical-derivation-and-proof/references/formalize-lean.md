# Formalize in Lean (optional)

> **What this is.** An optional route that checks a central claim in Lean 4: how to fix the meaning first, what counts and what does not, how to review the encoding, and what a finished formal result must show.
> **Status:** Current.
> **Audience:** the agent, when a person asks for Lean or a specific proof obligation needs formal checking.

Adapted from the lean-formalize skill of ARIS (MIT, wanshuiyin; see `LICENSE-UPSTREAM`). The wording is new, shorter and carries no vendor-specific reviewer routing, which does not apply in Biorouter.

## When to use it

Use it when the person asks for Lean, when continuing an existing Lean project, or when formal checking would settle a concrete uncertainty in a central claim: a long dependency chain, a delicate reduction, a finite classification. State the obligation it will help resolve. Difficulty alone is not a reason. Ordinary derivations and short proofs stay in Prove, Verify and Derive mode, and Lean is never a prerequisite for a result.

It needs a Lean 4 and library setup the person already has. Do not install tools, change dependencies or start a new project framework without asking. Resolve names against the project's pinned library, and use `#check` to test an unfamiliar declaration before relying on it. Do not promise that an open problem can be formalized or solved.

## 1. Fix the meaning before writing Lean

Write a short specification: the objects, domains, quantifiers, original hypotheses and conclusion; why any convenient representation is equivalent to the original objects; the person's constraints on computation, external certificates and foundations; and the Lean declarations meant to express and prove the result.

Keep original hypotheses apart from properties a reduction introduced. Mark where finiteness, non-emptiness, decidability, normalization or an index convention changes the statement or needs a bridge. Check for vacuity and quantifier failures in the actual theorem. The person's statement stays the baseline until the person changes the goal; a specification rewritten to fit the implementation does not change it. If a repair gives only a stronger hypothesis or a weaker conclusion, name the variant that was proved and the original obligation that is still open.

**Checkpoint A, blind back-translation.** Give a fresh reviewer the Lean definitions and the proposed target, without the intended prose and without prior verdicts, and ask for a precise mathematical statement, including hidden and instance parameters and quantifier order, and the domains on which it is vacuously true. Compare that with the original claim. A reviewer who saw only the intended prose has not checked the encoding.

## 2. Design the connections, then build

Map the path from an arbitrary original input to the conclusion. For each substantial interface record: the declaration, what it assumes, where its actual inputs come from, and the remaining gap. Distinguish three separate facts: a formula or certificate computes the desired number; the actual object realizes that formula; the computed fact implies the original conclusion. Each may need its own proof. A structure that stores its desired properties as fields, a supplied probability bound, or an assumption equivalent to the conclusion does not discharge the obligation to construct that input.

A **conditional lemma never counts as completion.** It is a development interface, marked as conditional. Keep incomplete work outside the certified target's dependency chain. A temporary `sorry` stays visible and cannot survive the final audit. A theorem of the form "a certificate for x implies the result for x" is useful only once the certificate has been constructed for every original input needed.

Work the highest unclosed connection first: state the lemma's exact interface and its caller's obligations, search the pinned library, implement it with an actual use site, compile the affected module and the downstream target, and diagnose the first relevant error. An API mismatch needs a local fix; an unavailable assumption needs its derivation, another argument or an honest remaining obligation. Do not use repeated unchanged builds or repeated model calls as a proxy for progress. At a new load-bearing argument, run **checkpoint B**: a fresh reviewer attacks the argument and its connections; implement the valid fixes and ask for follow-up on the changed obligation only.

## 3. Computation needs a proved interpretation

A bounded search is evidence about the inputs searched. An exhaustive finite check can be a proof when coverage, the correspondence between the encoding and the real objects, and the verification procedure are all established, and the person's constraints allow it. For an end-to-end Lean result, that coverage argument must itself be in the proved dependency chain: a comment that a finite list is exhaustive does not turn checked list entries into a universal theorem. Use exact arithmetic where the claim needs exactness, and document conventions that matter (ordered or unordered pairs, multiplicities, zero cases, rounding). Do not add axioms or compiler-backed computation to make an incomplete proof look complete; explain any extra trust assumption and whether it satisfies the task.

## 4. What a finished result must show

Inspect the exported declaration's actual type, not its keyword. Merely defining the proposition, proving that P implies P, or proving an unrelated proposition does not discharge the target. Establish:

- **Statement alignment.** The expanded type and definitions express the original claim, and no internal certificate-validity, coverage or success premise is left for the user to supply unless the claim included it.
- **Actual assembly.** Reductions, cases and witnesses are connected back to the original conclusion, with every caller hypothesis discharged.
- **Executed verification.** Build the module that proves the target and print its type and its transitive axioms. For a multi-module project also import the actual entry point. Save the commands, exit status and output. A successful build of a different root module does not count.
- **Trust accounting.** No `sorryAx` and no unapproved extra axiom lies on the dependency chain. Explain the actual axioms against the intended foundations.
- **Reproducibility.** Keep the sources, the pinned environment and the commands another reader can run.
- **Checkpoint C.** A fresh reviewer examines the final exported type, the definition bodies, the axiom output and the original claim, not an earlier plan.

Illustration: `available_interface : Target → Target` and `original_proof : Target` can both compile without extra axioms. The first leaves the original claim open; the second supplies its proof when `Target` matches the person's statement.

## 5. Reviews are evidence, not proof

Ask concrete questions: translate this declaration, discharge these caller hypotheses, find a counterexample to this lemma, check this reduction's coverage. Keep the reviewer's raw answer and what you did about each point. Model agreement is not a proof; a same-model opinion is provisional, and the report says which kind it was. An unread file, an unanswered question or an empty reply is no verdict. Close an objection with a derivation, a checked witness, a correction or a justified rejection, and keep unresolved disputes in the report. A checked theorem and a completed review workflow are separate deliverables, and an unavailable requested review is reported as pending, not as passed.

A Lean result certifies the formal statement under the stated foundations. It does not certify every sentence of a separate prose proof; a prose version needs its own correspondence check.

## 6. Hand-off

Report: the exported theorem, its type, the checked scope, the build output and axiom list, what remains open, any pending review, and the commands to reproduce. State plainly if the formal result proves a variant of the person's statement.
