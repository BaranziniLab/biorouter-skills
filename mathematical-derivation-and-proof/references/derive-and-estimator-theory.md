# Derive mode and new-estimator theory

> **What this is.** How to build a derivation when the target is not yet fixed (Derive mode), and how to develop the theory for a new estimator, test or interval: identification, influence function, asymptotic normality, variance estimation, method transfer and the simulation hand-off (new-estimator theory mode).
> **Status:** Current.
> **Audience:** the agent writing a derivation package or the theory section of a methods paper.

Adapted from the formula-derivation and proof-writer skills of ARIS (MIT, wanshuiyin), the identification-proofs skill and the simulation and DGP section of the numerical-auditor agent of compound-science (MIT, James Traina), and the method-transfer-engine and asymptotic-theory skills of Data-Wise claude-plugins (MIT). The wording is new. The asymptotic-theory material was rewritten, not copied, because the source states some results loosely; one such correction is marked below. Sources and licences are in `LICENSE-UPSTREAM` and `PROVENANCE.md`.

## Part 1. Derive mode

Use it when the person says the derivation is not yet organized: they do not know which quantity the formula should start from, several equations do not agree, or notes must become a paper-ready derivation. Do not use it to prove one fixed statement (that is Prove or Verify).

### The output is one of three

1. A coherent derivation package for the original target.
2. A reframed package with the object, assumptions or scope corrected, and the correction named.
3. A blocker report that says why the notes cannot support a coherent derivation yet.

Status words, exactly: `COHERENT AS STATED`, `COHERENT AFTER REFRAMING OR EXTRA ASSUMPTION`, `NOT YET COHERENT`.

### Steps

1. **Gather.** Read the file the person names, then any notes that file points to. If none is named, the target is `DERIVATION_PACKAGE.md` in the working folder; if it exists, read it and update the relevant section instead of duplicating it. Never write into a paper's section or appendix files unless asked.
2. **Freeze the target.** State what is being derived, and which of four things it is: an identity (exact algebra), a proposition (a claim needing conditions), an approximation, or an interpretation. State what the derivation will output. Do no symbolic manipulation before this is fixed. If the target, object, notation or assumptions are ambiguous, state the exact reading you use before deriving anything.
3. **Choose the invariant object.** Name the single quantity that organizes the derivation: an objective or loss, a total cost or energy, a conserved quantity or state variable, an expected metric. If the notes start from a narrower quantity, say whether it is the true top-level object, a proxy, a local slice or an approximation. Do not let a convenient proxy replace the real object without saying so.
4. **Normalize assumptions and notation.** Restate every assumption, symbol and regime boundary, and which quantities are fixed, adaptive or state dependent. Find hidden assumptions, undefined notation and scope ambiguities, and whether the chain already mixes exact steps with approximations. Keep the person's notation unless a cleanup is needed for coherence; a cleaner internal form is a derivation device, kept apart from the target.
5. **Classify every nontrivial step** as identity, proposition, approximation or interpretation, and never merge the categories without marking the transition. A step that is only interpretation is not presented as proved.
6. **Draw the derivation map.** List the target, the intermediate identities or lemmas it needs, the assumptions each step uses, where approximations enter, and where the special case and the general case part or collapse. A decomposition must be derived from the chosen global quantity; a split does not appear from one local variable.
7. **Write the package** with these sections: Target; Status; Invariant object; Assumptions; Notation; Derivation strategy; Derivation map; Main derivation (numbered steps, each labelled with its category); Remarks and interpretation. Add Open risks only for a specific unresolved issue. Define every symbol before use, never hide a gap behind "clearly" or "similarly", mark approximations, label a heuristic line as one, and say when the true object is dynamic but a simpler slice was analyzed.
8. **Final check.** The target is explicit; the invariant object is stable across the derivation; every assumption used is stated; each formula step carries the right label; no step silently switches objects; the special and general cases still belong to one line of theory; and the conclusion states its range of validity. If a coherent object, stable assumptions or an honest path from premises to result is missing, downgrade the status and write the blocker report instead of forcing a clean story.

A blocker report names the exact blocker (a missing object, unstable assumptions, a notation conflict, an unsupported approximation, or a theorem-level claim without enough conditions) and what extra assumption, reframing or intermediate derivation would be needed.

### When the target becomes a fixed claim

