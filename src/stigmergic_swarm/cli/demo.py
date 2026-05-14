"""
Interactive Demo — Showcase StigmergicSwarm capabilities.
"""

from __future__ import annotations

import asyncio
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from ..agent.base import StigmergicAgent
from ..blackboard.pheromone_field import MultiChannelPheromones
from ..swarm import Swarm
from .config_manager import get_llm_provider_from_config, load_config
from .llm_provider import LLMProviderFactory, LLMProviderType, inject_provider_into_agent

console = Console()


class DemoAgent(StigmergicAgent):
    """Demo agent with specific role."""
    
    def __init__(self, name: str, role: str, capabilities: list[str]):
        super().__init__(name=name, capabilities=capabilities)
        self.role = role
    
    @property
    def system_prompt(self) -> str:
        return f"You are {self.role}. {self.description}"
    
    async def execute(
        self,
        task_content: dict[str, Any],
        context_traces: list[Any],
    ) -> dict[str, Any]:
        """Execute a task."""
        description = task_content.get("description", "")
        
        prompt = f"Task: {description}\n\nAs {self.role}, provide your analysis."
        
        try:
            response = await self._call_llm(prompt)
            return {
                "status": "completed",
                "response": response,
                "agent": self.name,
                "role": self.role,
            }
        except Exception as exc:
            return {
                "status": "error",
                "error": str(exc),
                "agent": self.name,
            }


async def run_demo(scenario: str = "basic") -> None:
    """Run an interactive demo.
    
    Args:
        scenario: Demo scenario (basic, security, research)
    """
    console.print()
    console.print(Panel.fit(
        "[bold cyan]🎮 StigmergicSwarm Demo[/bold cyan]\n\n"
        f"Scenario: [cyan]{scenario}[/cyan]",
        border_style="cyan",
    ))
    console.print()
    
    # Load configuration
    config = load_config()
    if not config:
        console.print("[yellow]⚠️  No configuration found. Using defaults...[/yellow]")
        config = {"llm": {"provider": "gemini", "model": "gemini-2.0-flash-exp"}}
    
    # Get LLM provider
    provider_type_str, provider_config = get_llm_provider_from_config(config)
    provider_type = LLMProviderType(provider_type_str)
    
    console.print(f"🔧 Initializing {provider_type.value}...")
    provider = LLMProviderFactory.create(provider_type, **provider_config)
    
    is_available = await provider.check_availability()
    if not is_available:
        console.print(f"[red]❌ {provider_type.value} not available[/red]")
        return
    
    console.print(f"[green]✅ {provider_type.value} ready[/green]")
    
    # Create scenario-specific agents
    if scenario == "basic":
        agents = await _create_basic_agents(provider)
        tasks = [
            "Explain how photosynthesis works",
            "Write a haiku about artificial intelligence",
            "Calculate the factorial of 10",
        ]
    elif scenario == "security":
        agents = await _create_security_agents(provider)
        tasks = [
            "Analyze potential SQL injection vulnerabilities in a login form",
            "Review authentication best practices for a REST API",
            "Identify common XSS attack vectors",
        ]
    elif scenario == "research":
        agents = await _create_research_agents(provider)
        tasks = [
            "Summarize recent advances in quantum computing",
            "Compare different machine learning architectures",
            "Explain the implications of climate change on agriculture",
        ]
    else:
        console.print(f"[red]❌ Unknown scenario: {scenario}[/red]")
        return
    
    # Create swarm
    console.print(f"🐜 Creating swarm with {len(agents)} agents...")
    swarm = Swarm(
        name=f"{scenario.capitalize()}DemoSwarm",
        agents=agents,
        pheromone_field=MultiChannelPheromones(shape=(100, 100)),
        enable_memory=True,
        enable_exploration=True,
    )
    
    await swarm.start()
    console.print("[green]✅ Swarm started[/green]")
    console.print()
    
    # Execute demo tasks
    console.print(f"[bold]Running {len(tasks)} demo tasks...[/bold]")
    console.print()
    
    results = []
    for i, task in enumerate(tasks, 1):
        console.print(f"[cyan]Task {i}/{len(tasks)}:[/cyan] {task}")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task_progress = progress.add_task("Executing...", total=None)
            result = await swarm.execute_task(task)
            progress.update(task_progress, completed=True)
        
        results.append(result)
        
        # Show result
        _display_demo_result(result, i)
        console.print()
    
    # Show final statistics
    console.print("[bold cyan]Demo Complete![/bold cyan]")
    console.print()
    
    stats = await swarm.stats()
    _display_demo_stats(stats, results)
    
    # Stop swarm
    await swarm.stop()
    console.print()
    console.print("[green]✅ Demo finished[/green]")


