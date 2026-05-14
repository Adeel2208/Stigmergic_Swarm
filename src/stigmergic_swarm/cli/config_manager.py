"""
Configuration Manager — Load, edit, and manage StigmergicSwarm configuration.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any

import click
import yaml
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table

console = Console()


def load_config(config_path: str | None = None) -> dict[str, Any]:
    """Load configuration from file.
    
    Args:
        config_path: Path to config file (optional)
    
    Returns:
        Configuration dictionary
    """
    if config_path:
        path = Path(config_path)
    else:
        path = Path.home() / ".stigmergic_swarm" / "config.yaml"
    
    if not path.exists():
        console.print(f"[yellow]⚠️  Config not found: {path}[/yellow]")
        console.print("Run: [cyan]stigmergic-swarm init[/cyan]")
        return {}
    
    with open(path) as f:
        return yaml.safe_load(f) or {}


def save_config(config: dict[str, Any], config_path: str | None = None) -> None:
    """Save configuration to file.
    
    Args:
        config: Configuration dictionary
        config_path: Path to config file (optional)
    """
    if config_path:
        path = Path(config_path)
    else:
        path = Path.home() / ".stigmergic_swarm" / "config.yaml"
    
    path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(path, "w") as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False)
    
    console.print(f"[green]✅ Configuration saved to: {path}[/green]")


def manage_config(show: bool = False, edit: bool = False, reset: bool = False) -> None:
    """Manage configuration.
    
    Args:
        show: Show current configuration
        edit: Edit configuration in editor
        reset: Reset to defaults
    """
    config_path = Path.home() / ".stigmergic_swarm" / "config.yaml"
    
    if reset:
        _reset_config(config_path)
        return
    
    if edit:
        _edit_config(config_path)
        return
    
    if show:
        _show_config(config_path)
        return
    
    # Default: show config
    _show_config(config_path)


def _show_config(config_path: Path) -> None:
    """Show current configuration.
    
    Args:
        config_path: Path to config file
    """
    if not config_path.exists():
        console.print(f"[yellow]⚠️  Config not found: {config_path}[/yellow]")
        console.print("Run: [cyan]stigmergic-swarm init[/cyan]")
        return
    
    config = load_config(str(config_path))
    
    console.print()
    console.print(Panel.fit(
        f"[bold cyan]Configuration[/bold cyan]\n\n"
        f"Path: [cyan]{config_path}[/cyan]",
        border_style="cyan",
    ))
    console.print()
    
    # Show as YAML with syntax highlighting
    yaml_str = yaml.dump(config, default_flow_style=False, sort_keys=False)
    syntax = Syntax(yaml_str, "yaml", theme="monokai", line_numbers=True)
    console.print(syntax)
    
    # Show summary table
    console.print()
    table = Table(title="Configuration Summary", show_header=True)
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="green")
    
    llm_config = config.get("llm", {})
    table.add_row("LLM Provider", llm_config.get("provider", "not set"))
    table.add_row("LLM Model", llm_config.get("model", "not set"))
    
    swarm_config = config.get("swarm", {})
    table.add_row("Swarm Name", swarm_config.get("name", "not set"))
    table.add_row("Memory Enabled", str(swarm_config.get("enable_memory", False)))
    table.add_row("Exploration Enabled", str(swarm_config.get("enable_exploration", False)))
    table.add_row("Pheromones Enabled", str(swarm_config.get("enable_pheromones", False)))
    
    router_config = config.get("router", {})
    table.add_row("Budget (USD)", f"${router_config.get('budget_usd', 0):.2f}")
    
    console.print(table)
    console.print()


def _edit_config(config_path: Path) -> None:
    """Edit configuration in editor.
    
    Args:
        config_path: Path to config file
    """
    if not config_path.exists():
        console.print(f"[yellow]⚠️  Config not found: {config_path}[/yellow]")
        console.print("Run: [cyan]stigmergic-swarm init[/cyan]")
        return
    
    # Determine editor
    editor = os.environ.get("EDITOR", "nano")
    
    console.print(f"Opening {config_path} in {editor}...")
    
    try:
        subprocess.run([editor, str(config_path)], check=True)
        console.print("[green]✅ Configuration updated[/green]")
    except subprocess.CalledProcessError:
        console.print(f"[red]❌ Failed to open editor: {editor}[/red]")
    except FileNotFoundError:
        console.print(f"[red]❌ Editor not found: {editor}[/red]")
        console.print("Set EDITOR environment variable or edit manually:")
        console.print(f"  [cyan]{config_path}[/cyan]")


def _reset_config(config_path: Path) -> None:
    """Reset configuration to defaults.
    
    Args:
        config_path: Path to config file
    """
    from rich.prompt import Confirm
    
    if config_path.exists():
        confirm = Confirm.ask(
            f"[yellow]⚠️  This will overwrite {config_path}. Continue?[/yellow]",
            default=False,
        )
        if not confirm:
            console.print("Cancelled.")
            return
    
    # Create default config
    default_config = {
        "llm": {
            "provider": "gemini",
            "model": "gemini-2.0-flash-exp",
        },
        "swarm": {
            "name": "MySwarm",
            "enable_memory": True,
            "enable_exploration": True,
            "enable_pheromones": True,
        },
        "blackboard": {
            "eviction_interval_sec": 30,
            "pheromone_half_life_sec": 120,
        },
        "router": {
            "budget_usd": 10.0,
        },
        "paths": {
            "memory": "~/.stigmergic_swarm/memory",
            "logs": "~/.stigmergic_swarm/logs",
            "data": "~/.stigmergic_swarm/data",
        },
    }
    
    save_config(default_config, str(config_path))
    console.print("[green]✅ Configuration reset to defaults[/green]")


def get_llm_provider_from_config(config: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """Extract LLM provider configuration.
    
    Args:
        config: Configuration dictionary
    
    Returns:
        Tuple of (provider_type, provider_config)
    """
    llm_config = config.get("llm", {})
    provider_type = llm_config.get("provider", "gemini")
    
    provider_config = {
        k: v for k, v in llm_config.items() if k != "provider"
    }
    
    return provider_type, provider_config
