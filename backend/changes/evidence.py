"""Conservative evidence check: AI-quoted evidence must appear verbatim in the extracted document text."""
import re


def normalise(text):
    return re.sub(r"\s+", " ", (text or "")).strip()


def evidence_supported(evidence, document_text):
    """True when the quoted evidence is a whitespace-normalised substring of the document."""
    ev = normalise(evidence)
    return bool(ev) and ev in normalise(document_text)


def _loose(text):
    """Letters and digits only, lower-cased: '1,200 sqm' -> '1200sqm'. Used only for value-in-evidence."""
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def value_in_evidence(value, evidence):
    """True when the claimed value appears inside the quoted evidence, ignoring case and punctuation.
    Stops a real sentence being quoted as evidence for an invented value ('marble' vs 'limestone')."""
    v = _loose(value)
    return bool(v) and v in _loose(evidence)


def verify_change(detected, old_text, new_text):
    """
    Returns (verified: bool, note: str) for one DetectedChange.
    Added/removed fields may legitimately have no evidence on one side,
    but a value on one side with no evidence is unsupported.
    """
    problems = []
    if detected.old_value is not None or detected.old_evidence:
        if not evidence_supported(detected.old_evidence, old_text):
            problems.append("old evidence not found in old document")
        elif detected.old_value is not None and not value_in_evidence(detected.old_value, detected.old_evidence):
            problems.append("old value does not appear in the quoted old evidence")
    if detected.new_value is not None or detected.new_evidence:
        if not evidence_supported(detected.new_evidence, new_text):
            problems.append("new evidence not found in new document")
        elif detected.new_value is not None and not value_in_evidence(detected.new_value, detected.new_evidence):
            problems.append("new value does not appear in the quoted new evidence")
    if detected.old_value is None and detected.new_value is None:
        problems.append("change has neither an old nor a new value")
    if normalise(detected.old_value) == normalise(detected.new_value):
        problems.append("old and new values are identical")
    return (not problems), "; ".join(problems)
