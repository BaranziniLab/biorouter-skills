# Presentation pass

> **What this is.** A readability pass over a proof that has already been verified: the questions to ask, the anti-patterns to fix, and a complete LaTeX file that compiles as it stands.
> **Status:** Current.
> **Audience:** the agent preparing a verified proof for a referee, a methods appendix or a reader.

Adapted from the presentation prompts of the math-olympiad plugin (Apache-2.0, Anthropic; see `LICENSE-UPSTREAM`). Changed: the prompts are condensed and reworded for Biorouter; the LaTeX template is corrected so that it matches the way it is built, as described below; the plugin's compile script is not carried over, because building the PDF belongs to another skill.

## When to run it

Only after the proof has a verdict of PROVED AS STATED or PROVED AFTER REPAIR from `proof-audit-rubric.md`. The pass changes the order and the wording, never the mathematics. If it changes a step, rerun the check on the changed text and say so. A solver is too attached to the scaffolding it used to find the proof, so give the verified text to a fresh subagent (the `no_tools` preset suffices) and ask it only to present, not to check.

## The questions, in order

1. **Hindsight shortcuts.** Now that the key step is known, is there a short argument that makes the machinery used to find it unnecessary? A long case analysis often collapses once an invariant is spotted. If a proof splits into cases and one case resists, ask whether the hard case's own hypothesis implies something strong about an intermediate object that removes the split.
2. **Overkill.** Is any bound stronger than the next line uses, or any construction more general than the claim needs? If a doubly exponential function works and a linear one also works, use the linear one; the reader will wonder what the large one is hiding.
3. **What to cut.** Delete sanity checks, dead ends backed out of, and remarks such as "note that X (we do not use this)". If a paragraph can go and the proof still holds in the reader's head, remove it.
4. **Lemma granularity.** Inline a lemma used once whose proof is three lines or fewer. Keep one standalone if it is used twice, or if its statement alone clarifies the structure. Give standalone lemmas descriptive names ("Dimension bound for the nuisance class"), not numbers alone.
5. **Order.** State the main result first, then the one idea that makes it work, then the details. There is almost always exactly one genuinely clever step; isolate it so the rest reads as routine by contrast.
6. **Step names.** Number the steps and name them ("Step 3: Fourier inversion and translation invariance"). Mark reductions: "We are reduced to showing that...".

## Anti-patterns to fix

- Exposition in the order of discovery ("first I tried X, which led to Y"). State Y.
- A bound parametrically stronger than what the next line consumes. Weaken it to the tight version.
- "Trivial", "obviously" and "a standard argument shows". If it is trivial, one sentence suffices; write the sentence.
- Generality that adds indices and no insight, such as general n when only n = 3 is asked and the general case teaches nothing.
- A lemma stated, proved, used once and three lines long.
- A case split with no statement of why these cases or which one carries the content.
- A page of computation with no signposts.
- A cited theorem with no precise name. Write "Slutsky's theorem" or the theorem and its source, and say that it is cited from memory when it is.

Aim for a document in which a strong graduate student could rebuild every suppressed detail and an expert could skim only the step names and nod.

## The file

Write one complete `.tex` file with its own preamble, so it compiles on its own. It states the problem exactly, states the theorem in full (including the answer when the answer is yes, no or a value), puts structurally important lemmas before the proof and inlines the one-shot ones, and ends the proof with the visible conclusion. This template differs from the plugin's on purpose. The plugin's template was a complete document, while its build script wrapped its own preamble and `\begin{document}` around whatever file it was given, so feeding the template to the script produced two document classes and did not compile; and the template's separate theorem counters did not match the script's shared counter, so the same proof was numbered differently depending on the route. Here the file is whole, the counters share one sequence, and no wrapper is needed.

```latex
\documentclass[11pt]{article}
\usepackage[margin=1.25in]{geometry}
\usepackage{amsmath, amssymb, amsthm, mathtools}
\usepackage[shortlabels]{enumitem}
\usepackage{hyperref}

\theoremstyle{plain}
\newtheorem{theorem}{Theorem}
\newtheorem{lemma}[theorem]{Lemma}
\newtheorem{claim}[theorem]{Claim}
\newtheorem{proposition}[theorem]{Proposition}
\newtheorem{corollary}[theorem]{Corollary}

\theoremstyle{definition}
\newtheorem{definition}[theorem]{Definition}
\newtheorem{remark}[theorem]{Remark}

\begin{document}

\section*{Problem}
% Restate the problem exactly. No paraphrase.

\section*{Solution}

\begin{theorem}\label{thm:main}
% The full statement, with every hypothesis.
\end{theorem}

% \begin{lemma}[Descriptive name]\label{lem:key}
%   ...
% \end{lemma}
% \begin{proof} ... \end{proof}

\begin{proof}[Proof of Theorem~\ref{thm:main}]
\textbf{Step 1: [What this step accomplishes].}
% Display the equation a step produces; keep routine algebra inline.
% End a reduction with: We are reduced to showing that ...

\textbf{Step 2: [Name].}

\textbf{Step $n$: Conclusion.}
% One or two sentences that make the final computation or contradiction land.
\end{proof}

\section*{Status}
% What is proved, what is cited from memory, and what is open.

\end{document}
```

Conventions: display math for what a step produces and inline math for the algebra on the way; cite a named result precisely; in an argument by contradiction state the false assumption plainly and name the collision ("a contradiction, since 0 > 0"); where an integer bound is available, write the ceiling.

## Building the PDF

This skill does not build the PDF. Hand the finished `.tex` file to `scientific-artifacts`, or to the LaTeX build skill once it is in the catalog. If neither is available and a LaTeX compiler is installed, two runs of `pdflatex -interaction=nonstopmode -halt-on-error proof.tex` in the file's folder produce `proof.pdf`. If no compiler is installed, give the person the `.tex` and `proof.md` and say that no PDF was built.
