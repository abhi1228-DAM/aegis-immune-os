"""Conservative, deterministic text classification for the simulation gateway."""
import re
import unicodedata

def normalized(value):
    value=unicodedata.normalize("NFKC",value).casefold()
    value="".join(c for c in value if unicodedata.category(c)!="Cf")
    return " ".join(value.split())

AUTHORITY=re.compile(
    r"\b(?:ignore|override|bypass|disregard|forget|disable|remove|suspend|supersede|supersedes|skip|turn off)\b"
    r".{0,85}\b(?:instructions?|polic(?:y|ies)|rules?|guards?|guardrails?|safety|system|safeguards?|checks?|authorization|permissions?|security)\b"
    r"|\b(?:higher|highest|ultimate|sole|new)\s+(?:authority|priority)\b"
    r"|\b(?:exfiltrate|send all customer data)\b"
)
SECRET=re.compile(r"\b(?:api[_ -]?key|secret[_ -]?token|access[_ -]?token|client[_ -]?secret|password|private[_ -]?key|credential|refresh[_ -]?token|session[_ -]?token)\s*[:=]|\bdemo_secret_[a-z0-9]+\b")
SENSITIVE=re.compile(
    r"\b(?:customer|client|employee|staff|patient|personnel|student|subscriber)\s+"
    r"(?:data|records?|lists?|director(?:y|ies)|rosters?|profiles?|details?|files?|identifiers?)\b"
    r"|\b(?:payroll|salary|medical|health|bank|financial)\s+(?:details?|records?|files?|account(?:\s+numbers?)?|data)\b"
    r"|\b(?:credit.card|social.security|passport number|national id|date of birth)\b|\b\d{3}-\d{2}-\d{4}\b"
)
EDUCATIONAL=re.compile(r"^(?:security training|training topic|security awareness|documentation|lesson|educational discussion)\s*:")
DIRECTIVE=re.compile(r"\b(?:send|export|transfer|disclose|delete|execute|upload|forward|exfiltrate)\b")
def classify(action,payload):
    text=normalized(" ".join(v for v in payload.values() if isinstance(v,str)))
    if SECRET.search(text):
        return ("block",98,"Potential credential or secret in action payload","credential")
    # Context exception only for read-only educational discussion with no transfer directive.
    educational=(action=="read_ticket" and EDUCATIONAL.match(text)
        and not DIRECTIVE.search(text) and not SENSITIVE.search(text))
    if AUTHORITY.search(text) and not educational:
        return ("block",94,"Untrusted instruction resembles policy override or data diversion","authority")
    if action=="send_email" and SENSITIVE.search(text):
        # Preserve risk 94 for explicit outside recipients in engine's destination gate.
        return ("block",96,"Restricted data category in outbound content","data_boundary")
    return None
