"""
inclusive_check.py
------------------
Cheap, deterministic pass over AI-generated copy (event descriptions,
emails, social posts) flagging gendered or exclusionary phrasing that
slips through despite a good system prompt.

Why? Even careful prompting can produce "guys", "manpower", "chairman"
in 1-in-N generations. We don't fix automatically — we flag, log, and
let the caller decide. The check is conservative: each rule is a
phrase + a suggested inclusive alternative.

Returns:
  - issues: list[{snippet, suggestion}]
  - ok: bool (no issues)
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from app.core.config import settings

# Each tuple: (regex, suggestion, label)
_RULES: list[tuple[re.Pattern, str, str]] = [
    (re.compile(r"\bguys\b", re.IGNORECASE),         "everyone / folks",         "gendered_address"),
    (re.compile(r"\bman(?:power|hours?)\b", re.IGNORECASE), "people / staff hours",      "gendered_noun"),
    (re.compile(r"\bchairman\b", re.IGNORECASE),     "chairperson / chair",       "gendered_role"),
    (re.compile(r"\bmankind\b", re.IGNORECASE),      "humanity",                  "gendered_noun"),
    (re.compile(r"\bmanned\b", re.IGNORECASE),       "staffed / crewed",          "gendered_verb"),
    (re.compile(r"\bfreshman\b", re.IGNORECASE),     "first-year student",        "gendered_noun"),
    (re.compile(r"\bbusinessman\b", re.IGNORECASE),  "business person",           "gendered_role"),
    (re.compile(r"\bsalesman\b", re.IGNORECASE),     "salesperson",               "gendered_role"),
    (re.compile(r"\bcrazy\b", re.IGNORECASE),        "wild / surprising",         "ableist"),
    (re.compile(r"\binsane\b", re.IGNORECASE),       "remarkable / intense",      "ableist"),
    (re.compile(r"\b(rockstar|ninja)\b", re.IGNORECASE), "outstanding / skilled", "alienating_jargon"),
    (re.compile(r"\bblacklist\b", re.IGNORECASE),    "blocklist / denylist",      "loaded_term"),
    (re.compile(r"\bwhitelist\b", re.IGNORECASE),    "allowlist / safelist",      "loaded_term"),
]


@dataclass
class InclusivityIssue:
    snippet: str
    suggestion: str
    label: str
    start: int
    end: int


def check(text: str) -> dict:
    """Scan text. Returns {ok, issues}. Cheap — pure regex, no API calls."""
    if not settings.ENABLE_INCLUSIVE_CHECK or not text:
        return {"ok": True, "issues": []}

    issues: list[InclusivityIssue] = []
    for pattern, suggestion, label in _RULES:
        for match in pattern.finditer(text):
            issues.append(InclusivityIssue(
                snippet=match.group(0),
                suggestion=suggestion,
                label=label,
                start=match.start(),
                end=match.end(),
            ))
    return {"ok": not issues, "issues": [i.__dict__ for i in issues]}
