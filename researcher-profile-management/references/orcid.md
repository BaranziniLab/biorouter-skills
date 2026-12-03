# ORCID

ORCID is a registry the researcher curates. It is not a bibliography or a citation index. A record holds what the researcher and member organisations (publishers, employers, funders, review services) chose to add and make public, and it says who asserted each item. It carries no citation counts and no full text, and its works list is often partial.

Adapted for Biorouter from the orcid-guide of cyanheads/orcid-mcp-server (Apache-2.0, Casey Hand): changed, shortened and rewritten, with the Biorouter limits below. See LICENSE-UPSTREAM.

## What to read, and what to leave

Read these sections of the person's own record, by iD:

- Person section: names and other names. Not the address list.
- Works: the list first, then detail only for the works you need, using the work identifiers the list returns.
- Employments, education, qualifications, distinctions, invited positions, memberships and services.
- Fundings, with detail only for the awards you need.
- Peer reviews and research resources, only if the person asks.

Leave out: the whole-record download (it can pass 10 MB), email addresses and phone numbers, and the researcher URLs and websites in a record (list them for the person; do not open them). A typed search by name, institution or keyword is a person search. Use it only to find the person's own iD, with an anchor, and never to list other people. Never run an institution-wide search.

If the Literature extension offers no ORCID route in this chat, ask the person to export their record or to paste the sections from their own ORCID page.

## Limits

The anonymous public service allows about 12 requests a second with a burst of 40 and 25,000 reads a day per network address, which an institution can share. Use far less. After a rate answer, wait the time the answer gives, try once more, then stop and say so. ORCID's terms forbid continuous polling of the registry and unsolicited use of addresses; do not set up repeated checks.

A tracked record read on a schedule, for example a daily check, is a different job and is not part of this skill.

## What this skill never does at ORCID

- It never writes. No add, edit, claim, merge or delete, and no member API. The person makes every change in their own ORCID account; give them the steps.
- It never signs in, asks for a token, or asks the person to mint one. A personal read token is the person's own credential and stays out of the chat and out of shell commands.
- It never treats an ORCID list as complete.

## Reading a works list

Types use ORCID's own vocabulary (for example journal-article, preprint, conference-paper, book-chapter, dissertation-thesis, software, data-set). Dates carry the precision that was deposited: a year, a year and month, or a full date. Do not pad a missing month or day. Undated works drop out of a year filter, so count them separately when completeness matters. A truncated response means incomplete; say so and ask for the works in smaller parts.

## Change list items an ORCID record usually needs

- A work in the person's publication list that the record lacks, with its DOI, so they can add it by DOI search in their account.
- A work in the record with a wrong type, a wrong year, or a duplicate group (two deposits of one work); the person can merge or delete in their account.
- A work in the record that is not theirs; the person removes it.
- An affiliation without an end date for a post that has ended.
- A visibility setting: whether an item is public is the person's choice; list the items and ask.