Once the exact claim, its assumptions and its notation are settled, switch to Prove or Verify. A proof package for a fixed claim has the same shape, with Claim in place of Target and the statuses `PROVABLE AS STATED`, `PROVABLE AFTER WEAKENING OR EXTRA ASSUMPTION` and `NOT CURRENTLY JUSTIFIED`. Before writing a proof, triage the claim against exactly those three: does the conclusion follow from the listed assumptions, is any cited theorem used outside its conditions, is the claim stronger than the available argument supports, is there an obvious counterexample or quantifier failure. Never silently strengthen the assumptions or narrow the claim to make a proof go through. If the statement is false as written, say so and give a counterexample or a repaired statement.

## Part 2. New-estimator theory

Use it for a new estimator, test, interval or design whose properties are still to be shown. The sequence is identification, then estimation, then inference, then a simulation check. A parameter that is not identified cannot be consistently estimated, and code will still run and print a number, so identification is shown before anything is estimated.

### 1. The identification argument

Write these seven things, in order, before claiming identification.

1. **Target parameter.** The exact functional, not "the effect". An average effect among compliers is not the average effect; the effect on the treated is not the effect in the population.
2. **Model primitives.** Observables, latent variables, structural equations, restrictions on errors, functional form, and the equilibrium concept if there is one.
3. **Source of variation.** What observable variation gives leverage: an instrument, a policy change across groups, a cutoff, a cost shifter. It must be distinct from functional-form assumptions.
4. **Key assumptions**, labelled A1, A2 and so on, each stated in population terms and each either testable or defended on substantive grounds: exclusion, rank or order, support, independence, monotonicity, continuity, parallel trends, positivity.
5. **The result**, by one of three routes. An explicit formula theta = h(P) is strongest, since it gives identification and an estimator. A moment condition E[m(X; theta)] = 0 whose only solution is the truth, with a Jacobian of full column rank for local identification (Rothenberg 1971), plus a separate argument for global uniqueness. An injectivity argument: equal distributions imply equal parameters.
6. **Regularity conditions**: support, rank, compactness, continuity, integrability, a unique zero, no anticipation, overlap.
7. **The link to estimation**: a plug-in formula, a GMM or estimating-equation estimator, or a maximum likelihood estimator, and the consistency statement it earns.

Local identification does not give global identification. Identification at the rank condition fails when a parameter enters only through a function of itself (a product, a ratio, a sum). When point identification fails, describe the identified set and say so; do not report a point estimate with a sensitivity caveat in its place.

A proposition skeleton:

```latex
\begin{assumption}[Model restrictions]\label{ass:model}
  (i) the structural equation holds almost surely; (ii) exogeneity of the instrument;
  (iii) relevance, with the rank condition stated; (iv) support; (v) compactness of the
  parameter space; (vi) continuity or differentiability of the moment function.
\end{assumption}
\begin{proposition}[Identification of $\theta_0$]\label{prop:id}
  Under Assumption~\ref{ass:model}, $\theta_0$ is the unique element of $\Theta$ with
  $\mathbb{E}[m(X;\theta)] = 0$.
\end{proposition}
\begin{proof}
  Step 1 (the model implies the moment condition). Step 2 (the rank condition gives local
  injectivity, by the implicit function theorem). Step 3 (global uniqueness).
\end{proof}
```

Formal proof is required when a new identification strategy or estimator is proposed, when the assumptions are non-standard, when uniqueness is not obvious (a fixed-point or equilibrium argument), when a reviewer raised an identification concern, or when the paper is methodological. An informal argument is enough when a well-known method is applied under its standard assumptions.

| Setting | Key assumption | What to check | Where it usually fails |
|---|---|---|---|
| Instrumental variable | Exclusion and relevance | The instrument affects the outcome only through the exposure; the rank condition | A direct effect, a weak instrument. Mendelian randomization is this with a genetic variant as the instrument and pleiotropy as the exclusion failure |
| Local effect from a binary instrument | Exclusion, independence, monotonicity | The estimand is the effect among compliers | Defiers; reading it as the population effect |
| Randomized trial with non-compliance | Randomization, exclusion of assignment | Intention to treat is identified; a per-protocol effect needs more | Differential dropout, post-randomization selection |
| Difference in differences | Parallel trends and no anticipation | An event-study check of pre-trends | Differential trends; staggered timing with heterogeneous effects |
| Regression discontinuity | Continuity of potential outcomes at the cutoff | A density test and covariate smoothness | Manipulation of the running variable |
| Non-parametric IV | Completeness | The map from functions to conditional expectations is injective | A discrete instrument |

