# Absolute versus relative risk, and natural frequencies

A relative figure with no baseline can make a small change sound large or a large one sound small. A reader needs both the starting level and the change.

## Rules

1. **Give the absolute figures first.** "14 out of 100 people had a fall, compared with 21 out of 100" says more than "a one-third reduction".
2. **If you give a relative figure, give the baseline next to it.** "A 33 percent lower risk, from 21 out of 100 to 14 out of 100."
3. **Use natural frequencies** (counts out of a group of people) rather than percentages or probabilities for readers who are not used to them. Pick one group size and keep it through the text so numbers can be compared: 100, 1,000 or 10,000, whichever keeps the counts above about one. `risk_formats.py` warns when a count falls below one and names a larger group; follow it.
4. **Compare in the same group size.** Do not say "7 in 100" in one place and "3 in 1,000" in another for the same outcome.
5. **Use the paper's figures.** Event counts and denominators from the paper are used as they are. A figure you work out from two of the paper's numbers is derived. Mark it "derived from the paper's numbers", show the inputs, and give it only when both inputs come from the paper.
6. **Say over what time and in whom.** A risk without a time period is not a risk.
7. **Say what the figure is.** A risk ratio, an odds ratio and a hazard ratio are different things. Do not call one by another's name.
8. **Round gently and say so.** Rounding 13.6 out of 100 to "about 14 out of 100" is fine. Do not round a figure so far that a difference disappears or appears.
9. **Do not add a number the paper does not support**, such as a lifetime risk, a cost or the number of people helped nationally.
10. **Say if the finding is about the average.** A mean difference says nothing about any one person.

## What to refuse to convert

- **A hazard ratio** is not a risk ratio. It compares rates over time. Without the paper's own event rates or risks at a stated time, do not state an absolute risk from it.
- **An odds ratio** can be turned into a risk with a baseline risk, but when the outcome is common the odds ratio looks much larger than the risk ratio, and quoting it as "times as likely" overstates the result. Convert with a baseline, say what the baseline is and where it came from, and explain that the figure is derived.
- **An adjusted ratio** paired with an unadjusted baseline gives a figure that nothing in the paper shows. Use the baseline the model used, or do not convert.
- **A result from a model or a meta-analysis** that gives only a pooled ratio. Take a baseline from the same source, or leave the ratio and state that the paper gives no absolute figures.
- **A surrogate marker** (a lab value) described as a clinical outcome.

## Number needed to treat or harm

The number needed to treat is one divided by the absolute risk difference, rounded up. It depends on the time period and the baseline. It is a useful summary for clinicians and is often confusing for lay readers. For patients and community members, give the natural frequencies and leave the number needed to treat out unless the paper states it.

## Examples

Invented example. Source: 20 of 100 people had an event without the programme and 12 of 100 had one with it.

- Absolute: "20 out of 100 people had a fall without the programme and 12 out of 100 with it."
- Difference: "8 fewer out of 100" (derived from the paper's two counts).
- Relative: "A 40 percent lower chance of a fall, from 20 out of 100 to 12 out of 100" (derived).

The command `scripts/risk_formats.py` produces these forms from the paper's counts, each labelled derived.

## Reference

Gigerenzer, G., Gaissmaier, W., Kurz-Milcke, E., Schwartz, L.M. and Woloshin, S. (2007). Helping doctors and patients make sense of health statistics. Psychological Science in the Public Interest, 8(2), 53-96.
