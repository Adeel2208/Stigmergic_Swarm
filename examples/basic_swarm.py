"""
Basic StigmergicSwarm example.

This example demonstrates:
1. Creating custom agents
2. Setting up a swarm with all seven mechanisms
3. Executing a task
4. Inspecting results and statistics
"""

import asyncio
import os
from typing import Any

from stigmergic_swarm import (
    Auctioneer,
    AuctionStrategy,
    Blackboard,
    Capability,
    GuardrailEngine,
    SpectralStigmergicOperator,
    StigmergicAgent,
    Swarm,
    TieredRouter,
)


# Define custom agents
class CodeAnalyzer(StigmergicAgent):
    """Analyzes code for quality issues."""

    @property
    def system_prompt(self) -> str:
        return """You are a code quality analyzer. Analyze code for:
        - Complexity issues
        - Code smells
        - Maintainability concerns
        - Best practice violations
        
        Provide specific, actionable recommendations."""

    async def execute(self, task_content: dict[str, Any], context_traces: list) -> dict[str, Any]:
        description = task_content.get("description", "")
        prompt = f"Analyze this codebase: {description}\n\nProvide a structured analysis."

        result = await self._call_llm(prompt, temperature=0.3)

        return {
            "analysis": result,
            "severity": 0.7,
            "recommendations": ["Refactor complex functions", "Add type hints", "Improve documentation"],
        }


class SecurityScanner(StigmergicAgent):
    """Scans code for security vulnerabilities."""

    @property
    def system_prompt(self) -> str:
        return """You are a security scanner. Identify:
        - SQL injection risks
        - XSS vulnerabilities
        - Authentication issues
        - Secrets in code
        
        Rate severity as critical/high/medium/low."""

    async def execute(self, task_content: dict[str, Any], context_traces: list) -> dict[str, Any]:
        description = task_content.get("description", "")
        prompt = f"Security scan: {description}\n\nIdentify vulnerabilities."

        result = await self._call_llm(prompt, temperature=0.2)

        return {
            "vulnerabilities": result,
            "severity": 0.9,
            "critical_count": 0,
            "high_count": 2,
        }


class Synthesizer(StigmergicAgent):
    """Synthesizes findings from multiple agents."""

    @property
    def system_prompt(self) -> str:
        return """You are a synthesis agent. Review findings from multiple agents and:
        - Identify cross-cutting themes
        - Prioritize issues by impact
        - Generate actionable recommendations
        - Create a coherent narrative"""

    async def execute(self, task_content: dict[str, Any], context_traces: list) -> dict[str, Any]:
        # In a real implementation, would read from blackboard
        prompt = "Synthesize findings from code analysis and security scan."

        result = await self._call_llm(prompt, temperature=0.5)

        return {
            "synthesis": result,
            "themes": ["Code quality", "Security", "Documentation"],
            "priority_actions": ["Fix auth vulnerabilities", "Reduce complexity"],
        }


async def main():
    """Run the basic swarm example."""
    # Check for API key
    if not os.environ.get("GOOGLE_API_KEY") and not os.environ.get("GEMINI_API_KEY"):
        print("⚠️  Warning: GOOGLE_API_KEY or GEMINI_API_KEY not set")
        print("Set your API key: export GOOGLE_API_KEY=your_key_here")
        print("Continuing with mock mode...\n")

    print("🐝 StigmergicSwarm Basic Example\n")

    # Create agents
    analyzer = CodeAnalyzer(
        name="CodeAnalyzer",
        capabilities=[Capability.STATIC_ANALYSIS, Capability.COMPLEXITY_ANALYSIS],
        model="gemini-2.0-flash",
    )

    scanner = SecurityScanner(
        name="SecurityScanner",
        capabilities=[Capability.SECURITY_SCAN],
        model="gemini-2.0-flash",
    )

    synthesizer = Synthesizer(
        name="Synthesizer",
        capabilities=[Capability.SYNTHESIS],
        model="gemini-2.0-pro",
    )

    # Create swarm components
    blackboard = Blackboard(eviction_interval=30.0)
    auctioneer = Auctioneer(strategy=AuctionStrategy.MAX_CONFIDENCE_PER_DOLLAR, bid_timeout=5.0)
    router = TieredRouter(budget_usd=1.0)
    spectral_op = SpectralStigmergicOperator(k=8, similarity_threshold=0.6)

    # Optional: Load guardrails from YAML
    # guardrails = GuardrailEngine.from_yaml("examples/policies.yaml")
    guardrails = GuardrailEngine()

    # Create swarm
    swarm = Swarm(
        name="CodeReviewSwarm",
        agents=[analyzer, scanner, synthesizer],
        blackboard=blackboard,
        auctioneer=auctioneer,
        router=router,
        guardrails=guardrails,
        spectral_op=spectral_op,
    )

    # Start swarm
    await swarm.start()

    print("✅ Swarm started with 3 agents\n")

    # Execute a task
    print("📋 Executing task: Analyze codebase for issues\n")

    result = await swarm.execute_task(
        task_description="Analyze this Python codebase for code quality and security issues",
        required_capabilities=["static_analysis", "security_scan"],
        deadline_seconds=30.0,
        enable_replay=True,
    )

    # Display results
    print("=" * 60)
    print("RESULTS")
    print("=" * 60)
    print(f"Winner: {result.get('winner')}")
    print(f"Cost: ${result.get('cost_usd', 0):.4f}")
    print(f"Latency: {result.get('latency_sec', 0):.2f}s")
    print(f"Bids received: {result.get('bids', 0)}")
    print(f"Run ID: {result.get('run_id')}")
    print()

    # Show swarm statistics
    stats = await swarm.stats()
    print("=" * 60)
    print("SWARM STATISTICS")
    print("=" * 60)
    print(f"Blackboard traces: {stats['blackboard']['total_traces']}")
    print(f"Active traces: {stats['blackboard']['active_traces']}")
    print(f"Auctions run: {stats['auctions']}")
    print(f"Router spent: ${stats['router']['spent_usd']:.4f}")
    print(f"Spectral embeddings: {stats['spectral']['embeddings']}")
    print()

    # Stop swarm
    await swarm.stop()
    print("✅ Swarm stopped")


if __name__ == "__main__":
    asyncio.run(main())
