"""
StigmergicSwarm CLI — Main command-line interface.

Usage:
    stigmergic-swarm init          # Interactive setup
    stigmergic-swarm run           # Run a swarm
    stigmergic-swarm config        # Configure settings
    stigmergic-swarm stats         # View statistics
    stigmergic-swarm demo          # Run demo
"""

import asyncio
import os
import sys
from pathlib import Path
from typing import Any

import click

from ..version import __version__


@click.group()
@click.version_option(version=__version__)
def cli():
    """🐜 StigmergicSwarm — Decentralized Multi-Agent AI Framework
    
    A production-ready framework for building intelligent agent swarms
    that learn, evolve, and coordinate through stigmergic principles.
    """
    pass


@cli.command()
def init():
    """🚀 Initialize StigmergicSwarm with interactive setup."""
    from .setup import interactive_setup
    
    click.echo("🐜 Welcome to StigmergicSwarm!")
    click.echo("=" * 60)
    click.echo()
    
    asyncio.run(interactive_setup())


@cli.command()
@click.option('--config', '-c', type=click.Path(exists=True), help='Path to config file')
@click.option('--task', '-t', help='Task description to execute')
@click.option('--agents', '-a', type=int, default=3, help='Number of agents')
@click.option('--interactive', '-i', is_flag=True, help='Interactive mode')
def run(config, task, agents, interactive):
    """▶️  Run a swarm with the specified configuration."""
    from .runner import run_swarm
    
    asyncio.run(run_swarm(
        config_path=config,
        task=task,
        num_agents=agents,
        interactive=interactive,
    ))


@cli.command()
@click.option('--show', '-s', is_flag=True, help='Show current configuration')
@click.option('--edit', '-e', is_flag=True, help='Edit configuration')
@click.option('--reset', '-r', is_flag=True, help='Reset to defaults')
def config(show, edit, reset):
    """⚙️  Manage StigmergicSwarm configuration."""
    from .config_manager import manage_config
    
    manage_config(show=show, edit=edit, reset=reset)


@cli.command()
@click.option('--swarm', '-s', help='Swarm name')
@click.option('--detailed', '-d', is_flag=True, help='Show detailed statistics')
def stats(swarm, detailed):
    """📊 View swarm statistics and performance metrics."""
    from .stats_viewer import view_stats
    
    view_stats(swarm_name=swarm, detailed=detailed)


@cli.command()
@click.option('--scenario', '-s', type=click.Choice(['basic', 'security', 'research']), 
              default='basic', help='Demo scenario')
def demo(scenario):
    """🎮 Run an interactive demo."""
    from .demo import run_demo
    
    asyncio.run(run_demo(scenario=scenario))


@cli.command()
def doctor():
    """🏥 Check system health and dependencies."""
    from .doctor import run_health_check
    
    run_health_check()


@cli.command()
@click.argument('agent_name')
@click.option('--capabilities', '-c', multiple=True, help='Agent capabilities')
@click.option('--model', '-m', default='gemini-2.0-flash', help='LLM model')
def create_agent(agent_name, capabilities, model):
    """👤 Create a new agent template."""
    from .agent_creator import create_agent_template
    
    create_agent_template(
        name=agent_name,
        capabilities=list(capabilities) if capabilities else ['general'],
        model=model,
    )


@cli.command()
def examples():
    """📚 Show usage examples."""
    click.echo("🐜 StigmergicSwarm Examples")
    click.echo("=" * 60)
    click.echo()
    
    examples_text = """
1. Initialize and setup:
   $ stigmergic-swarm init

2. Run a simple task:
   $ stigmergic-swarm run --task "Analyze security vulnerabilities"

3. Run with custom config:
   $ stigmergic-swarm run --config my_config.yaml

4. Interactive mode:
   $ stigmergic-swarm run --interactive

5. View statistics:
   $ stigmergic-swarm stats --detailed

6. Run demo:
   $ stigmergic-swarm demo --scenario security

7. Check system health:
   $ stigmergic-swarm doctor

8. Create custom agent:
   $ stigmergic-swarm create-agent SecurityExpert -c security_analysis -c code_review

For more information, visit:
https://github.com/yourusername/stigmergic-swarm
    """
    
    click.echo(examples_text)


if __name__ == '__main__':
    cli()


def main():
    """Entry point for console script."""
    cli()
