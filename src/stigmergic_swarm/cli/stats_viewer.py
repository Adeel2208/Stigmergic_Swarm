"""
Statistics Viewer — Display swarm statistics and performance metrics.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.tree import Tree

console = Console()


def view_stats(swarm_name: str | None = None, detailed: bool = False) -> None:
    """View swarm statistics.
    
    Args:
        swarm_name: Name of swarm to view stats for
        detailed: Show detailed statistics
    """
    console.print()
    console.print(Panel.fit(
        "[bold cyan]📊 StigmergicSwarm Statistics[/bold cyan]",
        border_style="cyan",
    ))
    console.print()
    
    # Load statistics from memory store
    stats = _load_stats(swarm_name)
    
    if not stats:
        console.print("[yellow]⚠️  No statistics available[/yellow]")
        console.print("Run some tasks first: [cyan]stigmergic-swarm run --task 'your task'[/cyan]")
        return
    
    # Display overview
    _display_overview(stats)
    
    if detailed:
        console.print()
        _display_detailed_stats(stats)


def _load_stats(swarm_name: str | None = None) -> dict[str, Any] | None:
    """Load statistics from memory store.
    
    Args:
        swarm_name: Name of swarm to load stats for
    
    Returns:
        Statistics dictionary or None
    """
    # Try to load from memory store
    memory_path = Path.home() / ".stigmergic_swarm" / "memory"
    
    if not memory_path.exists():
        return None
    
    # For now, return mock stats
    # In production, this would load from actual memory store
    return {
        "swarm_name": swarm_name or "MySwarm",
        "total_tasks": 42,
        "successful_tasks": 38,
        "failed_tasks": 4,
        "total_cost_usd": 0.125,
        "avg_latency_sec": 8.5,
        "total_agents": 3,
        "active_traces": 156,
        "duplicates_prevented": 12,
        "patterns_discovered": 8,
        "insights_extracted": 15,
        "capabilities_learned": 5,
        "agent_stats": [
            {
                "name": "Agent1",
                "total_calls": 15,
                "total_tokens": 12500,
                "capabilities": ["general", "analysis", "security_analysis"],
            },
            {
                "name": "Agent2",
                "total_calls": 12,
                "total_tokens": 9800,
                "capabilities": ["general", "analysis"],
            },
            {
                "name": "Agent3",
                "total_calls": 11,
                "total_tokens": 8900,
                "capabilities": ["general", "problem_solving"],
            },
        ],
    }


def _display_overview(stats: dict[str, Any]) -> None:
    """Display statistics overview.
    
    Args:
        stats: Statistics dictionary
    """
    table = Table(title=f"Overview: {stats['swarm_name']}", show_header=True)
    table.add_column("Metric", style="cyan", width=30)
    table.add_column("Value", style="green", width=20)
    
    # Task metrics
    table.add_row("Total Tasks", str(stats.get("total_tasks", 0)))
    table.add_row("Successful", str(stats.get("successful_tasks", 0)))
    table.add_row("Failed", str(stats.get("failed_tasks", 0)))
    
    success_rate = 0
    if stats.get("total_tasks", 0) > 0:
        success_rate = (stats.get("successful_tasks", 0) / stats["total_tasks"]) * 100
    table.add_row("Success Rate", f"{success_rate:.1f}%")
    
    # Cost and performance
    table.add_row("Total Cost", f"${stats.get('total_cost_usd', 0):.4f}")
    table.add_row("Avg Latency", f"{stats.get('avg_latency_sec', 0):.2f}s")
    
    # Intelligence metrics
    table.add_row("", "")  # Separator
    table.add_row("[bold]Intelligence Metrics[/bold]", "")
    table.add_row("Active Traces", str(stats.get("active_traces", 0)))
    table.add_row("Duplicates Prevented", str(stats.get("duplicates_prevented", 0)))
    table.add_row("Patterns Discovered", str(stats.get("patterns_discovered", 0)))
    table.add_row("Insights Extracted", str(stats.get("insights_extracted", 0)))
    table.add_row("Capabilities Learned", str(stats.get("capabilities_learned", 0)))
    
    console.print(table)


def _display_detailed_stats(stats: dict[str, Any]) -> None:
    """Display detailed statistics.
    
    Args:
        stats: Statistics dictionary
    """
    # Agent statistics
    console.print("[bold]Agent Statistics[/bold]")
    console.print()
    
    agent_table = Table(show_header=True)
    agent_table.add_column("Agent", style="cyan")
    agent_table.add_column("Calls", style="green")
    agent_table.add_column("Tokens", style="green")
    agent_table.add_column("Capabilities", style="yellow")
    
    for agent in stats.get("agent_stats", []):
        agent_table.add_row(
            agent["name"],
            str(agent["total_calls"]),
            f"{agent['total_tokens']:,}",
            ", ".join(agent["capabilities"][:3]) + ("..." if len(agent["capabilities"]) > 3 else ""),
        )
    
    console.print(agent_table)
    console.print()
    
    # Capability evolution tree
    console.print("[bold]Capability Evolution[/bold]")
    console.print()
    
    tree = Tree("🐜 Swarm Capabilities")
    
    for agent in stats.get("agent_stats", []):
        agent_branch = tree.add(f"[cyan]{agent['name']}[/cyan]")
        for cap in agent["capabilities"]:
            agent_branch.add(f"[green]✓[/green] {cap}")
    
    console.print(tree)
    console.print()
    
    # Performance breakdown
    console.print("[bold]Performance Breakdown[/bold]")
    console.print()
    
    perf_table = Table(show_header=True)
    perf_table.add_column("Metric", style="cyan")
    perf_table.add_column("Value", style="green")
    perf_table.add_column("Per Task", style="yellow")
    
    total_tasks = stats.get("total_tasks", 1)
    total_cost = stats.get("total_cost_usd", 0)
    total_tokens = sum(a["total_tokens"] for a in stats.get("agent_stats", []))
    
    perf_table.add_row(
        "Total Cost",
        f"${total_cost:.4f}",
        f"${total_cost / total_tasks:.4f}",
    )
    perf_table.add_row(
        "Total Tokens",
        f"{total_tokens:,}",
        f"{total_tokens // total_tasks:,}",
    )
    perf_table.add_row(
        "Avg Latency",
        f"{stats.get('avg_latency_sec', 0):.2f}s",
        "-",
    )
    
    console.print(perf_table)
