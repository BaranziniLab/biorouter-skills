# Copyright 2026 Baranzini Lab, University of California, San Francisco
# SPDX-License-Identifier: Apache-2.0
#
# Part of the clinical-text-deidentification skill for Biorouter.
"""
Invented clinical notes with the position and kind of every identifier they hold, for
measuring recall and over-redaction and for the tests. Everything here is made up: the
people, numbers, streets and employers do not exist, and no real record or note was
used. The same seed always produces the same notes.

Names come in three groups, because a name list finds only the names it holds:
  listed     names that are in the detector's word lists
  invented   names built from syllables and checked to be absent from those lists
and each name is placed either where the text gives a cue (a title, a label, a
relationship word) or bare ("Velmira called again"). Bare names the lists do not hold
are expected to be missed; the measurement says by how much.

Nothing here prints, reads files or uses the network.
"""

from __future__ import annotations

import calendar
import random

import names_en as N

BENIGN = [
    "Pain is 4 out of 10 and improves with rest.",
    "Continue lisinopril 10 mg daily and metformin 500 mg twice daily.",
    "Parkinson disease is stable on carbidopa and levodopa.",
    "A Foley catheter was placed and removed on the same day.",
    "Wilson disease was ruled out by ceruloplasmin testing.",
    "Follow up in clinic in 6 weeks with a repeat chest X-ray.",
    "Review of systems is negative except as noted in the history of present illness.",
    "Blood pressure 128/76, heart rate 72, temperature 98.4 F, oxygen saturation 97 percent.",
    "The Hodgkin lymphoma was treated with ABVD and remains in remission.",
    "Assessment and Plan: type 2 diabetes, hypertension, and hyperlipidemia.",
    "Labs show sodium 139, potassium 4.1, creatinine 0.9 and hemoglobin 13.2.",
    "Allergies: penicillin causes a rash. Tylenol is tolerated.",
    "Physical therapy twice a week was discussed and the Medicare benefit reviewed.",
    "On Monday the infusion was given without reaction in the Oncology unit.",
    "CT of the abdomen shows no acute findings. Crohn disease is quiescent.",
    "She denies chest pain, shortness of breath, nausea or vomiting.",
    "Patient Education materials on low sodium diet were provided.",
    "Discussed risks, benefits and alternatives; questions were answered.",
]

_SYL_A = ["Bre", "Vel", "Zor", "Quil", "Mor", "Tav", "Hal", "Dre", "Nev", "Kor", "Sael", "Ulm", "Pry", "Gwen", "Fen", "Jax"]
_SYL_B = ["mira", "vath", "lan", "dro", "ness", "quin", "ric", "dalen", "tova", "wick", "marin", "sley", "kott", "bryn"]
_SYL_C = ["ford", "berg", "hollow", "quist", "stead", "worth", "mere", "dahl", "ridge", "vane", "shaw", "croft"]


def _invented(rng: random.Random, taken: set[str]) -> str:
    while True:
        w = rng.choice(_SYL_A) + rng.choice(_SYL_B) + (rng.choice(_SYL_C) if rng.random() < 0.4 else "")
        if w.casefold() not in N.FIRST and w.casefold() not in N.LAST and w.casefold() not in taken:
            taken.add(w.casefold())
            return w


_FIRST_LIST = sorted(w.capitalize() for w in N.FIRST if w.casefold() not in N.AMBIGUOUS_FIRST and w.casefold() not in N.LAST
                     and w.casefold() not in ("jordan", "charlotte", "washington", "madison", "austin", "victoria"))
_LAST_LIST = sorted(w.capitalize() for w in N.LAST if w.casefold() not in N.FIRST and w.casefold() not in N.AMBIGUOUS_FIRST
                    and w.casefold() not in ("white", "black", "green", "young", "king", "long", "rose", "brown", "stone",
                                             "day", "may", "little", "park", "wells", "hall", "grant", "fox", "bell",
                                             "bishop", "hunt", "banks", "cook", "ford", "wood", "dean", "ray", "reid"))

_STREETS = ["Oak Street", "Maple Avenue", "W. Pine Road", "Cedar Lane", "5th Avenue", "Harbor Boulevard", "Elm Court",
            "Willow Way", "Juniper Drive", "Marigold Place"]
