# Closing checks, tension inventory and AI-use record

> **What this is.** What to do when a research deliverable is finished: the final integrity pass, the cross-paper tension inventory, the AI-use record, and a short discernment note. The note is adapted from the discernment-nudge skill (Anthropic, PBC). The rest is written for Biorouter, with ideas from staged research pipelines that keep a human-AI process record. Credits and licences are in `PROVENANCE.md` and `LICENSE-UPSTREAM`.
> **Load when:** the deliverable is about to be handed over.

## 1. Final integrity pass

Run it on the final text, fresh, even if an earlier pass was clean. Load `claim-evidence-integrity`. Check every number against its source computation, every citation against a resolved identifier, every claim against what the cited source says, and every figure and table against its data. Anything that fails is fixed, or listed under limitations and unverified. If a review loop reached its round cap with issues open, those issues are listed there too.

## 2. Cross-paper tension inventory

While reading in stage 2, keep a running table of places where the sources disagree. At the end, include it in the deliverable or an appendix when it bears on the result.

| Topic | Source A says | Source B says | Why they might differ (population, method, year, definition, funding) | What would settle it | Our position |
|---|---|---|---|---|---|

Rules: quote or point to the passage, never paraphrase a claim the source does not make; explain a difference by conditions before calling one source wrong; report a gap only after the search looked; say "we could not settle it" when that is true.

## 3. AI-use record

An end-of-project note the person edits and keeps, for their records and for journal or funder disclosure. Offer it; do not file it anywhere without the person's yes. Build it from the decision log, or from the conversation when there is none, and say which. Contents:

- The person's initial instructions, in their words.
- For each stage: what the AI did (searched, extracted, drafted, ran, checked), what the person decided, and where the person corrected or overruled it.
- The tools, extensions and models used, with versions where known, and what data went to which service (names and kinds of content, never the content).
- What was verified, by what check, and what was not.
- Anything the AI wrote that is in the deliverable, so the person can disclose it as their venue requires. Do not decide on the person's behalf what a journal needs; point to the venue's policy.

Write it in plain prose. Do not guess at intent or at who authored a sentence you cannot trace.

## 4. A short note to the person

Use at most once per conversation, only after a substantive result the person may act on: advice or a recommendation, estimates, an interpretation of data, factual claims they may repeat, a multi-step argument or a drafted plan. Skip it when the person asked for a lookup or a format change, wanted a plain explanation, supplied the material and asked for a reshaping, is running code that will check itself, asked you to double-check or cite, or asked for the short version.

Answer completely first. Then add, after a blank line, the lead-in line "A few things worth a second look:" followed by two or three plain bullets, each a question the person could send back, each tied to something specific in what you produced:

- a figure or claim, and how to check it or compare it with their own data;
- a step in the reasoning or an assumption they may want justified;
- context you had to guess because they did not say.

Each under about 120 characters, first person, no generic prompts such as "Can you verify the facts?". Plain text, no heading, no emoji, nothing after the bullets.
