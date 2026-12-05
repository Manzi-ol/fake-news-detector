#!/usr/bin/env python3
"""Explainable heuristics for spotting misleading news writing.

Project #54 - Manzi's 100 GitHub Projects Roadmap
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request

CLICKBAIT = [
    "shocking",
    "you won't believe",
    "you wont believe",
    "miracle",
    "secret",
    "they don't want you to know",
    "they dont want you to know",
    "exposed",
    "viral",
    "click here",
    "must see",
    "conspiracy",
    "hoax",
    "wake up",
    "share before",
    "banned",
    "insane",
    "destroyed",
    "slams",
    "outrage",
]

URGENCY = ["share now", "act now", "urgent", "breaking", "before it's deleted", "before its deleted", "tell everyone"]

SOURCING = [
    "according to",
    "reported by",
    "study published",
    "researchers",
    "data from",
    "spokesperson",
    "university",
    "journal",
    "official statement",
    "court documents",
]

VAGUE = ["sources say", "people are saying", "many believe", "some claim", "it is said", "insiders", "everyone knows"]

WORD_RE = re.compile(r"[A-Za-z][A-Za-z'-]*")


def _hits(text, phrases):
    lowered = text.lower()
    return [phrase for phrase in phrases if phrase in lowered]


def analyze(text):
    """Return a credibility analysis for a block of text."""
    text = (text or "").strip()
    words = WORD_RE.findall(text)
    if len(words) < 5:
        raise ValueError("Give me at least 5 words to analyse.")

    letters = [char for char in text if char.isalpha()]
    upper = [char for char in letters if char.isupper()]
    caps_ratio = round(len(upper) / len(letters), 3) if letters else 0.0
    caps_words = [word for word in words if len(word) >= 3 and word.isupper()]
    exclamations = text.count("!")
    questions = text.count("?")
    clickbait = _hits(text, CLICKBAIT)
    urgency = _hits(text, URGENCY)
    sourcing = _hits(text, SOURCING)
    vague = _hits(text, VAGUE)

    score = 40
    reasons = []

    if caps_ratio >= 0.25:
        score += 18
        reasons.append({"signal": "caps", "detail": "Very high capital-letter ratio", "points": 18})
    elif caps_ratio >= 0.12:
        score += 9
        reasons.append({"signal": "caps", "detail": "Elevated capital-letter ratio", "points": 9})

    if len(caps_words) >= 3:
        score += 8
        reasons.append({"signal": "caps_words", "detail": str(len(caps_words)) + " shouted word(s)", "points": 8})

    if exclamations >= 4:
        score += 9
        reasons.append({"signal": "punctuation", "detail": str(exclamations) + " exclamation marks", "points": 9})
    elif exclamations >= 2:
        score += 4
        reasons.append({"signal": "punctuation", "detail": str(exclamations) + " exclamation marks", "points": 4})

    if questions >= 3:
        score += 3
        reasons.append({"signal": "punctuation", "detail": str(questions) + " question marks", "points": 3})

    if clickbait:
        points = min(30, 8 * len(clickbait))
        score += points
        reasons.append(
            {
                "signal": "clickbait",
                "detail": "Clickbait phrase(s): " + ", ".join(clickbait[:4]),
                "points": points,
            }
        )

    if urgency:
        points = min(15, 6 * len(urgency))
        score += points
        reasons.append(
            {"signal": "urgency", "detail": "Urgency phrase(s): " + ", ".join(urgency[:3]), "points": points}
        )

    if vague:
        points = min(15, 5 * len(vague))
        score += points
        reasons.append(
            {"signal": "vague_sourcing", "detail": "Vague attribution: " + ", ".join(vague[:3]), "points": points}
        )

    if sourcing:
        points = -min(30, 7 * len(sourcing))
        score += points
        reasons.append(
            {"signal": "sourcing", "detail": str(len(sourcing)) + " sourcing hint(s)", "points": points}
        )

    if len(words) >= 80:
        score -= 5
        reasons.append({"signal": "length", "detail": "Long-form article with room for detail", "points": -5})

    score = max(0, min(100, score))
    if score >= 65:
        label = "likely misleading"
    elif score >= 35:
        label = "needs verification"
    else:
        label = "likely credible"

    confidence = 50 + abs(score - 50) * 0.6
    if len(words) < 30:
        confidence -= 10
    confidence = int(max(35, min(95, round(confidence))))

    return {
        "score": score,
        "label": label,
        "confidence": confidence,
        "reasons": reasons,
        "features": {
            "words": len(words),
            "caps_ratio": caps_ratio,
            "caps_words": caps_words[:10],
            "exclamations": exclamations,
            "questions": questions,
            "clickbait_hits": clickbait,
            "urgency_hits": urgency,
            "sourcing_hits": sourcing,
            "vague_hits": vague,
        },
    }


def llm_review(text):
    """Optional second opinion from an OpenAI-compatible model."""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    prompt = (
        "Review this news excerpt for misleading style. List red flags, then one "
        "sentence on what a reader should verify. Do not claim to fact-check.\n\n" + text[:4000]
    )
    body = json.dumps(
        {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2}
    ).encode("utf-8")
    request = urllib.request.Request(
        base + "/chat/completions",
        data=body,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + api_key},
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return payload["choices"][0]["message"]["content"].strip()
    except Exception:
        return None


def build_parser():
    parser = argparse.ArgumentParser(description="Score a news text for misleading style.")
    parser.add_argument("--text", help="Text to analyse")
    parser.add_argument("--file", help="Read text from a file")
    parser.add_argument("--json", action="store_true", help="Print the full JSON result")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.text and args.file:
        print("Use either --text or --file, not both.", file=sys.stderr)
        return 2
    if args.text:
        text = args.text
    elif args.file:
        try:
            with open(args.file, encoding="utf-8-sig") as handle:
                text = handle.read()
        except OSError as error:
            print("Could not read file: " + str(error), file=sys.stderr)
            return 2
    elif not sys.stdin.isatty():
        text = sys.stdin.read()
    else:
        print("Provide --text, --file or pipe text on stdin.", file=sys.stderr)
        return 2

    try:
        result = analyze(text)
    except ValueError as error:
        print("Error: " + str(error), file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("Score: " + str(result["score"]) + "/100 (" + result["label"] + ")")
        print("Confidence: " + str(result["confidence"]) + "%")
        for reason in result["reasons"]:
            print("  " + reason["detail"] + " (" + str(reason["points"]) + ")")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())