# Audit: is the evaluation itself sound?

Run this before building on an existing evaluation, before the first full paid pass of a new one,
and again before comparing variants. A broken evaluation gives confident numbers that point the
wrong way, and the most surprising results are more often bugs in the evaluation than facts about a
model. The checks are adapted from the eval health checklist in Anthropic's `claude-api` skill
(Apache-2.0; see `LICENSE-UPSTREAM`), rewritten and extended for biomedical work. Look at the
evaluation's code, configuration and data, not its README.

First run it end to end on a handful of cases, or find a recent results file. A surprising number of
quality discussions are about code that does not run.

## 1. Task design

- **Unambiguous success.** Would two independent experts shown the same output agree on pass or
  fail? If not, scores reflect the grader's opinion. Watch for under-specified tasks (a required
  filename or format left unsaid) and over-specified ones (a recipe that leaves nothing to decide).
- **A reference solution exists and passes.** Each case should ship at least one answer that passes
  the grader. A 0 percent pass rate across every system is more often a broken case than a hard one.
- **Labels are right.** Re-derive the expected answer for ten items yourself. Widely used benchmarks
  carry meaningful label error, which caps what any model can score.
- **Coverage in both directions.** Does the set cover what the deployment will see (every task type,
  population and difficulty it will meet)? And does everything in the set belong there? Count
  items by tag, and name the empty cells.
- **No answer is not a negative answer.** Where "nothing found" is a valid answer (detection,
  retrieval, abstention), the set needs cases whose correct answer is "nothing", and the grader must
  tell a model that asserted a negative from one that produced no answer.
- **Gold provenance.** Where did each label come from, and is the source independent of the systems
  tested? Gold taken from a model under comparison rewards imitation.
- **Answerable from memory.** Could a well-read model answer without doing the intended work? If so,
  the item tests memory.
- **Duplicates and near duplicates.** Count them; they inflate agreement and leak between parts.

### For a large set

1. A script over the whole set: duplicate rate, label balance, prompt and answer length
   distributions, missing fields, malformed rows.
2. A stratified read of 20 to 50 items against the checks above.
3. For sets beyond a few hundred, one isolated model call per item with a tight audit prompt that
   flags ambiguity, a suspect label, answerable-from-memory, a too-strict or too-lenient grader,
   and a shortcut. Ask the person before running it, since it costs a call per item, and use a model
   at the cases' tier.

## 2. Harness design

- **Infrastructure failures are kept out of scores.** Timeouts, rate-limit errors after retries,
  unparseable outputs, truncation, a tool that threw, a grader that crashed: each is recorded with a
  failure class in an errors file and none occupies a result slot or scores as a model failure.
- **Clean, isolated state for every trial.** No files, rows, history or environment variables left
  from a previous trial; no shared cache that lets one run hint at another.
- **The environment is complete.** Dependencies and fixtures exist. A case that fails for every
  system because a package is missing measures the environment.
- **Deterministic setup.** Pin seeds, sort anything whose order reaches the model or grader, and
  fix timestamps.
- **Scaffold limits separated from model limits.** A missing tool, a tight step budget or a template
  that drops context looks like a capability gap. Vary the scaffold with the model fixed to tell them
  apart.
- **Limits do not clip any case.** Compare the longest prompt and the longest correct answer with the
  context window and the output limit.
- **Retries are jittered and counted,** and a case that passed only on a retry is a fail under the
  default strict rule unless the person decides otherwise.
- **A wall-clock ceiling per case,** independent of stream liveness.
- **The served model is the requested model,** asserted on every call.
- **The evaluation configuration matches production:** prompt, tools, model version, sampling and
  scaffolding. Call the real entry point.
- **Full trajectories are saved:** every message, tool call, result and error, and the grader's own
  inputs and outputs.
- **Repeats are supported and variance is reported.**
- **Reproducible over time:** dependencies pinned, the case set and the grader versioned together.
- **Known good and known bad.** Run an oracle (the reference answers) that should score near 100
  percent and a null (empty output or a constant answer) that should fail. If the oracle fails, the
  harness or grader is broken; if the null passes, the grader is too lenient.
  `known_answer_tasks.py baselines` does this for the shipped tasks.

## 3. Metrics hygiene

- Token counts come from the provider's usage block, not from string length.
- Cost is derived from the recorded tokens and the price of the model that served the call, with
  cached rates, and the judge's cost is recorded separately.
- Cache-hit share is comparable across the variants compared.
- Latency covers the final successful request, not retries, backoff sleeps or queueing.
- For agents, record tokens, cost and time per model call and per tool call.
- Quality, cost and latency are reported together, as absolute numbers first.

## 4. Grader design

- The grader rewards what the prompt asks for (watch "at least X" against strictly more).
- It grades outcomes, not paths: a different valid route must pass.
- For an agent that acts on an environment, it reads the end state, not the transcript.
- It is not too rigid (whitespace, case, units, a sentence wrapped around the answer) and not too
  lenient (write a deliberately wrong but plausible answer and confirm it fails).
- It is **cheat-resistant:** hard-coding the expected output, reading the answer key, special-casing
  a test name, an empty string a lenient pattern accepts, a degenerate policy that satisfies the
  metric, an instruction injected into the judge's input.
- **The subject cannot reach the ground truth:** not in a file in the sandbox, not in a checked-out
  repository or its history, not in a prompt it can see, not on the web if it can search.
- Read a handful of outputs marked wrong. If more than about one in ten look like grader errors,
  fix the grader first.
- It is deterministic, or its variance is measured and reported.
- Atomic checks beat holistic scores; aggregation matches the question (fail on any for rare high
  harm, a mean for typical quality); partial credit cannot make "do nothing" optimal.
- It does not truncate or crash on the longest output; a grader crash is an error, not a model
  failure.

### When the grader is a model

Position, length and self-preference biases are checked, the judge never learns which output is the
reference, the rubric is concrete and checkable, the answer is treated as untrusted data, the
parse is deterministic, agreement with human labels is reported (well below 90 percent on clear
cases means another iteration), and negative controls (empty, "I don't know", a confident answer to
the wrong question) all fail. See `judges.md`.

## 5. Can it detect the change you want?

- Noise floor against headroom and the smallest change worth acting on (`analysis.md`, 5.5).
- Training and test parts come from the same population, drawn at random and stratified.
- The mechanism is wired: turn off the tool, memory or instruction the score is supposed to depend
  on and confirm the score drops, and that it engages in the transcripts.
- The headline recomputes from the raw rows; do not trust an aggregate field. Mean against sum and
  per-repeat against per-case mix-ups produce phantom breakthroughs.

## 6. Reporting what you found

Write findings as observations with a suggested change, with evidence (the file, the function, the
case id), because the evaluation's author often has context you lack. Lead with what could make the
numbers misleading: infrastructure errors scored as failures, "no answer" merged with "negative",
reachable ground truth, gold from a model under comparison, a split chosen by score, a noise floor
above the effect sought, a non-deterministic judge. Then list what only adds noise. Say when things
are fine; an audit that finds nothing wrong is a valid result.