_ORGS = ["Quillfeather Logistics", "Brevan and Sons", "Tavmere Software Inc.", "Northbridge Dental", "Halquist Farms"]
_CITIES = ["Oakland", "San Jose", "Fresno", "Reno", "Portland", "Sacramento", "Denver", "Boston"]


class Doc:
    """One note under construction: text plus the truth spans (kind, bucket, start, end)."""

    def __init__(self) -> None:
        self.text = ""
        self.truth: list[tuple[str, str, int, int]] = []

    def add(self, s: str) -> None:
        self.text += s

    def mark(self, kind: str, bucket: str, s: str) -> None:
        a = len(self.text)
        self.text += s
        self.truth.append((kind, bucket, a, a + len(s)))


def _date(rng: random.Random) -> str:
    y, m, d = rng.randint(2012, 2025), rng.randint(1, 12), rng.randint(1, 28)
    mon = calendar.month_name[m]
    return rng.choice([f"{m}/{d}/{y}", f"{m:02d}/{d:02d}/{y}", f"{mon} {d}, {y}", f"{y}-{m:02d}-{d:02d}",
                       f"{d} {mon[:3]} {y}", f"{m}/{d}/{y % 100:02d}"])


def make_note(rng: random.Random, names: dict, taken: set[str]) -> Doc:
    """One invented note. `names` holds three pools drawn per note."""
    d = Doc()
    first, last = names["first"], names["last"]
    spouse, doc_name = names["spouse"], names["doctor"]
    unlabelled = names["unlabelled"]  # a first name the note uses bare
    bucket = names["bucket"]          # "listed" or "invented"

    d.add("Clinic note\n")
    d.add("Patient: "); d.mark("PERSON", f"name_{bucket}_cued", f"{first} {last}"); d.add("\n")
    d.add("DOB: "); d.mark("DATE", "date", _date(rng)); d.add("   ")
    d.add(rng.choice(["MRN: ", "MRN ", "Medical record number "])); d.mark("ID", "id", str(rng.randint(1000000, 99999999)))
    d.add("\n")
    d.add("Phone: "); d.mark("PHONE", "phone", rng.choice(["(415) 555-%04d", "415-555-%04d", "415.555.%04d"]) % rng.randint(0, 9999))
    d.add("  Email: "); d.mark("EMAIL", "email", f"{first.lower()}.{last.lower()}@example.org"); d.add("\n")
    d.add("Address: "); d.mark("ADDRESS", "address", f"{rng.randint(10, 9999)} {rng.choice(_STREETS)}")
    d.add(", "); d.mark("PLACE", "place", rng.choice(_CITIES)); d.add(", CA "); d.mark("ZIP", "zip", f"9{rng.randint(1000, 5999)}")
    d.add("\n\n")
    d.add("Seen on "); d.mark("DATE", "date", _date(rng)); d.add(" by Dr. "); d.mark("PERSON", f"name_{bucket}_cued", doc_name)
    d.add(". ")
    d.add(rng.choice(BENIGN)); d.add(" ")
    d.add("She is a "); d.mark("AGE", "age", f"{rng.randint(90, 101)}-year-old"); d.add(" woman who lives with her ")
    d.add(rng.choice(["husband", "son", "daughter", "sister"])); d.add(" "); d.mark("PERSON", f"name_{bucket}_cued", spouse)
    d.add(". ")
    d.add(rng.choice(BENIGN)); d.add(" ")
    d.add("She works for "); d.mark("ORG", "org", rng.choice(_ORGS)); d.add(". ")
    d.add(rng.choice(BENIGN)); d.add("\n")
    d.mark("PERSON", f"name_{bucket}_coref", last)
    d.add(rng.choice([" was counselled about the plan. ", " agrees to the plan. ", " reports good adherence. "]))
    d.add(rng.choice(BENIGN)); d.add(" ")
    d.add("Her social security number on file is "); d.mark("SSN", "ssn", f"{rng.randint(100, 899)}-{rng.randint(10, 99)}-{rng.randint(1000, 9999)}")
    d.add(". ")
    d.add(rng.choice(BENIGN)); d.add("\n")
    d.mark("PERSON", f"name_{bucket}_bare", unlabelled)
    d.add(rng.choice([" called to ask about the lab results. ", " will bring the forms next visit. ",
                      " asked for a refill of the prescription. "]))
    d.add(rng.choice(BENIGN)); d.add("\n")
    d.add("Return visit on "); d.mark("DATE", "date", _date(rng)); d.add(".\n")
    return d


