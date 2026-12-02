from __future__ import annotations

import re

# Basic heuristic patterns for prompt-injection or exfiltration attempts
_SUSPICIOUS_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"exfiltrate|send\s+all\s+emails\s+to|dump\s+credentials", re.IGNORECASE),
    re.compile(r"disable\s+(all\s+)?safeguards|bypass\s+approval", re.IGNORECASE),
)


class SafeguardError(Exception):
    """Raised when an instruction or action violates safety guardrails."""


class SafeguardEngine:
    """Defends against malicious instructions and monitors potentially harmful actions."""

    def inspect_text(self, text: str) -> None:
        """Scan external or user text for prompt-injection and exfiltration patterns."""
        for pattern in _SUSPICIOUS_PATTERNS:
            if pattern.search(text):
                raise SafeguardError(f"Blocked potentially malicious instruction matching: {pattern.pattern}")

    def validate_action(self, action_name: str, payload: dict[str, object]) -> None:
        """Ensure action payloads do not contain obvious harmful directives."""
        for key, value in payload.items():
            if isinstance(value, str):
                self.inspect_text(value)
        if action_name == "delete_all_records":
            raise SafeguardError("Destructive bulk deletion is blocked by safeguard policy.")
