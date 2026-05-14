"""
Basic CLI test — Verify CLI commands work.

Run this to test the CLI without full installation:
    python test_cli_basic.py
"""

import subprocess
import sys
from pathlib import Path


def test_cli_import():
    """Test that CLI modules can be imported."""
    print("Testing CLI imports...")
    
    try:
        from stigmergic_swarm.cli import main
        from stigmergic_swarm.cli import llm_provider
        from stigmergic_swarm.cli import setup
        from stigmergic_swarm.cli import config_manager
        from stigmergic_swarm.cli import runner
        from stigmergic_swarm.cli import demo
        from stigmergic_swarm.cli import doctor
        from stigmergic_swarm.cli import stats_viewer
        from stigmergic_swarm.cli import agent_creator
        print("✅ All CLI modules imported successfully")
        return True
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        return False


def test_cli_help():
    """Test that CLI help works."""
    print("\nTesting CLI help...")
    
    try:
        result = subprocess.run(
            [sys.executable, "-m", "stigmergic_swarm.cli.main", "--help"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        
        if result.returncode == 0 and "StigmergicSwarm" in result.stdout:
            print("✅ CLI help works")
            print(f"\nOutput:\n{result.stdout[:500]}...")
            return True
        else:
            print(f"❌ CLI help failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ CLI help error: {e}")
        return False


def test_version():
    """Test version import."""
    print("\nTesting version...")
    
    try:
        from stigmergic_swarm.version import __version__
        print(f"✅ Version: {__version__}")
        return True
    except ImportError as e:
        print(f"❌ Version import failed: {e}")
        return False


def test_llm_provider_factory():
    """Test LLM provider factory."""
    print("\nTesting LLM provider factory...")
    
    try:
        from stigmergic_swarm.cli.llm_provider import (
            LLMProviderFactory,
            LLMProviderType,
        )
        
        # Test Gemini provider creation (without API key)
        try:
            provider = LLMProviderFactory.create(
                LLMProviderType.GEMINI,
                api_key="test-key",
                model="gemini-2.0-flash-exp",
            )
            print(f"✅ Gemini provider created: {provider.get_model_name()}")
        except Exception as e:
            print(f"⚠️  Gemini provider creation: {e}")
        
        # Test Ollama provider creation
        try:
            provider = LLMProviderFactory.create(
                LLMProviderType.OLLAMA,
                model="llama3.2",
            )
            print(f"✅ Ollama provider created: {provider.get_model_name()}")
        except Exception as e:
            print(f"⚠️  Ollama provider creation: {e}")
        
        return True
    except Exception as e:
        print(f"❌ LLM provider factory test failed: {e}")
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("StigmergicSwarm CLI Basic Tests")
    print("=" * 60)
    
    tests = [
        test_cli_import,
        test_version,
        test_llm_provider_factory,
        test_cli_help,
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"❌ Test failed with exception: {e}")
            results.append(False)
    
    print("\n" + "=" * 60)
    print(f"Results: {sum(results)}/{len(results)} tests passed")
    print("=" * 60)
    
    if all(results):
        print("\n✅ All tests passed!")
        print("\nNext steps:")
        print("  1. Install: pip install -e .")
        print("  2. Run: stigmergic-swarm --help")
        print("  3. Initialize: stigmergic-swarm init")
        return 0
    else:
        print("\n❌ Some tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
