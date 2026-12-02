# What not to capture

A skill, a rule or a note that outlives the session should record what is true for the long run. The most harmful thing to capture is operational noise: a passing failure written down as if it were a fact. Loaded into every later session, it becomes a refusal the agent quotes against itself months after the real cause is fixed. Run this gate on every proposed rule, checklist line or note before you recommend it.

## The four classes to refuse

| Class | Example (do not store) | Store instead |
|-------|------------------------|---------------|
| Failure specific to one machine | "pip failed: No module named torch", "command not found" | The fix, the missing dependency or the correct setting |
| Transient error | A rate limit, an out-of-memory stop, a refused connection | Nothing, because it clears by itself, or the retry or backoff that worked |
| Claim that a tool cannot do something | "The reviewer cannot handle long files", "this extension is broken" | The workaround, or "needs setting X". Never "tool cannot do Y" |
| Story about one run | "In run 47 the loss spiked at step 300" | Only the general rule it implies, if any ("a learning rate above 3e-4 diverges on this model") |

The main rule: store how to fix it, what is missing, or the workaround. Never store that something cannot work. A negative claim about your own tooling is the most dangerous kind to capture, because it is loaded everywhere and nobody checks it again.

## How to apply it

- Read each proposed rule and ask which class it falls in. If it falls in one, rewrite it as the fix or drop it.
- A real research finding about a method or a model ("our method fails on long sequences") is not operational noise. Keep those, with the evidence for them.
- A note that is an operational remark dressed up as a finding is the one to catch by judgment. Ask whether it would still be true after the next software update.
- You may reject a proposed rule yourself. You may not accept a rule that would become load-bearing on your own say-so: the person approves what goes into a skill or an instructions file.

## Source

Adapted from the capture anti-pattern guide in ARIS (Auto-claude-code-research-in-sleep, wanshuiyin, MIT licence, Copyright (c) 2026 wanshuiyin), which adapts the "do not capture" list of the background review in hermes-agent (Nous Research, MIT licence, Copyright (c) 2025 Nous Research). Reworded for Biorouter. The mechanical filter script of the source is not used. See `LICENSE-UPSTREAM`.
