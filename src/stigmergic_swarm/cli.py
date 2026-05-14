"""
Command-line interface for StigmergicSwarm.

Usage:
    stigmergic-swarm --help
    stigmergic-swarm demo --repo https://github.com/VRSEN/agency-swarm
    stigmergic-swarm stats --run-id abc123
"""

import argparse
import asyncio
import sys


def main() -> int:
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="StigmergicSwarm - Production-grade multi-agent orchestration",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Demo command
    demo_parser = subparsers.add_parser("demo", help="Run the refactoring swarm demo")
    demo_parser.add_argument("--repo", required=True, help="GitHub repository URL")
    demo_parser.add_argument("--output", default="refactor_proposal.md", help="Output file path")
    
    # Stats command
    stats_parser = subparsers.add_parser("stats", help="Show swarm statistics")
    stats_parser.add_argument("--run-id", help="Specific run ID to analyze")
    
    # Version command
    subparsers.add_parser("version", help="Show version information")
    
    args = parser.parse_args()
    
    if args.command == "demo":
        print(f"🐝 StigmergicSwarm Demo")
        print(f"Repository: {args.repo}")
        print(f"Output: {args.output}")
        print("\nDemo implementation coming soon!")
        print("See README.md for manual usage examples.")
        return 0
    
    elif args.command == "stats":
        print("📊 Swarm Statistics")
        print("Stats implementation coming soon!")
        return 0
    
    elif args.command == "version":
        from . import __version__
        print(f"StigmergicSwarm v{__version__}")
        return 0
    
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
