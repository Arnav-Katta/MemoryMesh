
"""Generalized deterministic fact extraction with context awareness."""

import re


CONTEXT_PATTERN = re.compile(
    r"\s+in\s+(production|testing|development|staging|qa|uat|local|cloud)\s*[.!]?$",
    re.IGNORECASE
)


def _clean(value):
    return re.sub(r"\s+", " ", value.strip()).strip(" .")


def extract_fact(text):
    original = re.sub(r"\s+", " ", (text or "").strip())

    if not original:
        return None

    # Extract an explicitly stated environment/context.
    context = "general"
    context_match = CONTEXT_PATTERN.search(original)

    cleaned = original

    if context_match:
        context = context_match.group(1).lower()
        cleaned = original[:context_match.start()].strip()

    patterns = [
        (
            r"^(?P<subject>.+?)\s+(?P<verb>migrated\s+to|upgraded\s+to|moved\s+to|changed\s+to)\s+(?P<value>.+?)\s*[.!]?$",
            "migration",
            "runtime"
        ),
        (
            r"^(?P<subject>.+?)\s+(?P<verb>does\s+not\s+use|doesn't\s+use|is\s+not\s+running|isn't\s+running|does\s+not\s+run)\s+(?P<value>.+?)\s*[.!]?$",
            "assertion",
            "runtime"
        ),
        (
            r"^(?P<subject>.+?)\s+(?P<verb>is\s+running|runs|uses|utilizes|employs)\s+(?P<value>.+?)\s*[.!]?$",
            "assertion",
            "runtime"
        ),
        (
            r"^(?P<subject>.+?)['’]s\s+(?P<attribute>[\w -]+?)\s+(?:is|are|equals?)\s+(?P<value>.+?)\s*[.!]?$",
            "assertion",
            None
        ),
        (
            r"^(?P<subject>.+?)\s+has\s+(?P<attribute>[\w -]+?)\s+(?:of\s+)?(?P<value>.+?)\s*[.!]?$",
            "assertion",
            None
        ),
        (
            r"^(?P<subject>.+?)\s+is\s+(?P<value>.+?)\s*[.!]?$",
            "assertion",
            "state"
        ),
    ]

    for pattern, relation, fixed_attribute in patterns:
        match = re.match(pattern, cleaned, re.IGNORECASE)

        if not match:
            continue

        data = match.groupdict()

        subject = _clean(data["subject"])
        value = _clean(data["value"])

        attribute = (
            fixed_attribute
            or _clean(data.get("attribute") or "state").lower()
        )

        if not subject or not value:
            return None

        return {
            "subject": subject,
            "attribute": attribute,
            "value": value,
            "relation": relation,
            "verb": (data.get("verb") or relation).lower(),
            "raw_text": original,
            "context": context,
        }

    return None