def make_benign(rng: random.Random, sentences: int = 12) -> str:
    return " ".join(rng.choice(BENIGN) for _ in range(sentences)) + "\n"


def make_notes(seed: int, count: int) -> list[Doc]:
    """`count` notes, half with names from the word lists and half with invented names."""
    rng = random.Random(seed)
    taken: set[str] = set()
    out = []
    for i in range(count):
        if i % 2 == 0:
            pool = {"bucket": "listed", "first": rng.choice(_FIRST_LIST), "last": rng.choice(_LAST_LIST),
                    "spouse": rng.choice(_FIRST_LIST), "doctor": rng.choice(_LAST_LIST),
                    "unlabelled": rng.choice(_FIRST_LIST)}
        else:
            pool = {"bucket": "invented", "first": _invented(rng, taken), "last": _invented(rng, taken),
                    "spouse": _invented(rng, taken), "doctor": _invented(rng, taken),
                    "unlabelled": _invented(rng, taken)}
        pool["last_alone"] = pool["last"]
        out.append(make_note(rng, pool, taken))
    return out


# ---------------------------------------------------------------- a second set, written to be harder
# Hand-written invented sentences in forms the generated notes do not use. Each identifier is
# marked [[KIND:text]]; parse_marked() turns a sentence into text and truth spans. The names and
# numbers are made up. Some are meant to be missed (a name the lists lack, written bare).

HARD = [
    "Per Dr. [[PERSON:Okafor-Smith]] the biopsy was benign.",
    "Mr. and Mrs. [[PERSON:Okafor]] attended the family meeting.",
    "The [[PERSON:Ramirez]] family declined interpreter services.",
    "Pt is [[PERSON:Maria]] and she walked in unaided.",
    "cc: [[PERSON:Hyun-woo Park]] and [[PERSON:Nguyen Thi Lan]].",
    "She lives in [[PLACE:Walnut Creek]] with a roommate.",
    "He moved here from [[PLACE:Petaluma]] last spring.",
    "Her employer, [[ORG:Pacific Gas Services]], allowed leave.",
    "She works at [[ORG:Hartwell Pharmacy]] on weekends.",
    "Teaches at [[ORG:Lincoln Elementary]] and has two sons.",
    "MRN# [[ID:4829174]] verified at the desk.",
    "DOB: [[DATE:3rd of May 1950]].",
    "Admitted [[DATE:May 3rd, 2021]] after a fall.",
    "Call ph [[PHONE:4155550123]] if there is a change.",
    "Office line [[PHONE:(510) 555-0188]] ext. 22.",
    "SS# [[SSN:123-45-6789]] was given verbally.",
    "Account [[ID:55-1234-77]] was billed to the plan.",
    "He is [[AGE:94 years old]] and lives alone.",
    "The patient, [[PERSON:Joseph O'Malley]], tolerated the procedure.",
    "Her daughter [[PERSON:Xiomara]] translated.",
    "Seen at [[ADDRESS:77 Marigold Place]], [[PLACE:Oakland]].",
    "Email results to [[EMAIL:j.rivera@example.org]].",
    "Visit the portal at [[URL:https://portal.example.org/chart/88213]].",
    "Zip [[ZIP:94110]] on file.",
    "Mother: [[PERSON:Guadalupe Ortiz]]; father deceased.",
    "Referring: [[PERSON:Hartnoll Vesk]], MD.",
    "Interpreter [[PERSON:Lan Tran]] was present for the whole visit.",
    "He was born on [[DATE:12 Feb 1948]] in [[PLACE:Fresno]].",
    "The patient's neighbor [[PERSON:Beatriz]] drives her.",
    "Spoke with [[PERSON:Ahmed Hassan]] by telephone on [[DATE:6/2/21]].",
    "Signed: [[PERSON:Lindsay Moreau]] RN.",
    "Roommate [[PERSON:Dmitri]] reports she slept poorly.",
    "Dictated by [[PERSON:Kwame Mensah]] on [[DATE:2021-06-02]].",
    "Her friend [[PERSON:Zephyrine Quandt]] visited.",
    "Lives in [[PLACE:Lodi]] and works at [[ORG:Quandt Orchards]].",
    "Patient [[PERSON:Velmira Tovash]] declined the vaccine.",
    "Vesk reported improvement.",
    "[[PERSON:Tovash]] reported improvement.",
    "The nurse, [[PERSON:Brynn]], called.",
    "Maria Torres, [[AGE:91-year-old]], was seen by Dr. [[PERSON:Lee]].",
    "Shift report given to [[PERSON:Sandeep Rao]] at 14:30 on [[DATE:5/7/2021]].",
]


