"""
Standalone test for Knowledge Compounding — No dependencies required

Tests the intelligence of the knowledge compounding system.
"""

import sys
import time
from pathlib import Path

# Direct import to avoid package dependencies
sys.path.insert(0, str(Path(__file__).parent / "src" / "stigmergic_swarm" / "memory"))

# Mock structlog if not available
try:
    import structlog
except ImportError:
    class MockLogger:
        def info(self, *args, **kwargs): pass
        def debug(self, *args, **kwargs): pass
        def error(self, *args, **kwargs): pass
        def warning(self, *args, **kwargs): pass
    
    class MockStructlog:
        def get_logger(self, *args, **kwargs):
            return MockLogger()
    
    sys.modules['structlog'] = MockStructlog()
    import structlog

from knowledge_compounding import KnowledgeCompounding


def test_pattern_discovery():
    """Test pattern discovery intelligence."""
    print("\n" + "=" * 80)
    print("TEST 1: Pattern Discovery Intelligence")
    print("=" * 80)
    
    kc = KnowledgeCompounding()
    
    # Simulate collaboration pattern
    for i in range(5):
        kc.learn_from_task(
            task_id=f"task_{i}",
            description=f"Security analysis task {i}",
            agents=["SecurityAnalyst", "TestWriter"],
            outcome={"result": "success"},
            success=True,
            duration=25.0,
        )
    
    print(f"\n✅ After 5 collaborative tasks:")
    print(f"   Patterns discovered: {len(kc.patterns)}")
    
    if kc.patterns:
        for pattern in kc.patterns.values():
            print(f"\n   📌 {pattern.name}")
            print(f"      Success Rate: {pattern.success_rate:.1%}")
            print(f"      Confidence: {pattern.confidence:.1%}")
            print(f"      Usage Count: {pattern.usage_count}")
    
    return len(kc.patterns) > 0


def test_insight_extraction():
    """Test insight extraction intelligence."""
    print("\n" + "=" * 80)
    print("TEST 2: Insight Extraction Intelligence")
    print("=" * 80)
    
    kc = KnowledgeCompounding()
    
    # Fast tasks succeed
    for i in range(6):
        kc.learn_from_task(
            task_id=f"fast_{i}",
            description=f"Quick security check {i}",
            agents=["SecurityAnalyst"],
            outcome={"result": "success"},
            success=True,
            duration=20.0,
        )
    
    # Slow tasks struggle
    for i in range(3):
        kc.learn_from_task(
            task_id=f"slow_{i}",
            description=f"Complex refactoring {i}",
            agents=["SecurityAnalyst"],
            outcome={"error": "insufficient context"},
            success=False,
            duration=120.0,
        )
    
    print(f"\n✅ After 6 fast successes and 3 slow failures:")
    print(f"   Insights extracted: {len(kc.insights)}")
    
    if kc.insights:
        for insight in kc.insights.values():
            icon = "✅" if insight.insight_type == "success_factor" else "❌"
            print(f"\n   {icon} {insight.insight_type.replace('_', ' ').title()}")
            print(f"      {insight.content}")
            print(f"      Confidence: {insight.confidence:.1%}")
            print(f"      Impact: {insight.impact_score:.1%}")
    
    return len(kc.insights) > 0


def test_capability_identification():
    """Test capability identification intelligence."""
    print("\n" + "=" * 80)
    print("TEST 3: Capability Identification Intelligence")
    print("=" * 80)
    
    kc = KnowledgeCompounding()
    
    # SecurityAnalyst excels at security
    for i in range(4):
        kc.learn_from_task(
            task_id=f"sec_{i}",
            description=f"Security audit of module {i}",
            agents=["SecurityAnalyst"],
            outcome={"vulnerabilities": 2},
            success=True,
            duration=30.0,
        )
    
    # TestWriter excels at testing
    for i in range(4):
        kc.learn_from_task(
            task_id=f"test_{i}",
            description=f"Write test suite for component {i}",
            agents=["TestWriter"],
            outcome={"tests": 15},
            success=True,
            duration=28.0,
        )
    
    print(f"\n✅ After 4 security tasks and 4 testing tasks:")
    
    total_caps = sum(len(caps) for caps in kc.capabilities.values())
    print(f"   Capabilities discovered: {total_caps}")
    
    for agent_name, capabilities in kc.capabilities.items():
        print(f"\n   👤 {agent_name}")
        for cap_name, cap in capabilities.items():
            print(f"      • {cap.capability_name}")
            print(f"        Success Rate: {cap.success_rate:.1%}")
            print(f"        Usage Count: {cap.usage_count}")
    
    return total_caps > 0


