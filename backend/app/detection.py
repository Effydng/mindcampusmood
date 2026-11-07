"""Detection hook for shared community content.

The proposal assigns detection of high-risk community content to the
Assessment & Crisis Detection module (rule-based keywords + NLP sentiment).
This file is the single place where this module calls it, so the teammate's
implementation can replace `analyze()` without touching any route.

`analyze(text)` must return a dict:
    {"flagged": bool, "risk_level": "low"|"medium"|"high", "reason": str}

Only shared content (posts and comments) is ever passed in. Private
journals and mood check-in notes are never scanned.
"""
import re

# Rule-based placeholder. Phrases are matched as whole words, case-insensitive.
HIGH_RISK = [
    "kill myself", "end my life", "suicide", "suicidal", "want to die",
    "better off dead", "hurt myself", "self harm", "self-harm",
]
MEDIUM_RISK = [
    "hopeless", "can't go on", "cannot go on", "no way out", "worthless",
    "give up on everything", "nobody cares", "can't cope", "cannot cope",
]


def _find(text: str, phrases):
    lowered = text.lower()
    for phrase in phrases:
        if re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", lowered):
            return phrase
    return None


def analyze(text: str) -> dict:
    hit = _find(text, HIGH_RISK)
    if hit:
        return {"flagged": True, "risk_level": "high", "reason": f"high-risk phrase: '{hit}'"}
    hit = _find(text, MEDIUM_RISK)
    if hit:
        return {"flagged": True, "risk_level": "medium", "reason": f"concerning phrase: '{hit}'"}
    return {"flagged": False, "risk_level": "low", "reason": ""}
