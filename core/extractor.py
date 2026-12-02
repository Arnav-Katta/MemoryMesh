import re

# Fast, deterministic extraction for the MVP. It deliberately avoids guessing
# when the input does not match a supported fact pattern.
PATTERNS = [
    (
        re.compile(
            r"^(?P<subject>.+?)\s+(?P<verb>migrated\s+to|upgraded\s+to|moved\s+to)\s+(?P<value>.+?)\s*[.!]?$",
            re.IGNORECASE
        ),
        "migration"
    ),
    (
        re.compile(
            r"^(?P<subject>.+?)\s+(?P<verb>is\s+running|runs|uses|has)\s+(?P<value>.+?)\s*[.!]?$",
            re.IGNORECASE
        ),
        "assertion"
    ),
]

def normalize_subject(value: str) -> str:
    value = re.sub(r"\s+", " ", value.strip())
    return value.strip(" .")

def normalize_value(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().rstrip("."))

def extract_fact(text: str):
    cleaned = re.sub(r"\s+", " ", text.strip())
    for pattern, kind in PATTERNS:
        match = pattern.match(cleaned)
        if match:
            subject = normalize_subject(match.group("subject"))
            value = normalize_value(match.group("value"))
            verb = match.group("verb").lower()
            if not subject or not value:
                return None
            # This first prototype focuses on software/runtime facts.
            # The attribute can be extended as more fact types are added.
            return {
                "subject": subject,
                "attribute": "runtime",
                "value": value,
                "relation": kind,
                "verb": verb,
                "raw_text": cleaned,
            }
    return None
