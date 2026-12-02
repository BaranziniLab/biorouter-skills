#!/usr/bin/env python3
"""Report the reading level of a plain-language draft.

Usage:
    python3 -I readability_check.py draft.md [--target-grade 8] [--strict] [--json]
    python3 -I readability_check.py - < draft.md

It strips Markdown markup, code blocks and URLs, counts words, sentences and
syllables, and prints the Flesch Reading Ease score and the Flesch-Kincaid
grade. The syllable count is a rule-of-thumb estimate, so scores are a screen
and not a test of comprehension. Standard library only; no network.
"""
import argparse
import json
import re
import sys

VOWELS = "aeiouy"


def strip_markup(text):
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"`[^`]*`", " ", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    lines = []
    for line in text.splitlines():
        line = re.sub(r"^\s{0,3}#{1,6}\s*", "", line)
        line = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", line)
        line = re.sub(r"^\s*>\s?", "", line)
        line = line.replace("*", "").replace("_", " ")
        if re.fullmatch(r"\s*\|?[\s:|-]+\|?\s*", line):
            continue
        line = line.replace("|", " ")
        lines.append(line.strip())
    return lines


def count_syllables(word):
    word = re.sub(r"[^a-z]", "", word.lower())
    if not word:
        return 0
    if len(word) <= 3:
        return 1
    word = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", word)
    word = re.sub(r"^y", "", word)
    groups = re.findall(r"[aeiouy]{1,2}", word)
    return max(1, len(groups))


def split_sentences(lines):
    """A line ends a sentence even without a full stop (list items, headings)."""
    sentences = []
    for line in lines:
        if not line:
            continue
        line = re.sub(r"\b(e\.g|i\.e|etc|vs|Dr|Mr|Mrs|Ms|Fig|No)\.", lambda m: m.group(1) + "<dot>", line)
        parts = re.split(r"(?<=[.!?])\s+", line)
        for part in parts:
            part = part.replace("<dot>", ".").strip()
            if re.search(r"[A-Za-z0-9]", part):
                sentences.append(part)
    return sentences


WORD = re.compile(r"[A-Za-z][A-Za-z'-]*|\d[\d,.]*")


def analyse(text):
    lines = strip_markup(text)
    sentences = split_sentences(lines)
    per_sentence = []
    all_words = []
    for s in sentences:
        words = WORD.findall(s)
        per_sentence.append(len(words))
        all_words.extend(words)
    n_words = len(all_words)
    n_sent = len(sentences)
    if n_words == 0 or n_sent == 0:
        return None
    syll = [count_syllables(w) if w[0].isalpha() else 1 for w in all_words]
    total_syll = sum(syll)
    wps = n_words / n_sent
    spw = total_syll / n_words
    fre = 206.835 - 1.015 * wps - 84.6 * spw
    fk = 0.39 * wps + 11.8 * spw - 15.59
    long_words = sorted({w.lower() for w, s in zip(all_words, syll) if w[0].isalpha() and s >= 4})
    longest = sorted(range(n_sent), key=lambda i: -per_sentence[i])[:3]
    return {
        "words": n_words,
        "sentences": n_sent,
        "average_sentence_length": round(wps, 1),
        "syllables_per_word": round(spw, 2),
        "flesch_reading_ease": round(fre, 1),
        "flesch_kincaid_grade": round(fk, 1),
        "sentences_over_25_words": sum(1 for n in per_sentence if n > 25),
        "longest_sentences": [{"sentence_number": i + 1, "words": per_sentence[i]} for i in longest],
        "words_with_four_or_more_syllables": long_words[:30],
        "long_word_count": len(long_words),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("path", help="a text or Markdown file, or - for standard input")
    ap.add_argument("--target-grade", type=float, default=8.0, help="grade level to stay at or under (default 8)")
    ap.add_argument("--strict", action="store_true", help="exit 1 when the grade is above the target")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    args = ap.parse_args(argv)
    if args.path == "-":
        text = sys.stdin.read()
    else:
        with open(args.path, encoding="utf-8") as fh:
            text = fh.read()
    result = analyse(text)
    if result is None:
        print("No readable sentences found.", file=sys.stderr)
        return 2
    result["target_grade"] = args.target_grade
    result["within_target"] = result["flesch_kincaid_grade"] <= args.target_grade
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Words: {result['words']}   Sentences: {result['sentences']}")
        print(f"Average sentence length: {result['average_sentence_length']} words")
        print(f"Flesch Reading Ease: {result['flesch_reading_ease']}   Flesch-Kincaid grade: {result['flesch_kincaid_grade']} (target {args.target_grade:g})")
        print(f"Sentences over 25 words: {result['sentences_over_25_words']}")
        for item in result["longest_sentences"]:
            print(f"  longest: sentence {item['sentence_number']} has {item['words']} words")
        if result["words_with_four_or_more_syllables"]:
            print("Words with four or more syllables: " + ", ".join(result["words_with_four_or_more_syllables"]))
        print("Within target." if result["within_target"] else "Above target: shorten sentences and swap long words, then run again.")
        print("This is an estimate. It does not show that a reader understood the text.")
    if args.strict and not result["within_target"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
