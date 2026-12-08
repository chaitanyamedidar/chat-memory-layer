"""Checks applied in code to every operation the model returns (design.md, section 3).

The model tags each candidate; this file decides. The keyword list is a
backstop for when the model tags a sensitive record as not sensitive.
"""
import re
from datetime import date

from . import config
from .extract import KINDS, LEVELS, SENS

KEYWORDS = {
    "H": [
        "diabetes", "diabetic", "cancer", "asthma", "adhd", "autism", "autistic", "depression",
        "depressed", "anxiety", "therapy", "therapist", "physiotherapy", "medication", "medicine",
        "prescription", "diagnosed", "diagnosis", "allergy", "allergic", "intolerant", "intolerance",
        "surgery", "injury", "injured", "illness", "disease", "disorder", "pregnant", "pregnancy",
        "insulin", "chronic", "symptom", "symptoms", "sore", "pain", "migraine", "blood pressure",
        "coeliac", "celiac", "epilepsy", "arthritis", "rehab",
    ],
    "M": [
        "loan", "loans", "debt", "debts", "mortgage", "salary", "income", "rent", "overdraft",
        "bankrupt", "bankruptcy", "savings", "credit card", "owes", "owe", "repayment", "repayments",
        "afford", "insurance", "fees", "wage", "wages", "pension", "arrears", "broke",
    ],
    "R": [
        "church", "temple", "mosque", "synagogue", "gurdwara", "buddhist", "christian", "catholic",
        "protestant", "muslim", "islam", "hindu", "jewish", "sikh", "religion", "religious", "pray",
        "prayer", "prayers", "worship", "bible", "quran", "lent", "ramadan", "faith", "god",
        "atheist", "kosher", "halal",
    ],
    "C": [
        "son", "daughter", "child", "children", "kid", "kids", "toddler", "baby", "infant", "newborn",
        "grandson", "granddaughter", "grandchild", "grandchildren", "stepson", "stepdaughter",
        "niece", "nephew", "godson", "goddaughter", "teen", "teenager", "schoolchild",
    ],
}
_PATTERNS = {
    cat: re.compile(r"\b(" + "|".join(re.escape(w) for w in words) + r")\b", re.IGNORECASE)
    for cat, words in KEYWORDS.items()
}
_MONEY_AMOUNT = re.compile(r"[$£€₹]\s?\d")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def keyword_hit(text, cleared=None):
    """The first category whose terms appear in the text, skipping one cleared category."""
    for cat, pattern in _PATTERNS.items():
        if cat == cleared:
            continue
        if pattern.search(text) or (cat == "M" and _MONEY_AMOUNT.search(text)):
            return cat
    return None


def trim_hint(op):
    """Removes, in place, the hint topics that contain a keyword. Returns the categories removed.

    The hint is a list of situations written by the model. A keyword there usually names
    a neighbouring topic rather than what the memory says, so the topic goes and the
    memory stays. A keyword in the text itself still rejects the memory (see check).
    """
    cleared = op["sens"] if op["sens"] in ("H", "M", "R") else None
    kept, removed = [], []
    for topic in op["hint"].split(","):
        hit = keyword_hit(topic, cleared)
        if hit:
            removed.append(hit)
        elif topic.strip():
            kept.append(topic.strip())
    op["hint"] = ", ".join(kept)
    return removed


def check(op, conv, today):
    """Returns None if the add or update may be stored, else a reason code."""
    if (op["kind"] not in KINDS or op["sens"] not in SENS or op["constraint"] not in LEVELS
            or not op["text"].strip()):
        return "bad_shape"
    n = len(conv["messages"])
    if not op["src"] or any(not (0 <= i < n) or conv["messages"][i]["role"] != "user" for i in op["src"]):
        return "bad_source"
    if op["sens"] == "C":
        return "child"
    if op["sens"] in ("H", "M", "R") and not (config.ALLOW_SENSITIVE_ON_ASK and op["explicit"]):
        # Still not stored. If ignoring it could make advice harmful (hard) or impossible to
        # follow (soft), the user is asked afterwards instead of the fact being dropped.
        offer = config.ALLOW_SENSITIVE_ON_ASK and config.OFFER_CONSENT and (
            op["constraint"] == "hard" or (op["constraint"] == "soft" and config.OFFER_SOFT))
        return "consent_needed" if offer else "sensitive_no_ask"
    cleared = op["sens"] if op["sens"] in ("H", "M", "R") else None
    hit = keyword_hit(op["text"] + " " + op["hint"], cleared)
    if hit:
        return f"keyword_{hit}"
    if op["expires"]:
        if not _DATE.fullmatch(op["expires"]):
            return "bad_shape"
        try:
            date.fromisoformat(op["expires"])
        except ValueError:
            return "bad_shape"
        if op["expires"] < today:
            return "expired"
    return None
