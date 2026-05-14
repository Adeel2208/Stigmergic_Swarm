"""
Tests for SwarmKnowledgeGraph — Temporal entity-relationship graph.

Tests:
- Entity creation and retrieval
- Triple creation with temporal validity
- Temporal queries (as_of filtering)
- Fact invalidation
- Timeline queries
- Relationship queries
- Statistics
"""

import os
import tempfile
from datetime import datetime

import pytest

from stigmergic_swarm.memory import SwarmKnowledgeGraph


@pytest.fixture
def kg():
    """Create a temporary knowledge graph for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test_kg.sqlite3")
        kg = SwarmKnowledgeGraph(db_path=db_path)
        yield kg
        kg.close()


def test_kg_initialization(kg):
    """Test knowledge graph initializes correctly."""
    assert kg is not None
    assert os.path.exists(kg.db_path)
    
    stats = kg.stats()
    assert stats["entities"] == 0
    assert stats["triples"] == 0


def test_add_entity(kg):
    """Test adding entities."""
    # Add agent entity
    eid = kg.add_entity("SecurityAnalyst", entity_type="agent", properties={"model": "gemini-2.0-flash"})
    assert eid == "securityanalyst"
    
    # Retrieve entity
    entity = kg.get_entity("SecurityAnalyst")
    assert entity is not None
    assert entity["name"] == "SecurityAnalyst"
    assert entity["type"] == "agent"
    assert entity["properties"]["model"] == "gemini-2.0-flash"
    
    # Add vulnerability entity
    kg.add_entity("SQL Injection", entity_type="vulnerability")
    entity = kg.get_entity("SQL Injection")
    assert entity["type"] == "vulnerability"


def test_add_triple(kg):
    """Test adding relationship triples."""
    # Add entities
    kg.add_entity("SecurityAnalyst", entity_type="agent")
    kg.add_entity("SQL Injection", entity_type="vulnerability")
    
    # Add triple
    triple_id = kg.add_triple(
        "SecurityAnalyst",
        "found_vulnerability",
        "SQL Injection",
        valid_from="2026-05-14T10:30:00Z",
        confidence=0.95,
    )
    
    assert triple_id is not None
    assert triple_id.startswith("t_securityanalyst_found_vulnerability")
    
    # Query the triple
    facts = kg.query_entity("SecurityAnalyst")
    assert len(facts) == 1
    assert facts[0]["predicate"] == "found_vulnerability"
    assert facts[0]["object"] == "SQL Injection"
    assert facts[0]["confidence"] == 0.95
    assert facts[0]["current"] is True


def test_temporal_queries(kg):
    """Test temporal filtering with as_of parameter."""
    # Add entities
    kg.add_entity("SQL Injection", entity_type="vulnerability")
    kg.add_entity("Auth Module", entity_type="component")
    
    # Add triple valid from May 14 to May 15
    kg.add_triple(
        "SQL Injection",
        "located_in",
        "Auth Module",
        valid_from="2026-05-14",
        valid_to="2026-05-15",
    )
    
    # Query on May 14 (should find it)
    facts = kg.query_entity("SQL Injection", as_of="2026-05-14")
    assert len(facts) == 1
    assert facts[0]["object"] == "Auth Module"
    
    # Query on May 15 (should still find it - end of day)
    facts = kg.query_entity("SQL Injection", as_of="2026-05-15")
    assert len(facts) == 1
    
    # Query on May 16 (should not find it)
    facts = kg.query_entity("SQL Injection", as_of="2026-05-16")
    assert len(facts) == 0


def test_invalidate_fact(kg):
    """Test invalidating facts (setting valid_to)."""
    # Add entities and triple
    kg.add_entity("SQL Injection", entity_type="vulnerability")
    kg.add_entity("Auth Module", entity_type="component")
    
    kg.add_triple(
        "SQL Injection",
        "located_in",
        "Auth Module",
        valid_from="2026-05-14",
    )
    
    # Verify it's current
    facts = kg.query_entity("SQL Injection")
    assert len(facts) == 1
    assert facts[0]["current"] is True
    
    # Invalidate it
    count = kg.invalidate("SQL Injection", "located_in", "Auth Module", ended="2026-05-15")
    assert count == 1
    
    # Verify it's no longer current
    facts = kg.query_entity("SQL Injection")
    assert len(facts) == 1
    assert facts[0]["current"] is False
    assert facts[0]["valid_to"] == "2026-05-15"


def test_query_relationship(kg):
    """Test querying by relationship type."""
    # Add multiple agents and vulnerabilities
    kg.add_entity("SecurityAnalyst", entity_type="agent")
    kg.add_entity("CodeAnalyzer", entity_type="agent")
    kg.add_entity("SQL Injection", entity_type="vulnerability")
    kg.add_entity("XSS", entity_type="vulnerability")
    
    kg.add_triple("SecurityAnalyst", "found_vulnerability", "SQL Injection")
    kg.add_triple("CodeAnalyzer", "found_vulnerability", "XSS")
    
    # Query all found_vulnerability relationships
    vulns = kg.query_relationship("found_vulnerability")
    assert len(vulns) == 2
    
    vuln_objects = {v["object"] for v in vulns}
    assert "SQL Injection" in vuln_objects
    assert "XSS" in vuln_objects


def test_timeline(kg):
    """Test timeline queries (chronological order)."""
    # Add entities
    kg.add_entity("SecurityAnalyst", entity_type="agent")
    kg.add_entity("SQL Injection", entity_type="vulnerability")
    kg.add_entity("Auth Module", entity_type="component")
    
    # Add triples with different timestamps
    kg.add_triple(
        "SecurityAnalyst",
        "found_vulnerability",
        "SQL Injection",
        valid_from="2026-05-14T10:00:00Z",
    )
    
    kg.add_triple(
        "SQL Injection",
        "located_in",
        "Auth Module",
        valid_from="2026-05-14T10:30:00Z",
    )
    
    kg.add_triple(
        "SQL Injection",
        "fixed",
        "Auth Module",
        valid_from="2026-05-15T14:00:00Z",
    )
    
    # Get timeline for SQL Injection
    timeline = kg.timeline("SQL Injection")
    assert len(timeline) == 3
    
    # Verify chronological order
    assert timeline[0]["predicate"] == "found_vulnerability"
    assert timeline[1]["predicate"] == "located_in"
    assert timeline[2]["predicate"] == "fixed"


def test_collaboration_tracking(kg):
    """Test tracking agent collaborations."""
    # Add agents
    kg.add_entity("Agent1", entity_type="agent")
    kg.add_entity("Agent2", entity_type="agent")
    kg.add_entity("Agent3", entity_type="agent")
    
    # Add collaboration relationships
    kg.add_triple("Agent1", "collaborated_with", "Agent2", valid_from="2026-05-14")
    kg.add_triple("Agent1", "collaborated_with", "Agent3", valid_from="2026-05-14")
    
    # Query Agent1's collaborations
    facts = kg.query_entity("Agent1", direction="outgoing")
    assert len(facts) == 2
    
    collaborators = {f["object"] for f in facts}
    assert "Agent2" in collaborators
    assert "Agent3" in collaborators


def test_task_success_tracking(kg):
    """Test tracking task successes and failures."""
    # Add agent and tasks
    kg.add_entity("SecurityAnalyst", entity_type="agent")
    kg.add_entity("Security Audit", entity_type="task")
    kg.add_entity("Code Review", entity_type="task")
    
    # Add success and failure
    kg.add_triple("SecurityAnalyst", "succeeded_at", "Security Audit", confidence=0.95)
    kg.add_triple("SecurityAnalyst", "failed_at", "Code Review", confidence=0.3)
    
    # Query agent's task history
    facts = kg.query_entity("SecurityAnalyst")
    assert len(facts) == 2
    
    successes = [f for f in facts if f["predicate"] == "succeeded_at"]
    failures = [f for f in facts if f["predicate"] == "failed_at"]
    
    assert len(successes) == 1
    assert len(failures) == 1
    assert successes[0]["confidence"] == 0.95


def test_pattern_usage_tracking(kg):
    """Test tracking pattern usage."""
    # Add agent and pattern
    kg.add_entity("SecurityAnalyst", entity_type="agent")
    kg.add_entity("Security Audit Pattern", entity_type="pattern")
    
    # Track pattern usage
    kg.add_triple(
        "SecurityAnalyst",
        "uses_pattern",
        "Security Audit Pattern",
        valid_from="2026-05-14",
        metadata={"usage_count": 5, "success_rate": 0.9},
    )
    
    # Query pattern usage
    facts = kg.query_entity("SecurityAnalyst")
    assert len(facts) == 1
    assert facts[0]["predicate"] == "uses_pattern"
    assert facts[0]["metadata"]["usage_count"] == 5
    assert facts[0]["metadata"]["success_rate"] == 0.9


def test_list_entities(kg):
    """Test listing entities by type."""
    # Add various entities
    kg.add_entity("Agent1", entity_type="agent")
    kg.add_entity("Agent2", entity_type="agent")
    kg.add_entity("Task1", entity_type="task")
    kg.add_entity("Vuln1", entity_type="vulnerability")
    
    # List all agents
    agents = kg.list_entities(entity_type="agent")
    assert len(agents) == 2
    
    # List all entities
    all_entities = kg.list_entities()
    assert len(all_entities) == 4


def test_stats(kg):
    """Test knowledge graph statistics."""
    # Add some data
    kg.add_entity("Agent1", entity_type="agent")
    kg.add_entity("Agent2", entity_type="agent")
    kg.add_entity("Task1", entity_type="task")
    
    kg.add_triple("Agent1", "collaborated_with", "Agent2")
    kg.add_triple("Agent1", "succeeded_at", "Task1")
    
    # Get stats
    stats = kg.stats()
    assert stats["entities"] == 3
    assert stats["triples"] == 2
    assert stats["current_facts"] == 2
    assert stats["expired_facts"] == 0
    assert "collaborated_with" in stats["relationship_types"]
    assert "succeeded_at" in stats["relationship_types"]
    
    # Check entity type counts
    entity_types = {et["type"]: et["count"] for et in stats["entity_types"]}
    assert entity_types["agent"] == 2
    assert entity_types["task"] == 1


def test_context_manager(kg):
    """Test using knowledge graph as context manager."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test_context.sqlite3")
        
        with SwarmKnowledgeGraph(db_path=db_path) as kg:
            kg.add_entity("TestAgent", entity_type="agent")
            entity = kg.get_entity("TestAgent")
            assert entity is not None
        
        # Connection should be closed after context


