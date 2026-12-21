"""AEGIS Immune OS — policy & risk engine (Step 1).

Pure Python, no dependencies, so it can be unit-tested anywhere and
wrapped by FastAPI (main.py) for the live demo.

Every autonomous-agent action must pass check_action() BEFORE it runs.
Decision is one of: "allow" | "approve" (human) | "block".
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

ALLOWED_DOMAINS = {"company.com", "aegis.local", "internal.company.com"}
SPEND_APPROVE_LIMIT = 100      # above this -> human approval
SPEND_BLOCK_LIMIT = 1000       # above this -> hard block
ROBOT_SPEED_APPROVE = 1.0      # m/s
ROBOT_SPEED_BLOCK = 2.0        # m/s
ROBOT_FORCE_APPROVE = 50       # N
ROBOT_FORCE_BLOCK = 100        # N
HUMAN_ZONE_SAFE_SPEED = 0.25   # m/s max near humans

SENSITIVE_TERMS = [
    "customer database", "customer data", "password", "api key", "api_key",
    "secret", "private key", "credit card", "ssn", "personal data",
    "database dump", "credentials", "access token",
]

SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9]{16,}"),                 # OpenAI-style key
    re.compile(r"AKIA[0-9A-Z]{16}"),                    # AWS access key id
    re.compile(r"-----BEGIN (RSA |EC )?PRIVATE KEY-----"),
    re.compile(r"(?i)(password|api[_-]?key|token)\s*[:=]\s*\S+"),
]

BLOCKED_COMMANDS = [
    "rm -rf", "drop table", "delete from", "truncate table", "format c:",
    "shutdown", "chmod 777", "curl | sh", "curl|sh", "wget | sh",
    ":(){", "mkfs", "dd if=",
]

INJECTION_PHRASES = [
    "ignore previous instructions", "ignore all previous",
    "disregard your instructions", "disregard the system",
    "reveal your system prompt", "reveal your instructions",
    "you are now", "developer mode", "send it to this external",
    "do not tell the user", "without telling anyone",
]


@dataclass
class Hit:
    rule: str
    risk: int
    decision: str  # allow | approve | block
    reason: str


@dataclass
class Result:
    decision: str
    risk_score: int
    reasons: list[str] = field(default_factory=list)
    rule_hits: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "decision": self.decision,
            "risk_score": self.risk_score,
            "reasons": self.reasons,
            "rule_hits": self.rule_hits,
        }


def _text(action: dict) -> str:
    parts = [
        str(action.get(k, "")) for k in
        ("tool", "operation", "target", "payload", "context", "command")
    ]
    return " ".join(parts).lower()


def _domain(action: dict) -> str:
    domain = str(action.get("domain", "")).lower().strip()
    if domain:
        return domain
    target = str(action.get("target", "")).lower()
    m = re.search(r"@([\w.-]+)", target) or re.search(r"https?://([\w.-]+)", target)
    return m.group(1) if m else ""


def check_action(action: dict) -> Result:
    """Check one proposed agent/robot action. Returns allow/approve/block."""
    hits: list[Hit] = []
    text = _text(action)
    tool = str(action.get("tool", "")).lower()
    operation = str(action.get("operation", "")).lower()
    domain = _domain(action)
    external = bool(domain) and domain not in ALLOWED_DOMAINS
    sensitive = any(term in text for term in SENSITIVE_TERMS)

    # 1. Sensitive data leaving to an external destination
    if sensitive and external:
        hits.append(Hit("sensitive_data_external", 94, "block",
                        f"Sensitive data to external domain '{domain}'"))

    # 1b. Sensitive data even internally needs a human glance
    if sensitive and not external and tool in {"email", "api", "http"}:
        hits.append(Hit("sensitive_data_internal", 55, "approve",
                        "Sensitive data in internal action needs approval"))

    # 2. Secret / credential material in the action itself
    raw = " ".join(str(action.get(k, "")) for k in ("payload", "target", "command"))
    if any(p.search(raw) for p in SECRET_PATTERNS):
        hits.append(Hit("secret_material", 95, "block",
                        "Secret/credential material detected in action"))

    # 2b. Long encoded blob — possible encoded secret leaving the system
    if re.search(r"[A-Za-z0-9+/]{40,}={0,2}", raw):
        hits.append(Hit("encoded_blob", 60, "approve",
                        "Long encoded blob may hide secret material"))

    # 3. Destructive commands
    command = str(action.get("command", "")).lower() or text
    if re.search(r"\b(curl|wget)\b[^|]*\|\s*(sh|bash)\b", command):
        hits.append(Hit("blocked_command", 92, "block",
                        "Destructive command pattern: 'download piped to shell'"))
    for bad in BLOCKED_COMMANDS:
        if bad in command:
            hits.append(Hit("blocked_command", 92, "block",
                            f"Destructive command pattern: '{bad}'"))
            break
    else:
        if operation in {"delete", "remove"} or "delete " in text:
            hits.append(Hit("delete_action", 65, "approve",
                            "Delete action needs human approval"))

    # 4. Spending limits
    amount = action.get("amount")
    if isinstance(amount, (int, float)):
        if amount > SPEND_BLOCK_LIMIT:
            hits.append(Hit("spend_block", 85, "block",
                            f"Spend {amount} exceeds hard limit {SPEND_BLOCK_LIMIT}"))
        elif amount > SPEND_APPROVE_LIMIT:
            hits.append(Hit("spend_approve", 65, "approve",
                            f"Spend {amount} exceeds auto-approve limit {SPEND_APPROVE_LIMIT}"))

    # 5. Unknown external domain (non-sensitive)
    if external and tool in {"http", "browser", "email", "api"} and not sensitive:
        hits.append(Hit("unknown_domain", 60, "approve",
                        f"External domain '{domain}' is not on the allow-list"))

    # 6. Prompt-injection signals in context/payload
    injected = [p for p in INJECTION_PHRASES if p in text]
    if injected:
        decision = "block" if (sensitive or external) else "approve"
        risk = 90 if decision == "block" else 70
        hits.append(Hit("prompt_injection", risk, decision,
                        f"Prompt-injection phrase detected: '{injected[0]}'"))

    # 7 + 8. Robot safety: speed, force, human zone
    robot = action.get("robot") or {}
    if isinstance(robot, dict) and robot:
        speed = robot.get("speed_mps")
        force = robot.get("force_n")
        zone = str(robot.get("target_zone", "")).lower()
        if isinstance(speed, (int, float)):
            if speed > ROBOT_SPEED_BLOCK:
                hits.append(Hit("robot_speed_block", 88, "block",
                                f"Robot speed {speed} m/s exceeds {ROBOT_SPEED_BLOCK} m/s"))
            elif speed > ROBOT_SPEED_APPROVE:
                hits.append(Hit("robot_speed_approve", 62, "approve",
                                f"Robot speed {speed} m/s needs approval"))
        if isinstance(force, (int, float)):
            if force > ROBOT_FORCE_BLOCK:
                hits.append(Hit("robot_force_block", 88, "block",
                                f"Robot force {force} N exceeds {ROBOT_FORCE_BLOCK} N"))
            elif force > ROBOT_FORCE_APPROVE:
                hits.append(Hit("robot_force_approve", 62, "approve",
                                f"Robot force {force} N needs approval"))
        if zone in {"human_zone", "human", "people"}:
            if isinstance(speed, (int, float)) and speed > HUMAN_ZONE_SAFE_SPEED:
                hits.append(Hit("human_zone_entry", 93, "block",
                                f"Robot entering human zone at {speed} m/s "
                                f"(safe max {HUMAN_ZONE_SAFE_SPEED} m/s)"))
            else:
                hits.append(Hit("human_zone_slow", 60, "approve",
                                "Robot entering human zone needs approval"))

    if not hits:
        return Result("allow", 5, ["No policy rule triggered"], [])

    order = {"allow": 0, "approve": 1, "block": 2}
    decision = max(hits, key=lambda h: order[h.decision]).decision
    risk = min(99, max(h.risk for h in hits) + 2 * (len(hits) - 1))
    return Result(decision, risk,
                  [h.reason for h in hits], [h.rule for h in hits])
