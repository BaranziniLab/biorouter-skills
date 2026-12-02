#!/usr/bin/env python3
"""Readability screen for consent, assent and other participant-facing text.

Reads one plain-text file you name (a template or draft, never a signed form),
prints sentence and word statistics, the Flesch-Kincaid grade level and Flesch
reading ease, the longest sentences, and plain-word suggestions for common
consent terms. Standard library only; makes no network calls.

  readability.py FILE [--target-grade 8] [--sentences 10] [--json]

The grade is a screening heuristic from sentence and word length. Syllables are
counted by rule and are approximate. It cannot tell whether text is accurate,
understandable or complete. The institution's own target and template govern.
Run with `python3 -I`. Exit status is 0 when the grade is at or under the
target, 1 when it is over, 2 on a usage or file error.
"""
import argparse
import json
import re
import sys

MAX_BYTES = 2_000_000

PLAIN = {
    "randomized": "chosen by chance",
    "randomised": "chosen by chance",
    "randomization": "choosing by chance",
    "randomisation": "choosing by chance",
    "placebo": "a pill or treatment with no medicine in it",
    "adverse": "harmful or unwanted",
    "confidentiality": "keeping your information private",
    "confidential": "private",
    "voluntary": "your choice",
    "discontinue": "stop",
    "terminate": "end",
    "participation": "taking part",
    "participate": "take part",
    "utilize": "use",
    "utilized": "used",
    "utilizes": "uses",
    "discontinued": "stopped",
    "terminated": "ended",
    "initiated": "started",
    "initiate": "start",
    "commence": "start",
    "approximately": "about",
    "sufficient": "enough",
    "additional": "more",
    "investigator": "the researcher",
    "alternative": "other choice",
    "alternatives": "other choices",
    "compensation": "payment",
    "eligible": "able to join",
    "enrolled": "signed up",
    "unforeseeable": "that we cannot predict",
    "biospecimen": "sample of blood, tissue or other body material",
    "biospecimens": "samples of blood, tissue or other body material",
    "genome": "all of a person's genes",
    "deidentified": "with names and other identifying details removed",
    "de-identified": "with names and other identifying details removed",
    "anonymous": "with no way to tell who you are",
    "protocol": "study plan",
}

VOWELS = "aeiouy"


def syllables(word):
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", w)
    w = re.sub(r"^y", "", w)
    groups = re.findall(r"[aeiouy]+", w)
    return max(1, len(groups))


def split_sentences(text):
    text = re.sub(r"\s+", " ", text.strip())
    text = re.sub(r"\b(e\.g|i\.e|etc|Dr|Mr|Ms|Mrs|vs|approx)\.", lambda m: m.group(0).replace(".", "․"), text)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])", text)
    return [p.replace("․", ".").strip() for p in parts if re.search(r"[A-Za-z]", p)]


def words_of(sentence):
    return re.findall(r"[A-Za-z][A-Za-z'\-]*", sentence)


def analyse(text):
    sentences = split_sentences(text)
    n_s = len(sentences)
    all_words = [w for s in sentences for w in words_of(s)]
    n_w = len(all_words)
    if n_s == 0 or n_w == 0:
        raise ValueError("no sentences or words were found in the file")
    syl = [syllables(w) for w in all_words]
    n_syl = sum(syl)
    long_words = sum(1 for s in syl if s >= 3)
    wps = n_w / n_s
    spw = n_syl / n_w
    fk = 0.39 * wps + 11.8 * spw - 15.59
    fre = 206.835 - 1.015 * wps - 84.6 * spw
    flagged = {}
    for w in all_words:
        k = w.lower().strip("-'")
        if k in PLAIN:
            flagged[k] = flagged.get(k, 0) + 1
    longest = sorted(sentences, key=lambda s: len(words_of(s)), reverse=True)
    return {
        "sentences": n_s, "words": n_w, "syllables": n_syl,
        "words_per_sentence": round(wps, 1), "syllables_per_word": round(spw, 2),
        "long_words_3plus_syllables": long_words,
        "long_word_share": round(long_words / n_w, 3),
        "flesch_kincaid_grade": round(fk, 1), "flesch_reading_ease": round(fre, 1),
        "plain_word_suggestions": {k: {"count": v, "try": PLAIN[k]} for k, v in sorted(flagged.items())},
        "longest_sentences": [{"words": len(words_of(s)), "text": s} for s in longest],
    }


def main(argv=None):
    p = argparse.ArgumentParser(prog="readability.py", description=__doc__.split("\n")[0])
    p.add_argument("file")
    p.add_argument("--target-grade", type=float, default=8.0)
    p.add_argument("--sentences", type=int, default=10, help="how many of the longest sentences to print")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    try:
        with open(args.file, "rb") as f:
            raw = f.read(MAX_BYTES + 1)
    except OSError as e:
        print(f"error: cannot read {args.file}: {e.strerror}", file=sys.stderr)
        return 2
    if len(raw) > MAX_BYTES:
        print("error: file is larger than 2 MB; give the participant-facing text only", file=sys.stderr)
        return 2
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        print("error: the file must be UTF-8 text", file=sys.stderr)
        return 2
    try:
        r = analyse(text)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    over = r["flesch_kincaid_grade"] > args.target_grade
    r["target_grade"] = args.target_grade
    r["over_target"] = over
    r["longest_sentences"] = r["longest_sentences"][: max(0, args.sentences)]
    if args.json:
        json.dump(r, sys.stdout, indent=2)
        print()
    else:
        print(f"Sentences {r['sentences']}, words {r['words']}, {r['words_per_sentence']} words per sentence, "
              f"{r['long_words_3plus_syllables']} long words ({round(100 * r['long_word_share'])}%)")
        print(f"Flesch-Kincaid grade {r['flesch_kincaid_grade']} (target {args.target_grade:g}): "
              f"{'over the target' if over else 'at or under the target'}")
        print(f"Flesch reading ease {r['flesch_reading_ease']} (higher is easier)")
        if r["plain_word_suggestions"]:
            print("Words with plainer choices:")
            for k, v in r["plain_word_suggestions"].items():
                print(f"  {k} x{v['count']}: try \"{v['try']}\"")
        if r["longest_sentences"]:
            print("Longest sentences:")
            for s in r["longest_sentences"]:
                print(f"  ({s['words']} words) {s['text']}")
        print("Screening heuristic only: it counts sentence and word length. It does not show that the text is "
              "understandable, accurate or complete.")
    return 1 if over else 0


if __name__ == "__main__":
    sys.exit(main())
