# Gates before you automate

A high score for "this is repetitive" is not a reason to automate. These checks come first. Each one has an action, and none of them is overridden by a good estimate of hours saved.

## Check 1: regulated or private data

If the work touches patient data, participant data, or anything under an institutional or legal rule, it stays in a private chat with a private model. It is never drafted toward a public service and never turned into something that sends data out. Point the person to their ethics board or privacy office for review before anything is built.

## The seven stop checks

Ask whether any of these applies. For each one that does, discuss how it would be handled before going further.

| Check | What to do |
|-------|------------|
| A high-stakes decision with no validation step (legal, clinical, financial) | A person must approve before anything is acted on. Choose a validation pattern below |
| Creative work where the person's own voice matters | Automate the support (gathering, formatting), not the authorship |
| Learning a skill the person needs to understand | Do not automate away the practice |
| Regulated setting (health, student records, finance) | Compliance review first, and see Check 1 |
| Only one person understands it and it is mission critical | Write it down and share the knowledge before automating |
| Requirements change often | The maintenance may cost more than the saving. Keep it a checklist |
| Different every time, high judgment | There is no pattern to automate |

## Validation patterns, with their limits

Pick one when the error cost is high or any check above applies.

- **A person in the loop (the default).** The tool prepares, the person reviews and approves, then it acts. There is no option that skips validation altogether.
- **A confidence threshold.** Only on a measured error rate from held-out examples, never on the model's own stated confidence, and never for regulated or irreversible work.
- **An audit trail.** Log what happened and spot-check a sample. The log lives in the same privacy tier as the data and is never the only control.
- **A staged rollout.** Shadow the manual work first, then assist, then monitor, then run alone. For regulated work, stop at "monitored" unless the responsible person signs off.

A validation pattern never replaces an approval or a privacy tier. It sits on top of them.

## Break-even

```
break-even weeks = (build hours + validation and shadow-run hours)
                   / (hours saved per week - maintenance hours per week - review hours per week)
```

Use hours the person gives you, not your own guesses. If the denominator is zero or negative, there is no break-even: say that the automation never pays back, and stop there. Say what a person would have to change (a larger saving, a smaller build) for it to pay back.

## What to hand back

A short note: which checks applied and what was decided, the validation pattern if one is needed, the break-even figure or "does not pay back", and a recommendation (build, build a smaller version, keep it manual, or do something that is not automation). Do not produce a score that turns "catastrophic if it breaks" into "automate now".

## Source

Adapted from the automation-advisor skill of glebis/claude-skills (Gleb Kalinin, MIT): the seven stop checks, the four validation patterns and the break-even idea, rewritten with gates first and limits on each pattern. Its scoring, its report writer, its web and voice interface and its files are not used. See `LICENSE-UPSTREAM`.
