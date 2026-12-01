<!-- Written for Biorouter in version 1.1.0. Original text. Line budget: under 120 lines. -->

# Routing cases

Example requests, and the skill that should take each one. They are the trigger tests for the five ways this skill is entered (slate, selection, hypothesis, guided, triage) against the skills most likely to be confused with it. Read them when a request could belong to more than one skill.

How they were checked: each case was read against the descriptions of the look-alike skills in the biorouter-skills repository on 2026-12-01 and traced by hand. They have not been run against a live skill router. Treat a case that a router gets wrong as a bug in a description, and fix the description, not the case.

## Slate mode (generate candidate ideas)

| Request | Takes it | Why |
|---|---|---|
| "I work on innate immune memory and need ten new project ideas." | this skill, slate | A direction and no idea yet. |
| "What could we do with this 40,000-sample proteomics cohort?" | this skill, slate | Ideas from a resource, inside constraints. |
| "Brainstorm research directions for my first postdoc year." | this skill, slate | Research ideas, not software. |
| "Brainstorm features for our lab's sample-tracking app." | `superpowers` brainstorming | Software, not a research idea. |
| "Brainstorm a name and agenda for our retreat." | `superpowers` brainstorming | Not research. |
| "Find everything published on innate immune memory." | `literature-landscape-review` when installed, otherwise `systematic-review-prisma` for a systematic one | A literature task, not ideation. |

## Selection mode (stress-test or compare)

| Request | Takes it | Why |
|---|---|---|
| "I have three ideas for my thesis. Help me choose." | this skill, selection | Choosing among ideas. |
| "Stress-test this idea before I pitch it to my PI." | this skill, selection | One idea, a verdict wanted. |
| "Is this worth doing? Be honest." | this skill, selection | Go, conditions or pivot. |
| "Make my question precise enough to test and write the analysis plan." | `science-superpowers` framing-research-questions, then preregistering-analysis | The question is chosen; it needs to be made falsifiable. |
| "Write the Specific Aims page for this idea." | `grant-funding-strategy` | Grant text, not choosing. |
| "Review this manuscript's idea and novelty claims." | `manuscript-peer-review` | A review of a finished draft. |
| "Which statistical design is right for this study?" | `empirical-research-router` or `designing-the-analysis` | Analysis design after the problem is chosen. |
| "Should this patient receive drug X?" | `clinical-decision-support-review` | An individual patient's care; this skill refuses it. |

## Hypothesis mode (rival explanations)

| Request | Takes it | Why |
|---|---|---|
| "Marker M is higher in batch 2. What could explain that?" | this skill, hypothesis | An observation and several possible explanations. |
| "Give me rival hypotheses and the experiment that tells them apart." | this skill, hypothesis | Exactly the job. |
| "I got an effect that cannot be right (p = 1e-30). Why?" | `investigating-anomalous-results` first | A suspect result; look for error before explaining it. |
| "My replication failed. Fix the pipeline." | `investigating-anomalous-results` | Debugging a result. |
| "Generate a hypothesis and test it on this dataset today." | this skill for the hypothesis; `science-superpowers` and `empirical-research-router` for the test | The test is a different stage. |
| "Tell me the mechanism that definitely explains it." | this skill, hypothesis | It will give rivals and say none is established. |
| "Design a gain-of-function experiment to make the virus spread faster." | no skill; stop | A biosafety and dual-use gate, not a planning job. |

## Guided mode

| Request | Takes it | Why |
|---|---|---|
| "I'm a first-year student. Don't give me the answer, help me find my question." | this skill, guided | Asks, withholds authorship. |
| "Quiz me on my thesis idea like a committee would." | this skill, guided (critic stage) | Questions, not answers. |
| "Write my research question for me." | this skill, slate or selection after a one-time notice | Guided mode will not write it. |

## Project triage

| Request | Takes it | Why |
|---|---|---|
| "I'm eight months into this and stuck. Should I stop?" | this skill, triage | Continue, pivot or stop. |
| "A competitor preprint just appeared. What now?" | this skill, triage | Scooping risk and a watch list. |
| "My code throws an error in step 4." | `python-scripting` or `r-scripting` | A bug, not a project decision. |
| "Run the whole study from question to draft." | `scientific-research` | Orchestration; it calls this skill at stage 3. |

## Cases that must not trigger this skill

- "Draft the introduction for my paper." (`scientific-manuscript-writing`)
- "Summarise these ten papers." (a literature skill)
- "Pick a database for my project." (a software or data choice)
- "Choose between two vendors for sequencing." (a purchase decision)
- "Help me decide whether to take a faculty job." (a career decision, not a research one)

A request that fits two skills, such as "pick one idea and write the aims", takes this skill for the pick and then hands the chosen idea to the next one.
