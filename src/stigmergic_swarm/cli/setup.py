"""
Interactive Setup Wizard — Guide users through StigmergicSwarm configuration.

This module provides an interactive CLI wizard that:
1. Detects available LLM providers
2. Guides API key setup for Gemini
3. Guides Ollama installation and configuration
4. Creates default configuration files
5. Initializes directory structure
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import click
import yaml
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table

from .llm_provider import LLMProviderFactory, LLMProviderType

console = Console()


async def interactive_setup() -> dict[str, Any]:
    """Run interactive setup wizard.
    
    Returns:
        Configuration dictionary
    """
    console.print()
    console.print(Panel.fit(
        "[bold cyan]🐜 StigmergicSwarm Setup Wizard[/bold cyan]\n\n"
        "This wizard will help you configure StigmergicSwarm.\n"
        "You'll choose an LLM provider and set up your environment.",
        border_style="cyan",
    ))
    console.print()
    
    # Step 1: Choose LLM provider
    provider_type, provider_config = await _choose_llm_provider()
    
    # Step 2: Create configuration
    config = _create_default_config(provider_type, provider_config)
    
    # Step 3: Save configuration
    config_path = _save_config(config)
    
    # Step 4: Initialize directory structure
    _initialize_directories()
    
    # Step 5: Show success message
    _show_success_message(provider_type, config_path)
    
    return config


async def _choose_llm_provider() -> tuple[LLMProviderType, dict[str, Any]]:
    """Choose and configure LLM provider.
    
    Returns:
        Tuple of (provider_type, provider_config)
    """
    console.print("[bold]Step 1: Choose LLM Provider[/bold]")
    console.print()
    
    # Auto-detect available providers
    console.print("🔍 Detecting available providers...")
    detected = await LLMProviderFactory.auto_detect()
    
    if detected:
        provider_type, provider = detected
        console.print(f"✅ Detected: [green]{provider_type.value}[/green] ({provider.get_model_name()})")
        
        use_detected = Confirm.ask(f"Use {provider_type.value}?", default=True)
        if use_detected:
            if provider_type == LLMProviderType.GEMINI:
                return provider_type, {"model": provider.get_model_name()}
            else:
                return provider_type, {
                    "model": provider.get_model_name(),
                    "base_url": "http://localhost:11434",
                }
    
    # Manual selection
    console.print()
    console.print("Available providers:")
    console.print("  1. [cyan]Gemini API[/cyan] (cloud-based, requires API key)")
    console.print("  2. [cyan]Ollama[/cyan] (local, free, requires installation)")
    console.print()
    
    choice = Prompt.ask(
        "Choose provider",
        choices=["1", "2"],
        default="1",
    )
    
    if choice == "1":
        return await _setup_gemini()
    else:
        return await _setup_ollama()


async def _setup_gemini() -> tuple[LLMProviderType, dict[str, Any]]:
    """Setup Gemini API provider.
    
    Returns:
        Tuple of (GEMINI, config_dict)
    """
    console.print()
    console.print("[bold]Gemini API Setup[/bold]")
    console.print()
    
    # Check for existing API key
    existing_key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
    if existing_key:
        console.print(f"✅ Found existing API key: {existing_key[:10]}...")
        use_existing = Confirm.ask("Use this key?", default=True)
        if use_existing:
            return LLMProviderType.GEMINI, {"model": "gemini-2.0-flash-exp"}
    
    # Prompt for API key
    console.print("To use Gemini API, you need an API key.")
    console.print("Get one at: [link]https://aistudio.google.com/apikey[/link]")
    console.print()
    
    api_key = Prompt.ask("Enter your Gemini API key", password=True)
    
    if not api_key:
        console.print("[red]❌ API key required[/red]")
        sys.exit(1)
    
    # Validate API key
    console.print("🔍 Validating API key...")
    from .llm_provider import GeminiProvider
    
    provider = GeminiProvider(api_key=api_key)
    is_valid = await provider.check_availability()
    
    if not is_valid:
        console.print("[red]❌ Invalid API key or API unavailable[/red]")
        sys.exit(1)
    
    console.print("[green]✅ API key validated[/green]")
    
    # Save to environment
    _save_env_var("GOOGLE_API_KEY", api_key)
    
    # Choose model
    console.print()
    console.print("Available models:")
    console.print("  1. gemini-2.0-flash-exp (fast, cheap)")
    console.print("  2. gemini-1.5-pro (balanced)")
    console.print("  3. gemini-1.5-flash (fastest)")
    
    model_choice = Prompt.ask("Choose model", choices=["1", "2", "3"], default="1")
    
    model_map = {
        "1": "gemini-2.0-flash-exp",
        "2": "gemini-1.5-pro",
        "3": "gemini-1.5-flash",
    }
    
    model = model_map[model_choice]
    
    return LLMProviderType.GEMINI, {"model": model}


async def _setup_ollama() -> tuple[LLMProviderType, dict[str, Any]]:
    """Setup Ollama provider.
    
    Returns:
        Tuple of (OLLAMA, config_dict)
    """
    console.print()
    console.print("[bold]Ollama Setup[/bold]")
    console.print()
    
    # Check if Ollama is installed
    console.print("🔍 Checking Ollama installation...")
    
    try:
        result = subprocess.run(
            ["ollama", "--version"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        is_installed = result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        is_installed = False
    
    if not is_installed:
        console.print("[yellow]⚠️  Ollama not found[/yellow]")
        console.print()
        console.print("To install Ollama:")
        console.print("  • macOS/Linux: curl -fsSL https://ollama.com/install.sh | sh")
        console.print("  • Windows: Download from https://ollama.com/download")
        console.print()
        
        should_continue = Confirm.ask("Have you installed Ollama?", default=False)
        if not should_continue:
            console.print("[red]❌ Ollama required for local LLM[/red]")
            sys.exit(1)
    else:
        console.print("[green]✅ Ollama installed[/green]")
    
    # Check if Ollama is running
    console.print("🔍 Checking Ollama service...")
    from .llm_provider import OllamaProvider
    
    provider = OllamaProvider()
    is_running = await provider.check_availability()
    
    if not is_running:
        console.print("[yellow]⚠️  Ollama service not running[/yellow]")
        console.print()
        console.print("Start Ollama:")
        console.print("  $ ollama serve")
        console.print()
        
        should_continue = Confirm.ask("Is Ollama running now?", default=False)
        if not should_continue:
            console.print("[red]❌ Ollama service required[/red]")
            sys.exit(1)
        
        # Re-check
        is_running = await provider.check_availability()
        if not is_running:
            console.print("[red]❌ Still cannot connect to Ollama[/red]")
            sys.exit(1)
    
    console.print("[green]✅ Ollama service running[/green]")
    
    # Choose model
    console.print()
    console.print("Available models:")
    console.print("  1. llama3.2 (recommended, 3B params)")
    console.print("  2. llama3.2:1b (fastest, 1B params)")
    console.print("  3. mistral (7B params)")
    console.print("  4. custom (enter model name)")
    
    model_choice = Prompt.ask("Choose model", choices=["1", "2", "3", "4"], default="1")
    
    model_map = {
        "1": "llama3.2",
        "2": "llama3.2:1b",
        "3": "mistral",
    }
    
    if model_choice == "4":
        model = Prompt.ask("Enter model name")
    else:
        model = model_map[model_choice]
    
    # Pull model if needed
    console.print(f"🔍 Checking if {model} is available...")
    
    try:
        result = subprocess.run(
            ["ollama", "list"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        
        if model not in result.stdout:
            console.print(f"📥 Pulling {model}... (this may take a few minutes)")
            subprocess.run(["ollama", "pull", model], check=True)
            console.print(f"[green]✅ {model} ready[/green]")
        else:
            console.print(f"[green]✅ {model} already available[/green]")
    
    except Exception as exc:
        console.print(f"[yellow]⚠️  Could not verify model: {exc}[/yellow]")
    
    return LLMProviderType.OLLAMA, {
        "model": model,
        "base_url": "http://localhost:11434",
    }


def _create_default_config(
    provider_type: LLMProviderType,
    provider_config: dict[str, Any],
) -> dict[str, Any]:
    """Create default configuration.
    
    Args:
        provider_type: LLM provider type
        provider_config: Provider-specific configuration
    
    Returns:
        Complete configuration dictionary
    """
    return {
        "llm": {
            "provider": provider_type.value,
            **provider_config,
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


def _save_config(config: dict[str, Any]) -> Path:
    """Save configuration to file.
    
    Args:
        config: Configuration dictionary
    
    Returns:
        Path to saved config file
    """
    config_dir = Path.home() / ".stigmergic_swarm"
    config_dir.mkdir(parents=True, exist_ok=True)
    
    config_path = config_dir / "config.yaml"
    
    with open(config_path, "w") as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False)
    
    console.print(f"💾 Configuration saved to: [cyan]{config_path}[/cyan]")
    
    return config_path


def _save_env_var(key: str, value: str) -> None:
    """Save environment variable to shell profile.
    
    Args:
        key: Environment variable name
        value: Environment variable value
    """
    # Determine shell profile
    shell = os.environ.get("SHELL", "")
    
    if "zsh" in shell:
        profile = Path.home() / ".zshrc"
    elif "bash" in shell:
        profile = Path.home() / ".bashrc"
    else:
        profile = Path.home() / ".profile"
    
    # Check if already exists
    if profile.exists():
        content = profile.read_text()
        if f"export {key}=" in content:
            console.print(f"ℹ️  {key} already in {profile.name}")
            return
    
    # Append to profile
    with open(profile, "a") as f:
        f.write(f"\n# StigmergicSwarm\nexport {key}={value}\n")
    
    console.print(f"💾 Added {key} to {profile.name}")
    console.print(f"   Run: [cyan]source {profile}[/cyan]")


def _initialize_directories() -> None:
    """Initialize directory structure."""
    base_dir = Path.home() / ".stigmergic_swarm"
    
    dirs = [
        base_dir / "memory",
        base_dir / "logs",
        base_dir / "data",
        base_dir / "agents",
    ]
    
    for dir_path in dirs:
        dir_path.mkdir(parents=True, exist_ok=True)
    
    console.print(f"📁 Initialized directories in: [cyan]{base_dir}[/cyan]")


def _show_success_message(provider_type: LLMProviderType, config_path: Path) -> None:
    """Show success message with next steps.
    
    Args:
        provider_type: LLM provider type
        config_path: Path to config file
    """
    console.print()
    console.print(Panel.fit(
        "[bold green]✅ Setup Complete![/bold green]\n\n"
        f"Provider: [cyan]{provider_type.value}[/cyan]\n"
        f"Config: [cyan]{config_path}[/cyan]",
        border_style="green",
    ))
    console.print()
    
    console.print("[bold]Next Steps:[/bold]")
    console.print("  1. Run a demo:")
    console.print("     [cyan]$ stigmergic-swarm demo[/cyan]")
    console.print()
    console.print("  2. Execute a task:")
    console.print("     [cyan]$ stigmergic-swarm run --task 'Analyze security vulnerabilities'[/cyan]")
    console.print()
    console.print("  3. View examples:")
    console.print("     [cyan]$ stigmergic-swarm examples[/cyan]")
    console.print()
    console.print("  4. Check system health:")
    console.print("     [cyan]$ stigmergic-swarm doctor[/cyan]")
    console.print()
