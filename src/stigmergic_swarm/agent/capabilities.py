"""
Agent capability declarations for the Contract-Net bidding layer.

Capabilities are string tags that agents declare and task offers require.
The intersection of declared vs. required capabilities determines bid eligibility.

Examples:
    Capability.STATIC_ANALYSIS, Capability.SECURITY_SCAN, etc.
"""

from __future__ import annotations

from enum import Enum


class Capability(str, Enum):
    """Standard capability tags for StigmergicSwarm agents.

    Agents declare a subset of these; task offers specify required_capabilities.
    Custom capabilities can be passed as plain strings — this enum covers the
    built-in demo swarm capabilities.
    """

    # Code analysis
    STATIC_ANALYSIS = "static_analysis"
    DEPENDENCY_AUDIT = "dependency_audit"
    TEST_COVERAGE = "test_coverage"
    SECURITY_SCAN = "security_scan"
    DOC_ANALYSIS = "doc_analysis"
    COMPLEXITY_ANALYSIS = "complexity_analysis"

    # Synthesis and planning
    SYNTHESIS = "synthesis"
    PRD_DRAFTING = "prd_drafting"
    TRIAGE = "triage"

    # General
    CODE_GENERATION = "code_generation"
    CODE_REVIEW = "code_review"
    RESEARCH = "research"
    SUMMARIZATION = "summarization"
    QUESTION_ANSWERING = "question_answering"

    # Infrastructure
    ORCHESTRATION = "orchestration"
    ROUTING = "routing"
    GUARDRAIL_ENFORCEMENT = "guardrail_enforcement"