async def _create_basic_agents(provider: Any) -> list[DemoAgent]:
    """Create basic demo agents."""
    agents = [
        DemoAgent(
            name="Analyst",
            role="a data analyst",
            capabilities=["analysis", "data_processing", "statistics"],
        ),
        DemoAgent(
            name="Writer",
            role="a creative writer",
            capabilities=["writing", "creativity", "storytelling"],
        ),
        DemoAgent(
            name="Mathematician",
            role="a mathematician",
            capabilities=["mathematics", "logic", "problem_solving"],
        ),
    ]
    
    for agent in agents:
        inject_provider_into_agent(agent, provider)
    
    return agents


async def _create_security_agents(provider: Any) -> list[DemoAgent]:
    """Create security demo agents."""
    agents = [
        DemoAgent(
            name="SecurityAuditor",
            role="a security auditor specializing in vulnerability assessment",
            capabilities=["security_analysis", "vulnerability_assessment", "penetration_testing"],
        ),
        DemoAgent(
            name="CodeReviewer",
            role="a code reviewer focused on security best practices",
            capabilities=["code_review", "security_analysis", "best_practices"],
        ),
        DemoAgent(
            name="ThreatAnalyst",
            role="a threat analyst identifying attack vectors",
            capabilities=["threat_analysis", "attack_vectors", "risk_assessment"],
        ),
    ]
    
    for agent in agents:
        inject_provider_into_agent(agent, provider)
    
    return agents


async def _create_research_agents(provider: Any) -> list[DemoAgent]:
    """Create research demo agents."""
    agents = [
        DemoAgent(
            name="Researcher",
            role="a research scientist",
            capabilities=["research", "analysis", "synthesis"],
        ),
        DemoAgent(
            name="Synthesizer",
            role="a knowledge synthesizer",
            capabilities=["synthesis", "summarization", "integration"],
        ),
        DemoAgent(
            name="Critic",
            role="a critical thinker",
            capabilities=["critical_thinking", "evaluation", "analysis"],
        ),
    ]
    
    for agent in agents:
        inject_provider_into_agent(agent, provider)
    
    return agents


def _display_demo_result(result: dict[str, Any], task_num: int) -> None:
    """Display demo task result."""
    if "error" in result:
        console.print(f"[red]❌ Task {task_num} failed: {result['error']}[/red]")
        return
    
    task_result = result.get("result", {})
    response = task_result.get("response", "No response")
    winner = result.get("winner", "Unknown")
    role = task_result.get("role", "")
    
    # Truncate long responses
    if len(response) > 200:
        response = response[:200] + "..."
    
    console.print(Panel(
        f"[bold]Winner:[/bold] {winner} ({role})\n\n{response}",
        title=f"✅ Task {task_num} Result",
        border_style="green",
    ))


def _display_demo_stats(stats: dict[str, Any], results: list[dict[str, Any]]) -> None:
    """Display demo statistics."""
    from rich.table import Table
    
    table = Table(title="Demo Statistics", show_header=True)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")
    
    # Task results
    successful = sum(1 for r in results if r.get("success", False))
    table.add_row("Tasks Executed", str(len(results)))
    table.add_row("Successful", str(successful))
    table.add_row("Failed", str(len(results) - successful))
    
    # Cost and latency
    total_cost = sum(r.get("cost_usd", 0) for r in results)
    avg_latency = sum(r.get("latency_sec", 0) for r in results) / len(results) if results else 0
    table.add_row("Total Cost", f"${total_cost:.4f}")
    table.add_row("Avg Latency", f"{avg_latency:.2f}s")
    
    # Swarm intelligence
    bb_stats = stats.get("blackboard", {})
    table.add_row("Active Traces", str(bb_stats.get("active_traces", 0)))
    table.add_row("Duplicates Prevented", str(bb_stats.get("duplicates_prevented", 0)))
    
    if stats.get("knowledge_compounding"):
        kc_stats = stats["knowledge_compounding"]
        table.add_row("Patterns Discovered", str(kc_stats.get("patterns_discovered", 0)))
    
    console.print(table)
