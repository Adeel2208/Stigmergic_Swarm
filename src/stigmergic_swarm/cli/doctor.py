"""
System Health Check — Verify StigmergicSwarm installation and dependencies.
"""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


def run_health_check() -> None:
    """Run comprehensive system health check."""
    console.print()
    console.print(Panel.fit(
        "[bold cyan]🏥 StigmergicSwarm Health Check[/bold cyan]",
        border_style="cyan",
    ))
    console.print()
    
    checks = [
        ("Python Version", _check_python_version),
        ("Core Dependencies", _check_core_dependencies),
        ("Configuration", _check_configuration),
        ("LLM Providers", _check_llm_providers),
        ("Directory Structure", _check_directories),
        ("Permissions", _check_permissions),
    ]
    
    results = []
    for name, check_func in checks:
        console.print(f"🔍 Checking {name}...")
        status, message = check_func()
        results.append((name, status, message))
    
    console.print()
    _display_health_results(results)
    
    # Overall status
    all_passed = all(status == "✅" for _, status, _ in results)
    
    console.print()
    if all_passed:
        console.print(Panel(
            "[bold green]✅ All checks passed![/bold green]\n\n"
            "Your StigmergicSwarm installation is healthy.",
            border_style="green",
        ))
    else:
        console.print(Panel(
            "[bold yellow]⚠️  Some checks failed[/bold yellow]\n\n"
            "Review the issues above and fix them.",
            border_style="yellow",
        ))


def _check_python_version() -> tuple[str, str]:
    """Check Python version."""
    version = sys.version_info
    
    if version >= (3, 12):
        return "✅", f"Python {version.major}.{version.minor}.{version.micro}"
    elif version >= (3, 10):
        return "⚠️", f"Python {version.major}.{version.minor}.{version.micro} (3.12+ recommended)"
    else:
        return "❌", f"Python {version.major}.{version.minor}.{version.micro} (3.12+ required)"


def _check_core_dependencies() -> tuple[str, str]:
    """Check core dependencies."""
    required = [
        "pydantic",
        "structlog",
        "numpy",
        "scipy",
        "httpx",
        "aiohttp",
        "yaml",
        "rich",
        "click",
    ]
    
    missing = []
    for package in required:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)
    
    if not missing:
        return "✅", f"All {len(required)} core dependencies installed"
    else:
        return "❌", f"Missing: {', '.join(missing)}"


def _check_configuration() -> tuple[str, str]:
    """Check configuration file."""
    config_path = Path.home() / ".stigmergic_swarm" / "config.yaml"
    
    if config_path.exists():
        return "✅", f"Configuration found at {config_path}"
    else:
        return "⚠️", "No configuration found (run: stigmergic-swarm init)"


def _check_llm_providers() -> tuple[str, str]:
    """Check LLM provider availability."""
    providers_status = []
    
    # Check Gemini
    gemini_key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
    if gemini_key:
        try:
            import google.generativeai
            providers_status.append("Gemini ✅")
        except ImportError:
            providers_status.append("Gemini ⚠️ (package not installed)")
    else:
        providers_status.append("Gemini ❌ (no API key)")
    
    # Check Ollama
    try:
        result = subprocess.run(
            ["ollama", "--version"],
            capture_output=True,
            timeout=5,
        )
        if result.returncode == 0:
            providers_status.append("Ollama ✅")
        else:
            providers_status.append("Ollama ❌")
    except (FileNotFoundError, subprocess.TimeoutExpired):
        providers_status.append("Ollama ❌ (not installed)")
    
    if any("✅" in s for s in providers_status):
        return "✅", ", ".join(providers_status)
    else:
        return "❌", ", ".join(providers_status)


def _check_directories() -> tuple[str, str]:
    """Check directory structure."""
    base_dir = Path.home() / ".stigmergic_swarm"
    
    required_dirs = [
        base_dir / "memory",
        base_dir / "logs",
        base_dir / "data",
    ]
    
    missing = [d for d in required_dirs if not d.exists()]
    
    if not missing:
        return "✅", f"All directories exist in {base_dir}"
    else:
        return "⚠️", f"Missing: {', '.join(d.name for d in missing)}"


def _check_permissions() -> tuple[str, str]:
    """Check file permissions."""
    base_dir = Path.home() / ".stigmergic_swarm"
    
    if not base_dir.exists():
        return "⚠️", "Base directory does not exist"
    
    # Check write permissions
    test_file = base_dir / ".health_check_test"
    try:
        test_file.write_text("test")
        test_file.unlink()
        return "✅", "Write permissions OK"
    except Exception as exc:
        return "❌", f"Cannot write to {base_dir}: {exc}"


def _display_health_results(results: list[tuple[str, str, str]]) -> None:
    """Display health check results.
    
    Args:
        results: List of (name, status, message) tuples
    """
    table = Table(title="Health Check Results", show_header=True)
    table.add_column("Check", style="cyan")
    table.add_column("Status", style="bold")
    table.add_column("Details", style="white")
    
    for name, status, message in results:
        # Color status
        if status == "✅":
            status_colored = f"[green]{status}[/green]"
        elif status == "⚠️":
            status_colored = f"[yellow]{status}[/yellow]"
        else:
            status_colored = f"[red]{status}[/red]"
        
        table.add_row(name, status_colored, message)
    
    console.print(table)


def _run_async_check(check_func) -> tuple[str, str]:
    """Run async check function.
    
    Args:
        check_func: Async function to run
    
    Returns:
        Tuple of (status, message)
    """
    try:
        return asyncio.run(check_func())
    except Exception as exc:
        return "❌", f"Check failed: {exc}"
