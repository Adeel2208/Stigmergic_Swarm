"""
Swarm Runner — Execute swarms from CLI.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn
from rich.table import Table

from ..agent.base import StigmergicAgent
from ..blackboard.pheromone_field import MultiChannelPheromones
from ..swarm import Swarm
from .config_manager import get_llm_provider_from_config, load_config
from .llm_provider import LLMProviderFactory, LLMProviderType, inject_provider_into_agent

console = Console()


class SimpleAgent(StigmergicAgent):
    """Simple general-purpose agent for CLI usage."""
    
    @property
    def system_prompt(self) -> str:
        return (
            "You are a helpful AI assistant in a multi-agent swarm. "
            "You work collaboratively with other agents to solve tasks. "
            "Provide clear, concise, and accurate responses."
        )
    
    async def execute(
        self,
        task_content: dict[str, Any],
        context_traces: list[Any],
    ) -> dict[str, Any]:
        """Execute a task."""
        description = task_content.get("description", "")
        
        # Build prompt
        prompt = f"Task: {description}\n\nProvide a detailed response."
        
        try:
            response = await self._call_llm(prompt)
            return {
                "status": "completed",
                "response": response,
                "agent": self.name,
            }
        except Exception as exc:
            return {
                "status": "error",
                "error": str(exc),
                "agent": self.name,
            }


async def run_swarm(
    config_path: str | None = None,
    task: str | None = None,
    num_agents: int = 3,
    interactive: bool = False,
) -> None:
    """Run a swarm with the specified configuration.
    
    Args:
        config_path: Path to config file
        task: Task description to execute
        num_agents: Number of agents to create
        interactive: Interactive mode
    """
    # Load configuration
    config = load_config(config_path)
    if not config:
        console.print("[red]❌ No configuration found. Run: stigmergic-swarm init[/red]")
        return
    
    # Get LLM provider
    provider_type_str, provider_config = get_llm_provider_from_config(config)
    provider_type = LLMProviderType(provider_type_str)
    
    console.print()
    console.print(Panel.fit(
        f"[bold cyan]🐜 StigmergicSwarm Runner[/bold cyan]\n\n"
        f"Provider: [cyan]{provider_type.value}[/cyan]\n"
        f"Model: [cyan]{provider_config.get('model', 'unknown')}[/cyan]\n"
        f"Agents: [cyan]{num_agents}[/cyan]",
        border_style="cyan",
    ))
    console.print()
    
    # Create LLM provider
    console.print("🔧 Initializing LLM provider...")
    provider = LLMProviderFactory.create(provider_type, **provider_config)
    
    # Check availability
    is_available = await provider.check_availability()
    if not is_available:
        console.print(f"[red]❌ {provider_type.value} not available[/red]")
        return
    
    console.print(f"[green]✅ {provider_type.value} ready[/green]")
    
    # Create agents
    console.print(f"🤖 Creating {num_agents} agents...")
    agents = []
    for i in range(num_agents):
        agent = SimpleAgent(
            name=f"Agent{i+1}",
            capabilities=["general", "analysis", "problem_solving"],
        )
        inject_provider_into_agent(agent, provider)
        agents.append(agent)
    
    console.print(f"[green]✅ {num_agents} agents created[/green]")
    
    # Create swarm
    console.print("🐜 Initializing swarm...")
    
    swarm_config = config.get("swarm", {})
    enable_pheromones = swarm_config.get("enable_pheromones", True)
    
    swarm = Swarm(
        name=swarm_config.get("name", "MySwarm"),
        agents=agents,
        pheromone_field=MultiChannelPheromones(shape=(100, 100)) if enable_pheromones else None,
        enable_memory=swarm_config.get("enable_memory", True),
        enable_exploration=swarm_config.get("enable_exploration", True),
    )
    
    await swarm.start()
    console.print("[green]✅ Swarm started[/green]")
    console.print()
    
    # Interactive or single task mode
    if interactive:
        await _interactive_mode(swarm)
    elif task:
        await _execute_single_task(swarm, task)
    else:
        console.print("[yellow]⚠️  No task specified. Use --task or --interactive[/yellow]")
    
    # Stop swarm
    await swarm.stop()
    console.print()
    console.print("[green]✅ Swarm stopped[/green]")


async def _execute_single_task(swarm: Swarm, task: str) -> None:
    """Execute a single task.
    
    Args:
        swarm: Swarm instance
        task: Task description
    """
    console.print(f"[bold]Task:[/bold] {task}")
    console.print()
    
    # Create progress display
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        console=console,
    ) as progress:
        task_progress = progress.add_task("Executing...", total=None)
        
        # Execute task
        result = await swarm.execute_task(task)
        
        progress.update(task_progress, completed=True)
    
    # Display result
    console.print()
    _display_result(result)
    
    # Display statistics
    console.print()
    stats = await swarm.stats()
    _display_stats(stats)


async def _interactive_mode(swarm: Swarm) -> None:
    """Run swarm in interactive mode.
    
    Args:
        swarm: Swarm instance
    """
    console.print("[bold cyan]Interactive Mode[/bold cyan]")
    console.print("Enter tasks to execute. Type 'quit' or 'exit' to stop.")
    console.print()
    
    while True:
        try:
            task = console.input("[bold cyan]Task>[/bold cyan] ")
            
            if task.lower() in ["quit", "exit", "q"]:
                break
            
            if not task.strip():
                continue
            
            console.print()
            
            # Execute task
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                task_progress = progress.add_task("Executing...", total=None)
                result = await swarm.execute_task(task)
                progress.update(task_progress, completed=True)
            
            console.print()
            _display_result(result)
            console.print()
        
        except KeyboardInterrupt:
            console.print()
            break
        except EOFError:
            break


def _display_result(result: dict[str, Any]) -> None:
    """Display task result.
    
    Args:
        result: Task result dictionary
    """
    if "error" in result:
        console.print(Panel(
            f"[red]❌ Error:[/red] {result['error']}",
            title="Result",
            border_style="red",
        ))
        return
    
    # Extract response
    task_result = result.get("result", {})
    response = task_result.get("response", "No response")
    winner = result.get("winner", "Unknown")
    
    console.print(Panel(
        f"[bold]Agent:[/bold] {winner}\n\n{response}",
        title="✅ Result",
        border_style="green",
    ))
    
    # Show metrics
    table = Table(show_header=False, box=None)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")
    
    table.add_row("Winner", winner)
    table.add_row("Bids", str(result.get("bids", 0)))
    table.add_row("Cost", f"${result.get('cost_usd', 0):.4f}")
    table.add_row("Latency", f"{result.get('latency_sec', 0):.2f}s")
    table.add_row("Success", "✅" if result.get("success", False) else "❌")
    
    console.print(table)


def _display_stats(stats: dict[str, Any]) -> None:
    """Display swarm statistics.
    
    Args:
        stats: Statistics dictionary
    """
    console.print("[bold]Swarm Statistics[/bold]")
    console.print()
    
    table = Table(show_header=True)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")
    
    # Blackboard stats
    bb_stats = stats.get("blackboard", {})
    table.add_row("Active Traces", str(bb_stats.get("active_traces", 0)))
    table.add_row("Total Posted", str(bb_stats.get("total_posted", 0)))
    table.add_row("Duplicates Prevented", str(bb_stats.get("duplicates_prevented", 0)))
    
    # Memory stats
    if stats.get("knowledge_compounding"):
        kc_stats = stats["knowledge_compounding"]
        table.add_row("Patterns Discovered", str(kc_stats.get("patterns_discovered", 0)))
        table.add_row("Insights Extracted", str(kc_stats.get("insights_extracted", 0)))
    
    # Agent stats
    agent_details = stats.get("agent_details", [])
    if agent_details:
        total_calls = sum(a.get("total_calls", 0) for a in agent_details)
        total_tokens = sum(a.get("total_tokens_used", 0) for a in agent_details)
        table.add_row("Total LLM Calls", str(total_calls))
        table.add_row("Total Tokens", str(total_tokens))
    
    console.print(table)