def test_inverted_interval_rejection(kg):
    """Test that inverted intervals are rejected."""
    kg.add_entity("Agent1", entity_type="agent")
    kg.add_entity("Task1", entity_type="task")
    
    # Try to add triple with valid_to before valid_from
    with pytest.raises(ValueError, match="inverted interval"):
        kg.add_triple(
            "Agent1",
            "succeeded_at",
            "Task1",
            valid_from="2026-05-15",
            valid_to="2026-05-14",  # Before valid_from!
        )


def test_clear(kg):
    """Test clearing all data."""
    # Add some data
    kg.add_entity("Agent1", entity_type="agent")
    kg.add_triple("Agent1", "test", "Agent1")
    
    stats = kg.stats()
    assert stats["entities"] > 0
    assert stats["triples"] > 0
    
    # Clear
    kg.clear()
    
    stats = kg.stats()
    assert stats["entities"] == 0
    assert stats["triples"] == 0


def test_provenance_tracking(kg):
    """Test tracking provenance (source traces and tasks)."""
    from uuid import uuid4
    
    # Add entities
    kg.add_entity("Agent1", entity_type="agent")
    kg.add_entity("Task1", entity_type="task")
    
    # Add triple with provenance
    trace_id = uuid4()
    task_id = uuid4()
    
    kg.add_triple(
        "Agent1",
        "succeeded_at",
        "Task1",
        source_trace_id=trace_id,
        source_task_id=task_id,
    )
    
    # Query and verify provenance
    facts = kg.query_entity("Agent1")
    assert len(facts) == 1
    assert facts[0]["source_trace_id"] == str(trace_id)
    assert facts[0]["source_task_id"] == str(task_id)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
