"""Shared conservative labels for generated answers and refusals."""

import re


LITERAL_REFUSALS = {
    "insufficient information",
    "not answerable",
    "no answer",
}

REFUSAL_RE = re.compile(
    r"\b(?:does not|do not|doesn't|don't) (?:provide|contain|mention|include|state|describe)\b|"
    r"\bnot (?:provided|available|mentioned|included|described|specified|stated|given)\b|"
    r"\b(?:cannot|can't|unable to) (?:be determined|be answered|determine|answer|find)\b|"
    r"\bno (?:information|mention|data|evidence)\b|"
    r"\bthere (?:is|are) no\b|\bthe question cannot be answered\b|"
    r"无法确定|信息不足|无法回答|没有(?:提供|提及|说明|相关信息)",
    re.I,
)


def classify_answer(answer):
    """Classify response form; this does not verify factual support."""
    text = re.sub(r"\s+", " ", str(answer or "").strip()).strip(" \t\r\n.,;:!?`").lower()
    if not text or text in {"none", "null", "[]", "{}"}:
        return "empty"
    if text in LITERAL_REFUSALS:
        return "literal_refusal"
    if REFUSAL_RE.search(text):
        return "substantive_refusal"
    return "concrete_nonrefusal_output"