### 2. Influence function, consistency and asymptotic normality

1. **Define the estimator** as the solution of an estimating equation, the minimizer of a criterion, or a smooth function of those.
2. **Consistency.** For a criterion $M_n(\theta)$, show that it converges uniformly in probability to $M(\theta)$ over a compact set (or give an envelope condition), that $M$ has a unique maximizer at $\theta_0$, and that $M_n$ is continuous. State the mode of convergence you prove.
3. **Expansion.** Let $\psi$ be the estimating function, with $\hat\theta$ solving $\mathbb{P}_n\psi(O;\theta)=0$. A Taylor expansion about $\theta_0$ gives
   $$\sqrt n(\hat\theta-\theta_0) = -\big(\mathbb{P}_n\dot\psi(\tilde\theta)\big)^{-1}\sqrt n\,\mathbb{P}_n\psi(O;\theta_0),$$
   with $\tilde\theta$ between the two. Show that $\mathbb{P}_n\dot\psi(\tilde\theta)\to A:=E[\dot\psi(O;\theta_0)]$ in probability by naming the condition that makes it so (a Lipschitz derivative in a neighborhood, stochastic equicontinuity, a Donsker class), and that $A$ is non-singular.
4. **The influence function.** The estimator is asymptotically linear: $\sqrt n(\hat\theta-\theta_0)=n^{-1/2}\sum_i\phi(O_i)+o_p(1)$ with $\phi(O)=-A^{-1}\psi(O;\theta_0)$, which has mean zero. The asymptotic variance is $E[\phi\phi^\top]$. For a functional $T$ of the distribution, $\phi$ is the derivative of $T$ at $P$ in the direction of a point mass at the observation. Examples: the mean has $\phi(y)=y-\mu$; the variance has $\phi(y)=(y-\mu)^2-\sigma^2$; the $p$-quantile has $\phi(y)=\big(p-\mathbf 1\{y\le q_p\}\big)/f(q_p)$; a regression coefficient has $\phi=E[XX^\top]^{-1}X(Y-X^\top\beta)$.
5. **Asymptotic normality.** Combine step 3 with the central limit theorem for the score (Lindeberg or Lyapunov when the terms are not identically distributed) and Slutsky's theorem for the random Jacobian. The limit is normal with variance $V=A^{-1}BA^{-\top}$, where $B=E[\psi\psi^\top]$.
6. **Variance estimator.** The sandwich replaces $A$ and $B$ by sample averages at $\hat\theta$: $\hat V=\hat A^{-1}\hat B\hat A^{-\top}$. Show it is consistent. It is valid only if the influence function is correct, so a misspecified nuisance model gives a wrong variance. For a smooth $g$, the delta method gives variance $g'(\theta_0)^\top V\,g'(\theta_0)$ and needs $g$ differentiable at $\theta_0$.
7. **Where the bootstrap fails.** A non-differentiable functional, a parameter on the boundary of its space, and a super-efficient estimator all break the nonparametric bootstrap. Say which one the new estimator is exposed to.

Correction to a common statement. The asymptotic-theory notes this skill adapts say that a doubly robust estimator needs the product of the two nuisance errors to be $o_p(n^{-1/2})$ and then say that two rates of $n^{-1/4}$ suffice. Two rates of exactly $n^{-1/4}$ give a product of order $n^{-1/2}$, which is the order of the sampling error, so the remainder is not negligible. The product of the rates must be $o_p(n^{-1/2})$: each rate strictly faster than $n^{-1/4}$, or one faster and one slower. Cross-fitting or a Donsker condition is also needed so that the nuisance estimates do not contaminate the empirical process term.

An efficiency claim needs its own derivation. The efficient influence function is the projection of any influence function onto the tangent space of the model; an estimator is efficient when its influence function equals it. State the model, the tangent space and the bound before using the word "efficient". Do not assume that efficiency carries over when a method is moved to a new setting.

A result template:

```latex
\begin{theorem}[Asymptotic distribution]
Under Assumptions A1 to An: (i) $\hat\theta_n \to \theta_0$ in probability;
(ii) $\sqrt{n}(\hat\theta_n-\theta_0) \to N(0,V)$ in distribution, with
$V = A^{-1} B A^{-\top}$; (iii) $\hat V \to V$ in probability.
\end{theorem}
```

