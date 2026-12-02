# What the detector finds, and what it misses

> **What this is.** The layers of `scripts/text_detect.py`, the identifiers each one looks for, and the recall measured on invented text.
> **Status:** Current, for version 1.0.0.
> **Audience:** the person who decides whether a placeholder copy may leave the institution, and the agent that explains a run.

## The layers

Every layer runs on every part of every file. None can be turned off, and a layer that raises an error, finds nothing in its own built-in test text, or leaves part of the text unread stops the run with nothing written.

| Layer | Finds |
|---|---|
| `patterns` | The identifier patterns and date finder of phi-deidentification (`scripts/phi_patterns.py`, copied unchanged): dates in many forms, record, account, plan, licence and device numbers, Social Security numbers, telephone numbers, email and web addresses, IP addresses, ZIP codes, street addresses, ages over 89, labelled names |
| `labelled` | Names after a label (`Patient:`, `Mother:`, `Signed by:`, `Referring:`), after a title (`Dr.`, `Mrs.`), after a relationship word (`her husband`, `his daughter,`), after `named` or `known as`, and after `seen by` or `spoke with`; employers and schools after `works at`, `employer:`, `attends`; record numbers of seven or eight digits written alone; dates written with a two-digit year |
| `addresses` | Street addresses (number, street name, suffix, unit), post office boxes, and about 225 US and well known world cities |
| `gazetteer` | Capitalised words that are English given or family names from `scripts/names_en.py` (about 510 given names and 550 family names across English, Spanish, Chinese, Korean, Vietnamese, Indian, Arabic, African, Italian, French, German, Slavic and Jewish names): a given name alone, or two name words together |
| `terms` | Each name or number on the person's own terms file, case blind, whole words |

After the layers, one more pass finds every other place the same value stands: a name found once is found again as the full name, as a surname or given name alone, and in capitals; a number or address found once is found wherever it repeats.

Matching is offset preserving. Before the layers read it, the text is changed one character at a time: invisible format characters (zero-width characters, bidirectional marks, soft hyphens) are dropped, and fullwidth, compatibility and no-break characters become their plain forms. Each span found is mapped back to the original characters, so nothing shifts and a name split by a zero-width character is still found whole.

## What was measured

`python3 -I scripts/deid_text.py measure` generates invented notes and invented sentences with the position of every identifier known, and counts an identifier as found only when every one of its characters is covered by a span the detector returned. The figures below are in [recall.json](recall.json), and a test fails if the file and the measurement ever differ. Nothing was measured on a real note, a real name or a real record.

### Generated notes (60 notes, seed 20261201)

Each note carries a name, dates, a record number, a telephone number, an email address, a street, a city, a ZIP code, an age over 89, an employer and a Social Security number, in forms the detector's author knew when writing it. The recall on these is high because the notes are made to the detector's measure, and it is quoted for the part that is not: names.

| Names in the notes | Found |
|---|---|
| In the lists, after a title, label or relationship word | 90 of 90 |
| Not in the lists, after a title, label or relationship word | 90 of 90 |
| In the lists, bare ("Maria called") | 30 of 30 |
| Not in the lists, bare ("Velmira called") | **0 of 30** |
| A surname alone after the full name appeared earlier | 60 of 60 |

Every other kind of identifier in these notes was found: 60 of 60 for addresses, ages, emails, record numbers, employers, cities, telephone numbers, Social Security numbers and ZIP codes, and 180 of 180 for dates. On 18 invented sentences with no identifier (a drug, a disease named for a person, a catheter, a weekday) the detector marked nothing; that is too small a test to say how often it marks something that is not an identifier in real notes. It does so for words such as a family name beside a given name, or a city that is also a person's name.

### Hand-written sentences

Two sets of invented sentences, in forms the generated notes do not use (a surname with a hyphen or an apostrophe, `Mr. and Mrs. Okafor`, `cc:` lines, relationship words, an interpreter, a pastor, an employer, a school, a telephone number with an extension, an age on its own).

- The first set (48 identifiers) was used to improve the detector, so its figure, 44 of 48, says what the author fixed and nothing more.
- The second set (39 identifiers) was written after that and not used to change the detector. **This is the figure to quote: 30 of 39 identifiers found (77 percent), and 11 of 17 names (65 percent).** Dates, ZIP codes, telephone numbers, record numbers, emails, street addresses and cities were all found; the 6 names missed were given or family names that no cue introduced and the lists lack (`Priya Raghunathan` after "note by", `Isadora Penhallow`, `Lorenzo Bianchi`, `Joaquin`, `Estela Navarro` after "family contact is", `Wen Li Zhao` of which only `Li Zhao` was marked), both employers or schools named without an "at" cue, and one age written as a bare 90.

A second set of marks was corrected once, before the detector was changed, where the mark was wrong and not the detector (a title is not part of a name; a year alone and a time of day are not identifiers).

## What is not found

- A name that no title, label, relationship word or "named" introduces, that is not beside another name word, and that the lists lack. Names from outside the lists' cultures are the likeliest to be missed. The person's terms file is the remedy: list every name that belongs to the patient, family, carers and staff of the notes, and each one is found everywhere it appears.
- Organisations other than an employer or school after a cue, hospitals and clinics (not on the list of 18 identifiers, but place names in a small town can identify), a place smaller than a city that no street pattern covers, and a city the list lacks.
- Identifying facts that have no shape: a rare occupation, a single unusual event, a nickname, a username written without an at sign, a quoted sentence only one person could have said.
- Numbers that are identifiers only by their role (a room number, a bed, a pager) unless a label such as `MRN`, `Account`, `Acct` or `Phone` is beside them.
- Anything in a language other than English, apart from numbers, emails, web addresses and the dates the date finder reads in other scripts.
- Text inside an image, a scan or a PDF page.

## How to read the rest of the table

An identifier found does not mean its neighbours are safe. A date replaced still leaves "the week after Thanksgiving" in the sentence; a name replaced still leaves "the pastor of the church on the corner". The person reads the copy.