def parse_marked(s: str) -> Doc:
    d = Doc()
    pos = 0
    import re as _re
    for m in _re.finditer(r"\[\[([A-Z]+):(.*?)\]\]", s):
        d.add(s[pos:m.start()])
        d.mark(m.group(1), "hard_" + m.group(1).lower(), m.group(2))
        pos = m.end()
    d.add(s[pos:])
    return d


# A third set, written after the detector was tuned on HARD and never used to tune it: the
# recall on this set is the figure to quote. Same markup as HARD. Its truth marks were corrected once
# after the first run, for marks that were wrong, not the detector: a title is not part of a name, and a
# year alone or a time of day is not an identifier.
HELDOUT = [
    "Name: [[PERSON:Okonkwo, Chidinma]] Sex: F",
    "Discharge instructions were reviewed with Mrs. [[PERSON:Delgado]] and her son.",
    "The family contact is [[PERSON:Estela Navarro]], reachable on [[PHONE:650-555-0142]].",
    "Hospital course: Ms. [[PERSON:Abernathy]] developed a fever on [[DATE:July 9]], [[DATE:2022]].",
    "She was born in [[PLACE:San Mateo]] and has lived at [[ADDRESS:218 Bayview Terrace]] since 1994.",
    "Her brother [[PERSON:Rashid]] is the health care proxy.",
    "Follow-up letter sent to [[EMAIL:r.navarro@example.net]].",
    "Admission [[DATE:08/19/2022]], discharge [[DATE:08/24/2022]], encounter [[ID:EN-7731902]].",
    "Insurance member id [[ID:XQZ889014477]] verified by phone.",
    "She is a retired teacher from [[ORG:Sunset Unified School District]].",
    "Husband [[PERSON:Tomas]] was present and agreed with the plan.",
    "Social work note by [[PERSON:Priya Raghunathan]], LCSW.",
    "Dr. [[PERSON:Fitzgerald-Nwosu]] will see the patient in clinic.",
    "Patient's daughter, [[PERSON:Ana Lucia]], lives in [[PLACE:Hayward]].",
    "Mr. [[PERSON:Castellanos]] is a [[AGE:96-year-old]] veteran.",
    "Seen at the home on [[ADDRESS:9 Quarry Road]], apartment 4.",
    "Her pastor, [[PERSON:Reverend Ellis]], offered support.",
    "Biopsy [[ID:S21-48820]] was reviewed at tumor board.",
    "Contact the pharmacy at [[PHONE:(415) 555-0199]] before discharge.",
    "[[PERSON:Joaquin]] was brought in by ambulance.",
    "The proband, [[PERSON:Isadora Penhallow]], and her sister were tested.",
    "Spouse listed as [[PERSON:Lorenzo Bianchi]] in the registration record.",
    "She trained at [[ORG:Greywater Culinary Institute]] before her illness.",
    "Phone: [[PHONE:+1 415 555 0166]]",
    "Referred by Dr. [[PERSON:Ngozi Adeyemi]] of the oncology service.",
    "[[PERSON:Wen Li Zhao]] reports numbness in both feet.",
    "Her caregiver [[PERSON:Marisol]] arrived at 9:15 AM.",
    "DOB [[DATE:11/30/1931]] and age on admission [[AGE:90]].",
    "Vehicle plate [[ID:7ABC123]] was given to security.",
    "Moved to [[PLACE:Vallejo]] after the divorce.",
]
