# Design interview: from a vague wish to a one-page specification

Use this when the person has a repeated pain but not yet a clear idea of what to build, for whom, or why. The interview stays in the chat. It ends in a one-page specification that the person edits and that you hand to `develop-biorouter-skill` or `develop-biorouter-extension`.

## Ground rules

- Keep it in the chat. Do not save transcripts or state files, do not read earlier interviews, and show the specification as the person's draft.
- Describe roles, not people: "the study coordinator", not a name. No care dates, record numbers, identifying places or unpublished results. For a scenario, use a composite or invented case.
- Ask two follow-up questions at most on any one subject, then move on.
- Offer mood or feeling questions as optional. Never push for them.

## The arc

Work through eight phases in order. Each has a landing criterion: leave the phase when you can state it in one sentence the person agrees with. The last phase before the close, guardrails, may be skipped for a quick sprint.

1. **Opening.** What are they trying to change about how they work, and what made them reach for something new today?
2. **Pain.** What about the current way wears them down, and which part is worst? Ask why that part bothers them specifically.
3. **Moment.** The last time it happened: where were they, and what had just happened? Ask for the scene, not a summary. A composite or invented case is fine.
4. **Cost.** What does it cost when it happens, in time, energy and what else it affects, in a typical week?
5. **After.** If this were handled tomorrow, what would feel different, and what would they do with the time or energy back?
6. **Shape.** What triggers it, what is the smallest thing the tool must do to help, and where does the person want to be in the loop?
7. **Guardrails.** What would make them regret using it, and where must it stop and check in?
8. **Close.** Read back the specification, correct it with them, and agree the next step.

Phrase the framing as a job story: "When (the moment), I want to (the progress), so I can (the outcome)".

### Forces of progress

When the answers stall, probe the four forces, one at a time and only as they come up: the push of the current situation, the pull of the new idea, the habit of the old way, and the anxiety about the new one. Ask about moments, frustrations and hopes, not features.

### Interview styles

Offer the person a style, and change it if it is not working:

- **Conversational:** reflect a specific phrase back before the next question, and go deeper on what they just said.
- **Scenario first:** open each thread with "walk me through a specific time".
- **Socratic:** chain "why" questions to stress-test assumptions, kindly.
- **Brisk form:** one direct question per item, short answers, no small talk.

How deep to go: a sprint takes about seven questions, a standard interview about twenty, and a deep one up to about thirty-five. Stop earlier if the person says done.

## The one-page specification

```
Title:
Who it is for (a role):
The job story:
Current situation and struggle:
Forces for and against:
Inputs (source, tier) and outputs (shape, destination):
Boundaries: never / needs a yes / may run alone:
Access needed (and where credentials will live):
Test task and success measure:
Open questions:
```

The specification contains no data, no names and no credentials. If it names a private input and an outside destination, flag that line for the person.

## Source

Adapted from the skill-studio skill in glebis/claude-skills (MIT, Copyright (c) 2026 skill-studio contributors, in the repository of Gleb Kalinin): the eight phases, the forces framing, the interview styles and depth levels, and the specification idea, rewritten as plain guidance with new wording and landing criteria. Its command-line tool, coverage tracking, voice mode, session analysis, design map and files are not used. The forces of progress framing is credited in the source to Alan Klement (jobs to be done), who built on the work of Bob Moesta and Chris Spiek, and job stories were first used at Intercom. See `LICENSE-UPSTREAM`.
