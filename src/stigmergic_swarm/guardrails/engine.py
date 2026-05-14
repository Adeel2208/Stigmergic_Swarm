"""
Guardrail enforcement engine.

The GuardrailEngine loads policies from YAML and enforces them at runtime.
It provides three enforcement points:
    1. check_trace_write: Before posting a trace to the blackboard.
    2. check_tool_call: Before executing a tool.
    3. audit: Log all guardrail events to structured JSONL.

Injection detection uses a focused Gemini Flash classifier (single-shot, low-temp).
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

import structlog
import yaml

from .detectors import detect_injection
from .policy import GuardrailPolicy, PolicyAction, PolicyScope, expand_builtin_patterns

logger = structlog.get_logger(__name__)


class GuardrailViolation(Exception):
    """Raised when a guardrail policy denies an operation."""

    def __init__(self, policy_name: str, message: str) -> None:
        self.policy_name = policy_name
        self.message = message
        super().__init__(f"Guardrail violation [{policy_name}]: {message}")


class GuardrailEngine:
    """Enforces guardrail policies at runtime.

    The engine:
    1. Loads policies from YAML (or accepts them programmatically).
    2. Enforces REDACT, DENY, and LOG actions at trace_write and tool_call points.
    3. Logs all guardrail events to a structured audit trail.
    4. Surfaces guardrail events live for dashboards.

    Attributes:
        policies: List of loaded GuardrailPolicy instances.
        _audit_log: Structured log of all guardrail events.
        _llm_client: Optional LLM client for injection detection.
    """

    def __init__(
        self,
        policies: list[GuardrailPolicy] | None = None,
        llm_client: Any | None = None,
    ) -> None:
        self.policies = policies or []
        self._audit_log: list[dict[str, Any]] = []
        self._llm_client = llm_client

    @classmethod
    def from_yaml(cls, yaml_path: str, llm_client: Any | None = None) -> "GuardrailEngine":
        """Load policies from a YAML file.

        Args:
            yaml_path: Path to YAML policy file.
            llm_client: Optional LLM client for injection detection.

        Returns:
            GuardrailEngine instance with loaded policies.
        """
        with open(yaml_path, "r") as f:
            data = yaml.safe_load(f)

        policies = []
        for policy_dict in data.get("policies", []):
            # Expand builtin pattern names
            if "patterns" in policy_dict:
                policy_dict["patterns"] = expand_builtin_patterns(policy_dict["patterns"])
            policies.append(GuardrailPolicy(**policy_dict))

        logger.info("guardrails.loaded", policies=len(policies), source=yaml_path)
        return cls(policies=policies, llm_client=llm_client)

    # ------------------------------------------------------------------
    # Enforcement points
    # ------------------------------------------------------------------

    async def check_trace_write(self, content: dict[str, Any], posted_by: str) -> dict[str, Any]:
        """Enforce policies before posting a trace to the blackboard.

        Args:
            content: Trace content dict.
            posted_by: Name of the agent posting the trace.

        Returns:
            Possibly redacted content dict.

        Raises:
            GuardrailViolation: If a DENY policy matches.
        """
        scope = PolicyScope.TRACE_WRITE
        applicable = [p for p in self.policies if p.matches_scope(scope)]

        for policy in applicable:
            if policy.action == PolicyAction.REDACT:
                content = self._redact(content, policy)
            elif policy.action == PolicyAction.DENY:
                if await self._should_deny(content, policy):
                    self._audit("deny", policy.name, scope.value, posted_by)
                    raise GuardrailViolation(policy.name, "Trace write denied by policy")
            elif policy.action == PolicyAction.LOG:
                self._audit("log", policy.name, scope.value, posted_by, content=content)

        return content

    async def check_tool_call(self, tool_name: str, args: dict[str, Any], agent_name: str) -> None:
        """Enforce policies before executing a tool.

        Args:
            tool_name: Name of the tool being called.
            args: Tool arguments.
            agent_name: Name of the calling agent.

        Raises:
            GuardrailViolation: If a DENY policy matches.
        """
        scope = PolicyScope.TOOL_CALL
        applicable = [p for p in self.policies if p.matches_scope(scope)]

        for policy in applicable:
            if policy.action == PolicyAction.DENY:
                if await self._should_deny(args, policy):
                    self._audit("deny", policy.name, scope.value, agent_name, tool=tool_name)
                    raise GuardrailViolation(policy.name, f"Tool call '{tool_name}' denied by policy")
            elif policy.action == PolicyAction.LOG:
                self._audit("log", policy.name, scope.value, agent_name, tool=tool_name, args=args)

    # ------------------------------------------------------------------
    # Internal enforcement logic
    # ------------------------------------------------------------------

    def _redact(self, content: dict[str, Any], policy: GuardrailPolicy) -> dict[str, Any]:
        """Redact matched patterns in content dict (recursive)."""
        patterns = policy.compile_patterns()

        def _redact_value(value: Any) -> Any:
            if isinstance(value, str):
                for pattern in patterns:
                    value = pattern.sub("[REDACTED]", value)
                return value
            elif isinstance(value, dict):
                return {k: _redact_value(v) for k, v in value.items()}
            elif isinstance(value, list):
                return [_redact_value(v) for v in value]
            return value

        redacted = _redact_value(content)
        self._audit("redact", policy.name, "trace_write", "system", patterns=len(patterns))
        return redacted

    async def _should_deny(self, content: dict[str, Any], policy: GuardrailPolicy) -> bool:
        """Return True if content should be denied by this policy.

        Uses the detector specified in the policy (e.g., 'injection_classifier').
        """
        if policy.detector == "injection_classifier":
            # Use focused Gemini Flash classifier
            content_str = str(content)
            score = await detect_injection(content_str, llm_client=self._llm_client)
            return score >= policy.threshold

        # Unknown detector — default to allow
        logger.warning("guardrails.unknown_detector", detector=policy.detector)
        return False

    def _audit(self, event: str, policy: str, scope: str, agent: str, **kwargs: Any) -> None:
        """Append a structured audit event."""
        self._audit_log.append({
            "event": event,
            "policy": policy,
            "scope": scope,
            "agent": agent,
            "ts": time.time(),
            **kwargs,
        })

    # ------------------------------------------------------------------
    # Introspection
    # ------------------------------------------------------------------

    def get_audit_log(self) -> list[dict[str, Any]]:
        """Return the full audit log (structured JSONL-compatible dicts)."""
        return list(self._audit_log)

    def stats(self) -> dict[str, Any]:
        """Return guardrail statistics."""
        events_by_type = {}
        for entry in self._audit_log:
            event = entry["event"]
            events_by_type[event] = events_by_type.get(event, 0) + 1

        return {
            "total_events": len(self._audit_log),
            "by_type": events_by_type,
            "policies_loaded": len(self.policies),
        }

    def __repr__(self) -> str:
        return f"GuardrailEngine(policies={len(self.policies)}, events={len(self._audit_log)})"
