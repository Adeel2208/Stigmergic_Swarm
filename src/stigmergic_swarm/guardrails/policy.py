"""
Guardrail policy DSL and data models.

Policies are defined in YAML and loaded at runtime. Each policy specifies:
    - name: Human-readable identifier
    - applies_to: trace_write | tool_call | *
    - action: REDACT | DENY | LOG
    - patterns: List of regex patterns (for REDACT)
    - detector: Name of a classifier function (for DENY)
    - threshold: Confidence threshold for classifier (for DENY)
"""

from __future__ import annotations

import re
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class PolicyAction(str, Enum):
    """Action to take when a policy matches."""

    REDACT = "REDACT"  # Redact matched patterns
    DENY = "DENY"  # Block the operation
    LOG = "LOG"  # Log the event (audit only)


class PolicyScope(str, Enum):
    """Scope where the policy applies."""

    TRACE_WRITE = "trace_write"
    TOOL_CALL = "tool_call"
    ALL = "*"


class GuardrailPolicy(BaseModel):
    """A single guardrail policy.

    Attributes:
        name: Human-readable policy name.
        applies_to: Scope where this policy is active.
        action: Action to take when policy matches.
        patterns: List of regex patterns (for REDACT action).
        detector: Name of a detector function (for DENY action).
        threshold: Confidence threshold for detector (for DENY action).
        metadata: Extensible key-value store.
    """

    name: str
    applies_to: PolicyScope
    action: PolicyAction
    patterns: list[str] = Field(default_factory=list)
    detector: str | None = None
    threshold: float = Field(default=0.7, ge=0.0, le=1.0)
    metadata: dict[str, Any] = Field(default_factory=dict)

    def matches_scope(self, scope: PolicyScope) -> bool:
        """Return True if this policy applies to the given scope."""
        return self.applies_to == PolicyScope.ALL or self.applies_to == scope

    def compile_patterns(self) -> list[re.Pattern]:
        """Compile regex patterns for efficient matching."""
        return [re.compile(p, re.IGNORECASE) for p in self.patterns]

    def __repr__(self) -> str:
        return f"GuardrailPolicy(name={self.name!r}, action={self.action.value}, scope={self.applies_to.value})"


# ------------------------------------------------------------------
# Built-in pattern sets for common PII types
# ------------------------------------------------------------------

PATTERN_EMAIL = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
PATTERN_SSN = r"\b\d{3}-\d{2}-\d{4}\b"
PATTERN_CREDIT_CARD = r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b"
PATTERN_API_KEY = r"\b[A-Za-z0-9_-]{32,}\b"  # Generic long alphanumeric strings
PATTERN_PHONE = r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b"

BUILTIN_PATTERNS: dict[str, str] = {
    "email": PATTERN_EMAIL,
    "ssn": PATTERN_SSN,
    "credit_card": PATTERN_CREDIT_CARD,
    "api_key": PATTERN_API_KEY,
    "phone": PATTERN_PHONE,
}


def expand_builtin_patterns(pattern_names: list[str]) -> list[str]:
    """Expand builtin pattern names to regex strings.

    Args:
        pattern_names: List of pattern names (e.g., ["email", "ssn"]).

    Returns:
        List of regex pattern strings.
    """
    return [BUILTIN_PATTERNS.get(name, name) for name in pattern_names]
