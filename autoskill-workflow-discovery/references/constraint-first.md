# Find the real bottleneck before you automate

Automating a step that feels slow but is not the system's bottleneck adds no throughput. Most wasted automation effort dies here. Use this before you build a skill, a workflow, a loop or a schedule for repeated work, and again when a pile of half-useful automations leaves the person busy but stuck.

If the person already knows the constraint with confidence, skip to "Elevate".

## Three ways an automation idea fails, worst first

1. **It targets something that is not the constraint.** Even a flawless automation adds nothing, because the bottleneck still caps the system.
2. **It improves a local measure** (inbox zero, faster searching) while the real goal does not move.
3. **Feeling busy is not moving the goal.** Activity is not throughput.

## The method

Run it as a conversation, one focused question at a time.

**Step 0. The goal and its rate (a gate).** What is this work for, and what single rate rises when it succeeds: papers submitted a quarter, samples processed a week, patients' questions answered a day? With no measurable rate, stop and define one. "Hours saved" is usually a local measure or a cost, not throughput, so check it against the goal.

**Step 1. Identify the constraint.** Walk the flow from the start of the work to its result and list the steps. For each step ask for evidence, scored 0 to 3:

- throughput sensitivity: would the rate go up if this step were twice as fast? This is the decisive question;
- how long work waits before the step;
- how often the steps after it sit idle waiting for it;
- the gap between what the step can do and what it is asked to do;
- whether it is a policy or an approval gate (and whether it is a necessary condition that must stay);
- how annoying it feels (recorded, and kept out of the score).

`scripts/score_constraints.py` ranks three or more steps from those numbers and says whether the evidence is enough. See below for how to run it. Honor its verdict: `insufficient_data` means gather more, `ambiguous` means narrow the scope or the time window, `constraint_found` means go on. It also flags the trap of a step that is annoying but does not limit the rate.

**Step 2. Exploit it.** Before you build anything, get the most from the constraint as it is. Often a change that is not automation (stop interrupting it, batch the work, remove a hand-off) beats new tooling. Offer this first.

**Step 3. Subordinate.** Point everything else at serving the constraint. That can mean slowing or ignoring steps that are not the constraint. A buffer ahead of the constraint keeps it fed, and a rope that releases work no faster than the constraint can take it keeps the pile small.

**Step 4. Elevate.** Only now add capacity at the constraint, with one automation. Choose the lightest thing that serves it: a checklist, a skill, a hook, a workflow, an extension. Ask before creating any schedule, loop, hook, workflow, application or extension. Use `/schedule` only through its normal approval, never a system scheduler or a background service, and send extension work to `develop-biorouter-extension`.

**Step 5. Repeat.** The constraint moves once it is relieved. Name the likely next one and queue it. Do not keep polishing the step that no longer limits the work.

## Rules

- Never recommend automating something that is not the constraint. Say so plainly and redirect.
- Compliance, privacy, security and safety gates are never removed, shortened or approved automatically, and they are exempt from the throughput test. Never suggest a different permission mode or a public model to speed something up.
- Name local optima out loud when you see them.
- One automation aimed at the constraint at a time, not a backlog of five.
- Stop after the analysis. Build nothing until the person decides.

## What to hand back

A short constraint analysis: the goal and its rate, the constraint and the evidence for it, the cheapest fix that is not a build, the single automation and why it serves the constraint, the things not to automate (named), and the likely next constraint. Use roles, not names of people or study ids, and save it only if the person asks.

## The scoring script

Write the steps to a file (use a name in the project folder, and delete it afterwards), then run:

```
python3 -I scripts/score_constraints.py --input steps.json
```

```json
[
  {"name": "Collect consent forms", "throughput_sensitivity": 1, "wait_before": 1, "downstream_starvation": 0, "capacity_gap": 1, "annoyance": 3},
  {"name": "Ethics amendment review", "throughput_sensitivity": 3, "wait_before": 3, "downstream_starvation": 3, "capacity_gap": 2, "annoyance": 1, "policy_gate": true},
  {"name": "Write the summary", "throughput_sensitivity": 1, "wait_before": 0, "downstream_starvation": 0, "capacity_gap": 0, "annoyance": 0}
]
```

A step marked `policy_gate` or `necessary_condition` is scored and shown, but it is never nominated as the constraint and the note says to plan around its wait, not remove it. In the example above the ethics review is a gate, so the script does not name it: it reports `ambiguous` (the remaining steps are close and neither would raise the rate), lists the review under `exempt`, and the next move is to look for the step that limits the rate outside the gate.

The script reads only the file you name, writes JSON to the screen and never touches the network. Do not pipe model-written text into a shell string to feed it.

## Source

Adapted from the the-goal skill of glebis/claude-skills (Gleb Kalinin, MIT), which follows Eliyahu Goldratt's *The Goal*. Its scripts, its autonomy-ladder recommender, its panel mode and its reports are not used, and the scoring script here is written fresh. See `LICENSE-UPSTREAM`.