def test_recommendations():
    """Test recommendation intelligence."""
    print("\n" + "=" * 80)
    print("TEST 4: Recommendation Intelligence")
    print("=" * 80)
    
    kc = KnowledgeCompounding()
    
    # Build knowledge base
    tasks = [
        ("Security audit of authentication", ["SecurityAnalyst"], True, 25.0),
        ("Security audit of API", ["SecurityAnalyst"], True, 28.0),
        ("Security audit of database", ["SecurityAnalyst"], True, 22.0),
        ("Write unit tests", ["TestWriter"], True, 30.0),
        ("Write integration tests", ["TestWriter"], True, 32.0),
        ("Security testing", ["SecurityAnalyst", "TestWriter"], True, 20.0),
    ]
    
    for i, (desc, agents, success, duration) in enumerate(tasks):
        kc.learn_from_task(
            task_id=f"task_{i}",
            description=desc,
            agents=agents,
            outcome={"result": "success"},
            success=success,
            duration=duration,
        )
    
    # Test recommendations
    test_cases = [
        "Perform security audit on payment module",
        "Write comprehensive test suite",
        "Security testing with automation",
    ]
    
    available_agents = ["SecurityAnalyst", "TestWriter", "CodeReviewer"]
    
    print(f"\n✅ Testing recommendations after learning from {len(tasks)} tasks:\n")
    
    all_have_recommendations = True
    
    for test_task in test_cases:
        print(f"   📋 Task: {test_task}")
        recommendations = kc.get_recommendations(test_task, available_agents)
        
        if recommendations["recommended_agents"]:
            print(f"      ✅ Recommended: {', '.join(recommendations['recommended_agents'])}")
            print(f"      Confidence: {recommendations['confidence']:.1%}")
        else:
            print(f"      ⚠️  No recommendations")
            all_have_recommendations = False
        
        if recommendations["reasoning"]:
            print(f"      💭 Reasoning: {recommendations['reasoning'][0]}")
        
        print()
    
    return all_have_recommendations


def test_cross_domain_transfer():
    """Test cross-domain transfer learning."""
    print("\n" + "=" * 80)
    print("TEST 5: Cross-Domain Transfer Learning")
    print("=" * 80)
    
    kc = KnowledgeCompounding()
    
    # Build knowledge in security domain
    for i in range(3):
        kc.learn_from_task(
            task_id=f"sec_{i}",
            description="Analyze authentication security vulnerabilities",
            agents=["SecurityAnalyst"],
            outcome={"result": "success"},
            success=True,
            duration=25.0,
        )
    
    # Test recommendation for similar but different task
    test_task = "Analyze payment security issues"
    available_agents = ["SecurityAnalyst", "TestWriter", "DatabaseExpert"]
    
    recommendations = kc.get_recommendations(test_task, available_agents)
    
    print(f"\n✅ After learning 'authentication security':")
    print(f"   Testing recommendation for: '{test_task}'")
    
    if recommendations["recommended_agents"]:
        print(f"\n   ✅ Cross-domain transfer SUCCESSFUL!")
        print(f"      Recommended: {', '.join(recommendations['recommended_agents'])}")
        print(f"      Confidence: {recommendations['confidence']:.1%}")
        
        if recommendations["reasoning"]:
            print(f"      💭 Reasoning:")
            for reason in recommendations["reasoning"]:
                print(f"         • {reason}")
        
        return True
    else:
        print(f"\n   ❌ Cross-domain transfer FAILED")
        return False


def test_adaptive_learning():
    """Test adaptive learning (exponential moving average)."""
    print("\n" + "=" * 80)
    print("TEST 6: Adaptive Learning Intelligence")
    print("=" * 80)
    
    kc = KnowledgeCompounding()
    
    # Create initial pattern
    for i in range(3):
        kc.learn_from_task(
            task_id=f"init_{i}",
            description="Security analysis",
            agents=["SecurityAnalyst", "TestWriter"],
            outcome={"result": "success"},
            success=True,
            duration=25.0,
        )
    
    initial_success_rate = None
    if kc.patterns:
        pattern = list(kc.patterns.values())[0]
        initial_success_rate = pattern.success_rate
        print(f"\n✅ Initial pattern success rate: {initial_success_rate:.1%}")
    
    # Add failure
    kc.learn_from_task(
        task_id="failure_1",
        description="Security analysis",
        agents=["SecurityAnalyst", "TestWriter"],
        outcome={"error": "failed"},
        success=False,
        duration=90.0,
    )
    
    if kc.patterns:
        pattern = list(kc.patterns.values())[0]
        updated_success_rate = pattern.success_rate
        print(f"   After 1 failure: {updated_success_rate:.1%}")
        
        if updated_success_rate < initial_success_rate:
            print(f"\n   ✅ Adaptive learning WORKING!")
            print(f"      Success rate decreased from {initial_success_rate:.1%} to {updated_success_rate:.1%}")
            return True
        else:
            print(f"\n   ❌ Adaptive learning NOT working")
            return False
    
    return False


def run_all_tests():
    """Run all intelligence tests."""
    print("\n" + "=" * 80)
    print("🧠 KNOWLEDGE COMPOUNDING INTELLIGENCE TESTS")
    print("=" * 80)
    
    tests = [
        ("Pattern Discovery", test_pattern_discovery),
        ("Insight Extraction", test_insight_extraction),
        ("Capability Identification", test_capability_identification),
        ("Recommendations", test_recommendations),
        ("Cross-Domain Transfer", test_cross_domain_transfer),
        ("Adaptive Learning", test_adaptive_learning),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n❌ Test '{test_name}' failed with error: {e}")
            import traceback
            traceback.print_exc()
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 80)
    print("📊 TEST SUMMARY")
    print("=" * 80)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        icon = "✅" if result else "❌"
        print(f"{icon} {test_name}")
    
    print(f"\n{'=' * 80}")
    print(f"PASSED: {passed}/{total} ({passed/total*100:.0f}%)")
    print(f"{'=' * 80}")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED! Knowledge compounding is SMART ENOUGH! 🚀")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Needs improvement.")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