### 3. Stochastic order and modes of convergence

Say which mode every statement uses: almost sure implies in probability implies in distribution, and none of the reverse. Use O_p(1) for bounded in probability and o_p(1) for tends to zero in probability, and declare, for every rate, what it is uniform over (the parameter, the dimension, the number of groups). A constant that depends on d, n or K is not a universal constant. See `proof-audit-rubric.md` for the checklist.

### 4. Method transfer

Before borrowing a method from another setting, make the transfer table. It says what carries over and what does not.

1. **Source.** The estimand, the estimator, every assumption with the role it plays in the proof, the properties proved and how, the algorithm and its cost.
2. **Target.** The data, the estimand, why existing methods are inadequate, and which assumptions the person is and is not willing to make.
3. **Structure map.** A table of source objects against target objects, a table of source assumptions against their target versions (transfers, fails, needs modification), and three lists: what transfers directly and why, what needs modification and how, what does not transfer and what is lost.
4. **Gaps.** Violated assumptions (for example independence in clustered data), changed properties (a rate that drops from $n^{-1/2}$ to $n^{-1/4}$), and new computational difficulty.
5. **Adapted design.** The estimand, the estimator, the algorithm, the modified assumptions with the source assumption each corresponds to, and the properties you conjecture (conjectures, not claims).
6. **Verification plan.** The proofs to be given (identification, consistency, asymptotic normality, efficiency if claimed) and the simulation scenarios, including a comparison to an oracle and a stress test aimed at the likeliest failure.

Common failures: relying on an assumption the source never stated (for example independent observations); a word that means different things in two fields (independence, exogeneity); lost efficiency; an algorithm that breaks on ill-conditioned problems; and a transfer that works in one case and is claimed for all. A quick feasibility read: same mathematical structure, translatable assumptions, same data requirements, theory that applies, similar computation. Where the answer to the first two is no, expect new proofs, not a citation.

### 5. The simulation hand-off

A derivation is not finished until a simulation has had a chance to contradict it. Hand it to `statistical-modeling-bayes`, written in ADEMP terms (Morris, White and Crowther 2019, Statistics in Medicine 38: 2074 to 2102): the aims, the data-generating mechanisms, the estimands, the methods compared, and the performance measures.

- **Data-generating mechanisms.** At least three: a correctly specified baseline, a moderate violation of the key assumption, and a severe one, so that the point where the estimator stops working is visible. Vary one assumption at a time, with errors from the normal and from a skewed or heavy-tailed law, and dependence structures when clusters or repeated measures exist. Calibrate to empirical moments and cite them, or say the values are invented.
- **Design.** A grid of sample sizes from small to large that includes the person's own; for clustered data also vary the number of clusters. Use at least 1,000 replications for coverage and size, 2,000 to 5,000 as a standard, and report the Monte Carlo standard error of each metric (for a proportion $p$ over $R$ replications, $\sqrt{p(1-p)/R}$).
- **Measures.** Bias, median bias, root mean square error, empirical coverage of a nominal 95 percent interval, empirical size at the 5 percent level, power at a grid of alternatives, interval length, the convergence rate and the share of extreme estimates. Bias and error alone, without coverage and size, hide an interval that is too narrow.
- **Discipline.** Fix the seed and record it. Store convergence status with each replication; a solver that quietly returns its starting value is worse than one that stops. Check that each simulated data set contains enough variation to identify the parameters (first-stage strength, within-unit variation, common support) before running the estimator.

`scripts/sandwich_check.py` is a small instance, on invented data: it compares a derived sandwich variance with the Monte Carlo variance of a least squares slope under heteroskedastic errors. At n = 200, 2,000 replications and seed 20261201, the Monte Carlo variance is 0.0632, the mean sandwich estimate is 0.0645 (ratio 1.02) with coverage 0.950, and the naive variance estimate is 0.0426 with coverage 0.890. A derivation that predicts the first and fails the second has found its own error.

### The package

Write `THEORY_PACKAGE.md` (or the file the person names) with: Target and estimand; Model; Identification (the seven parts, with status); Estimator; Consistency; Asymptotic distribution and influence function; Variance estimator; Method-transfer table if a method was borrowed; Simulation plan in ADEMP terms; Status (what is proved, what is a conjecture, what is cited from memory); Open risks. Mark each result with its category from `proof-audit-rubric.md` and run Verify mode on the proofs before calling the package done.
