"""
Knowledge Graph — Temporal Entity-Relationship Graph for StigmergicSwarm

Tracks:
- Entities: agents, tasks, patterns, capabilities, vulnerabilities
- Relationships: created_by, succeeded_at, failed_at, collaborated_with, found_vulnerability
- Temporal validity: valid_from, valid_to (when facts are true)
- Provenance: source traces, confidence scores

Storage: SQLite (local, no dependencies, no subscriptions)
Query: entity-first traversal with time filtering

Inspired by MemPalace's knowledge_graph.py and Zep's temporal knowledge graphs.
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import threading
from datetime import date, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

import structlog

logger = structlog.get_logger(__name__)

DEFAULT_KG_PATH = os.path.expanduser("~/.stigmergic_swarm/knowledge_graph.sqlite3")


def _sanitize_iso_temporal(value: str | None, field_name: str = "temporal") -> str | None:
    """Sanitize and validate ISO temporal values (dates or datetimes).
    
    Accepts:
    - ISO dates: "2026-05-14"
    - ISO datetimes: "2026-05-14T10:30:00Z"
    - None
    
    Returns canonical form or None.
    """
    if value is None:
        return None
    
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string or None, got {type(value)}")
    
    value = value.strip()
    
    # Date-only format: YYYY-MM-DD
    if len(value) == 10 and value[4] == "-" and value[7] == "-":
        try:
            datetime.strptime(value, "%Y-%m-%d")
            return value
        except ValueError as exc:
            raise ValueError(f"{field_name}={value!r} is not a valid ISO date") from exc
    
    # Datetime format: YYYY-MM-DDTHH:MM:SSZ
    if "T" in value:
        try:
            # Accept with or without Z suffix
            if value.endswith("Z"):
                datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
            else:
                datetime.strptime(value, "%Y-%m-%dT%H:%M:%S")
                value = value + "Z"  # Normalize to include Z
            return value
        except ValueError as exc:
            raise ValueError(f"{field_name}={value!r} is not a valid ISO datetime") from exc
    
    raise ValueError(f"{field_name}={value!r} must be ISO date (YYYY-MM-DD) or datetime (YYYY-MM-DDTHH:MM:SSZ)")


def _is_date_only_temporal(value: str) -> bool:
    """Check if a temporal value is date-only (not datetime)."""
    return isinstance(value, str) and len(value) == 10 and value[4] == "-" and value[7] == "-"


def _temporal_start_key(value: str | None) -> str | None:
    """Return comparable instant for valid_from/as_of value.
    
    Date-only values are normalized to start of day (00:00:00Z).
    """
    if value is None:
        return None
    
    if _is_date_only_temporal(value):
        return f"{value}T00:00:00Z"
    
    return value


def _temporal_end_key(value: str | None) -> str | None:
    """Return comparable instant for valid_to value.
    
    Date-only values are normalized to end of day (23:59:59Z).
    """
    if value is None:
        return None
    
    if _is_date_only_temporal(value):
        return f"{value}T23:59:59Z"
    
    return value


def _sql_temporal_start_expr(column: str) -> str:
    """SQLite expression for comparing valid_from-style temporal values."""
    return (
        f"CASE WHEN length({column}) = 10 "
        f"AND substr({column}, 5, 1) = '-' "
        f"AND substr({column}, 8, 1) = '-' "
        f"THEN {column} || 'T00:00:00Z' ELSE {column} END"
    )


def _sql_temporal_end_expr(column: str) -> str:
    """SQLite expression for comparing valid_to-style temporal values."""
    return (
        f"CASE WHEN length({column}) = 10 "
        f"AND substr({column}, 5, 1) = '-' "
        f"AND substr({column}, 8, 1) = '-' "
        f"THEN {column} || 'T23:59:59Z' ELSE {column} END"
    )


def _temporal_filter_sql(as_of: str) -> tuple[str, list[str]]:
    """Return SQL and parameters for an as-of temporal filter."""
    as_of_key = _temporal_start_key(as_of)
    valid_from_expr = _sql_temporal_start_expr("t.valid_from")
    valid_to_expr = _sql_temporal_end_expr("t.valid_to")
    
    return (
        f" AND (t.valid_from IS NULL OR {valid_from_expr} <= ?) "
        f"AND (t.valid_to IS NULL OR {valid_to_expr} >= ?)",
        [as_of_key, as_of_key],
    )


class SwarmKnowledgeGraph:
    """Temporal entity-relationship graph for StigmergicSwarm.
    
    Entities:
    - Agents (e.g., "SecurityAnalyst", "TestWriter")
    - Tasks (e.g., "Analyze codebase", "Write tests")
    - Patterns (e.g., "Security audit → Test → Refactor")
    - Capabilities (e.g., "static_analysis", "security_audit")
    - Vulnerabilities (e.g., "SQL Injection", "XSS")
    - Code Components (e.g., "Auth Module", "Database Layer")
    
    Relationships:
    - created_by: Agent created by swarm
    - succeeded_at: Agent succeeded at task
    - failed_at: Agent failed at task
    - collaborated_with: Agent collaborated with another agent
    - found_vulnerability: Agent found vulnerability
    - has_capability: Agent has capability
    - uses_pattern: Agent uses pattern
    - located_in: Vulnerability located in component
    
    Temporal:
    - valid_from: When fact became true
    - valid_to: When fact stopped being true (None = still true)
    
    Usage:
        kg = SwarmKnowledgeGraph()
        
        # Add entities
        kg.add_entity("SecurityAnalyst", entity_type="agent")
        kg.add_entity("SQL Injection", entity_type="vulnerability")
        
        # Add relationships
        kg.add_triple(
            "SecurityAnalyst",
            "found_vulnerability",
            "SQL Injection",
            valid_from="2026-05-14T10:30:00Z",
            confidence=0.95,
        )
        
        # Query
        facts = kg.query_entity("SecurityAnalyst")
        timeline = kg.timeline("SQL Injection")
        
        # Invalidate (when fact is no longer true)
        kg.invalidate("SQL Injection", "located_in", "Auth Module", ended="2026-05-15")
    """
    
    def __init__(self, db_path: str | None = None):
        self.db_path = db_path or DEFAULT_KG_PATH
        db_parent = Path(self.db_path).parent
        db_parent.mkdir(parents=True, exist_ok=True)
        
        try:
            db_parent.chmod(0o700)
        except (OSError, NotImplementedError):
            pass
        
        self._connection = None
        self._lock = threading.Lock()
        self._init_db()
    
    def _init_db(self) -> None:
        """Initialize SQLite database with schema."""
        conn = self._conn()
        conn.executescript("""
            PRAGMA journal_mode=WAL;
            
            CREATE TABLE IF NOT EXISTS entities (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                type TEXT DEFAULT 'unknown',
                properties TEXT DEFAULT '{}',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            
            CREATE TABLE IF NOT EXISTS triples (
                id TEXT PRIMARY KEY,
                subject TEXT NOT NULL,
                predicate TEXT NOT NULL,
                object TEXT NOT NULL,
                valid_from TEXT,
                valid_to TEXT,
                confidence REAL DEFAULT 1.0,
                source_trace_id TEXT,
                source_task_id TEXT,
                metadata TEXT DEFAULT '{}',
                extracted_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (subject) REFERENCES entities(id),
                FOREIGN KEY (object) REFERENCES entities(id)
            );
            
            CREATE INDEX IF NOT EXISTS idx_triples_subject ON triples(subject);
            CREATE INDEX IF NOT EXISTS idx_triples_object ON triples(object);
            CREATE INDEX IF NOT EXISTS idx_triples_predicate ON triples(predicate);
            CREATE INDEX IF NOT EXISTS idx_triples_valid ON triples(valid_from, valid_to);
            CREATE INDEX IF NOT EXISTS idx_triples_current ON triples(valid_to) WHERE valid_to IS NULL;
        """)
        conn.commit()
        logger.info("knowledge_graph.initialized", path=self.db_path)
    
    def _conn(self) -> sqlite3.Connection:
        """Get or create database connection."""
        if self._connection is None:
            self._connection = sqlite3.connect(
                self.db_path,
                timeout=10,
                check_same_thread=False,
            )
            self._connection.execute("PRAGMA journal_mode=WAL")
            self._connection.row_factory = sqlite3.Row
        return self._connection
    
    def close(self) -> None:
        """Close the database connection."""
        with self._lock:
            if self._connection is not None:
                self._connection.close()
                self._connection = None
    
    def __enter__(self):
        """Allow KnowledgeGraph to be used as a context manager."""
        return self
    
    def __exit__(self, exc_type, exc, tb):
        """Close the SQLite connection when leaving context manager."""
        self.close()
        return False
    
    def _entity_id(self, name: str) -> str:
        """Generate entity ID from name (normalized)."""
        return name.lower().replace(" ", "_").replace("'", "").replace('"', "")
    
    # ── Write operations ──────────────────────────────────────────────────
    
    def add_entity(
        self,
        name: str,
        entity_type: str = "unknown",
        properties: dict[str, Any] | None = None,
    ) -> str:
        """Add or update an entity node.
        
        Args:
            name: Entity name (e.g., "SecurityAnalyst", "SQL Injection")
            entity_type: Type (agent, task, pattern, capability, vulnerability, component)
            properties: Additional properties as dict
            
        Returns:
            Entity ID
        """
        eid = self._entity_id(name)
        props = json.dumps(properties or {})
        
        with self._lock:
            conn = self._conn()
            with conn:
                conn.execute(
                    "INSERT OR REPLACE INTO entities (id, name, type, properties) VALUES (?, ?, ?, ?)",
                    (eid, name, entity_type, props),
                )
        
        logger.debug("kg.entity_added", entity_id=eid, name=name, type=entity_type)
        return eid
    
    def add_triple(
        self,
        subject: str,
        predicate: str,
        obj: str,
        valid_from: str | None = None,
        valid_to: str | None = None,
        confidence: float = 1.0,
        source_trace_id: str | UUID | None = None,
        source_task_id: str | UUID | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """Add a relationship triple: subject → predicate → object.
        
        Args:
            subject: Subject entity name
            predicate: Relationship type (e.g., "found_vulnerability", "collaborated_with")
            obj: Object entity name
            valid_from: When fact became true (ISO date or datetime)
            valid_to: When fact stopped being true (None = still true)
            confidence: Confidence score [0.0, 1.0]
            source_trace_id: Source trace UUID (provenance)
            source_task_id: Source task UUID (provenance)
            metadata: Additional metadata as dict
            
        Returns:
            Triple ID
            
        Examples:
            kg.add_triple("SecurityAnalyst", "found_vulnerability", "SQL Injection",
                         valid_from="2026-05-14T10:30:00Z", confidence=0.95)
            
            kg.add_triple("Agent1", "collaborated_with", "Agent2",
                         valid_from="2026-05-14", valid_to="2026-05-15")
        """
        valid_from = _sanitize_iso_temporal(valid_from, "valid_from")
        valid_to = _sanitize_iso_temporal(valid_to, "valid_to")
        
        # Reject inverted intervals
        if (
            valid_from is not None
            and valid_to is not None
            and _temporal_end_key(valid_to) < _temporal_start_key(valid_from)
        ):
            raise ValueError(
                f"valid_to={valid_to!r} is before valid_from={valid_from!r}; "
                "inverted interval would be invisible to queries"
            )
        
        sub_id = self._entity_id(subject)
        obj_id = self._entity_id(obj)
        pred = predicate.lower().replace(" ", "_")
        
        # Convert UUIDs to strings
        if isinstance(source_trace_id, UUID):
            source_trace_id = str(source_trace_id)
        if isinstance(source_task_id, UUID):
            source_task_id = str(source_task_id)
        
        # Auto-create entities if they don't exist
        with self._lock:
            conn = self._conn()
            with conn:
                conn.execute(
                    "INSERT OR IGNORE INTO entities (id, name) VALUES (?, ?)",
                    (sub_id, subject),
                )
                conn.execute(
                    "INSERT OR IGNORE INTO entities (id, name) VALUES (?, ?)",
                    (obj_id, obj),
                )
                
                # Check for existing identical triple (still valid)
                existing = conn.execute(
                    "SELECT id FROM triples WHERE subject=? AND predicate=? AND object=? AND valid_to IS NULL",
                    (sub_id, pred, obj_id),
                ).fetchone()
                
                if existing:
                    logger.debug("kg.triple_exists", triple_id=existing["id"])
                    return existing["id"]
                
                # Create new triple
                triple_id = f"t_{sub_id}_{pred}_{obj_id}_{hashlib.sha256(f'{valid_from}{datetime.now().isoformat()}'.encode()).hexdigest()[:12]}"
                
                conn.execute(
                    """INSERT INTO triples (
                        id, subject, predicate, object, valid_from, valid_to,
                        confidence, source_trace_id, source_task_id, metadata
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        triple_id,
                        sub_id,
                        pred,
                        obj_id,
                        valid_from,
                        valid_to,
                        confidence,
                        source_trace_id,
                        source_task_id,
                        json.dumps(metadata or {}),
                    ),
                )
                
                logger.debug("kg.triple_added", triple_id=triple_id, subject=subject, predicate=pred, object=obj)
                return triple_id
    
    def invalidate(
        self,
        subject: str,
        predicate: str,
        obj: str,
        ended: str | None = None,
    ) -> int:
        """Mark a relationship as no longer valid (set valid_to).
        
        Args:
            subject: Subject entity name
            predicate: Relationship type
            obj: Object entity name
            ended: When fact stopped being true (defaults to today)
            
        Returns:
            Number of triples invalidated
            
        Example:
            kg.invalidate("SQL Injection", "located_in", "Auth Module", ended="2026-05-15")
        """
        sub_id = self._entity_id(subject)
        obj_id = self._entity_id(obj)
        pred = predicate.lower().replace(" ", "_")
        ended = _sanitize_iso_temporal(ended or date.today().isoformat(), "ended")
        
        with self._lock:
            conn = self._conn()
            with conn:
                # Check for inverted intervals
                rows = conn.execute(
                    "SELECT id, valid_from FROM triples "
                    "WHERE subject=? AND predicate=? AND object=? AND valid_to IS NULL",
                    (sub_id, pred, obj_id),
                ).fetchall()
                
                for row in rows:
                    valid_from = row["valid_from"]
                    if valid_from is not None and _temporal_end_key(ended) < _temporal_start_key(valid_from):
                        raise ValueError(
                            f"valid_to={ended!r} is before valid_from={valid_from!r}; "
                            "inverted interval would be invisible to queries"
                        )
                
                # Update valid_to
                cursor = conn.execute(
                    "UPDATE triples SET valid_to=? "
                    "WHERE subject=? AND predicate=? AND object=? AND valid_to IS NULL",
                    (ended, sub_id, pred, obj_id),
                )
                
                count = cursor.rowcount
                logger.debug("kg.triples_invalidated", count=count, subject=subject, predicate=pred, object=obj)
                return count
    
    # ── Query operations ──────────────────────────────────────────────────
    
    def query_entity(
        self,
        name: str,
        as_of: str | None = None,
        direction: str = "outgoing",
    ) -> list[dict[str, Any]]:
        """Get all relationships for an entity.
        
        Args:
            name: Entity name
            as_of: ISO date or datetime — only return facts valid then
            direction: "outgoing" (entity → ?), "incoming" (? → entity), "both"
            
        Returns:
            List of relationship dicts
            
        Example:
            facts = kg.query_entity("SecurityAnalyst")
            # Returns all facts about SecurityAnalyst
            
            facts = kg.query_entity("SQL Injection", as_of="2026-05-14")
            # Returns facts that were true on May 14
        """
        as_of = _sanitize_iso_temporal(as_of, "as_of")
        eid = self._entity_id(name)
        results = []
        
        temporal_sql = ""
        temporal_params = []
        if as_of:
            temporal_sql, temporal_params = _temporal_filter_sql(as_of)
        
        with self._lock:
            conn = self._conn()
            
            if direction in ("outgoing", "both"):
                query = (
                    "SELECT t.*, e.name as obj_name FROM triples t "
                    "JOIN entities e ON t.object = e.id WHERE t.subject = ?" + temporal_sql
                )
                params = [eid] + temporal_params
                
                for row in conn.execute(query, params).fetchall():
                    results.append({
                        "direction": "outgoing",
                        "subject": name,
                        "predicate": row["predicate"],
                        "object": row["obj_name"],
                        "valid_from": row["valid_from"],
                        "valid_to": row["valid_to"],
                        "confidence": row["confidence"],
                        "source_trace_id": row["source_trace_id"],
                        "source_task_id": row["source_task_id"],
                        "current": row["valid_to"] is None,
                        "metadata": json.loads(row["metadata"]) if row["metadata"] else {},
                    })
            
            if direction in ("incoming", "both"):
                query = (
                    "SELECT t.*, e.name as sub_name FROM triples t "
                    "JOIN entities e ON t.subject = e.id WHERE t.object = ?" + temporal_sql
                )
                params = [eid] + temporal_params
                
                for row in conn.execute(query, params).fetchall():
                    results.append({
                        "direction": "incoming",
                        "subject": row["sub_name"],
                        "predicate": row["predicate"],
                        "object": name,
                        "valid_from": row["valid_from"],
                        "valid_to": row["valid_to"],
                        "confidence": row["confidence"],
                        "source_trace_id": row["source_trace_id"],
                        "source_task_id": row["source_task_id"],
                        "current": row["valid_to"] is None,
                        "metadata": json.loads(row["metadata"]) if row["metadata"] else {},
                    })
        
        return results
    
    def query_relationship(
        self,
        predicate: str,
        as_of: str | None = None,
    ) -> list[dict[str, Any]]:
        """Get all triples with a given relationship type.
        
        Args:
            predicate: Relationship type (e.g., "found_vulnerability")
            as_of: ISO date or datetime — only return facts valid then
            
        Returns:
            List of relationship dicts
            
        Example:
            vulns = kg.query_relationship("found_vulnerability")
            # Returns all vulnerability findings
        """
        as_of = _sanitize_iso_temporal(as_of, "as_of")
        pred = predicate.lower().replace(" ", "_")
        
        query = """
            SELECT t.*, s.name as sub_name, o.name as obj_name
            FROM triples t
            JOIN entities s ON t.subject = s.id
            JOIN entities o ON t.object = o.id
            WHERE t.predicate = ?
        """
        params = [pred]
        
        if as_of:
            temporal_sql, temporal_params = _temporal_filter_sql(as_of)
            query += temporal_sql
            params.extend(temporal_params)
        
        results = []
        with self._lock:
            conn = self._conn()
            for row in conn.execute(query, params).fetchall():
                results.append({
                    "subject": row["sub_name"],
                    "predicate": pred,
                    "object": row["obj_name"],
                    "valid_from": row["valid_from"],
                    "valid_to": row["valid_to"],
                    "confidence": row["confidence"],
                    "current": row["valid_to"] is None,
                    "metadata": json.loads(row["metadata"]) if row["metadata"] else {},
                })
        
        return results
    
    def timeline(self, entity_name: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        """Get all facts in chronological order.
        
        Args:
            entity_name: Optional entity to filter by
            limit: Maximum number of facts to return
            
        Returns:
            List of facts sorted by valid_from (oldest first)
            
        Example:
            timeline = kg.timeline("SQL Injection")
            # Returns: Discovered → Located → Fixed (chronological)
        """
        with self._lock:
            conn = self._conn()
            
            if entity_name:
                eid = self._entity_id(entity_name)
                rows = conn.execute(
                    """
                    SELECT t.*, s.name as sub_name, o.name as obj_name
                    FROM triples t
                    JOIN entities s ON t.subject = s.id
                    JOIN entities o ON t.object = o.id
                    WHERE (t.subject = ? OR t.object = ?)
                    ORDER BY t.valid_from ASC NULLS LAST
                    LIMIT ?
                    """,
                    (eid, eid, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT t.*, s.name as sub_name, o.name as obj_name
                    FROM triples t
                    JOIN entities s ON t.subject = s.id
                    JOIN entities o ON t.object = o.id
                    ORDER BY t.valid_from ASC NULLS LAST
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
        
        return [
            {
                "subject": r["sub_name"],
                "predicate": r["predicate"],
                "object": r["obj_name"],
                "valid_from": r["valid_from"],
                "valid_to": r["valid_to"],
                "confidence": r["confidence"],
                "current": r["valid_to"] is None,
                "metadata": json.loads(r["metadata"]) if r["metadata"] else {},
            }
            for r in rows
        ]
    
    def get_entity(self, name: str) -> dict[str, Any] | None:
        """Get entity details.
        
        Args:
            name: Entity name
            
        Returns:
            Entity dict or None if not found
        """
        eid = self._entity_id(name)
        
        with self._lock:
            conn = self._conn()
            row = conn.execute(
                "SELECT * FROM entities WHERE id = ?",
                (eid,),
            ).fetchone()
        
        if row is None:
            return None
        
        return {
            "id": row["id"],
            "name": row["name"],
            "type": row["type"],
            "properties": json.loads(row["properties"]) if row["properties"] else {},
            "created_at": row["created_at"],
        }
    
    def list_entities(self, entity_type: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        """List all entities, optionally filtered by type.
        
        Args:
            entity_type: Optional type filter (agent, task, pattern, etc.)
            limit: Maximum number of entities to return
            
        Returns:
            List of entity dicts
        """
        with self._lock:
            conn = self._conn()
            
            if entity_type:
                rows = conn.execute(
                    "SELECT * FROM entities WHERE type = ? ORDER BY created_at DESC LIMIT ?",
                    (entity_type, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM entities ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
        
        return [
            {
                "id": r["id"],
                "name": r["name"],
                "type": r["type"],
                "properties": json.loads(r["properties"]) if r["properties"] else {},
                "created_at": r["created_at"],
            }
            for r in rows
        ]
    
    # ── Stats ─────────────────────────────────────────────────────────────
    
    def stats(self) -> dict[str, Any]:
        """Get knowledge graph statistics.
        
        Returns:
            Dict with entity counts, triple counts, relationship types, etc.
        """
        with self._lock:
            conn = self._conn()
            
            entities = conn.execute("SELECT COUNT(*) as cnt FROM entities").fetchone()["cnt"]
            triples = conn.execute("SELECT COUNT(*) as cnt FROM triples").fetchone()["cnt"]
            current = conn.execute(
                "SELECT COUNT(*) as cnt FROM triples WHERE valid_to IS NULL"
            ).fetchone()["cnt"]
            expired = triples - current
            
            predicates = [
                r["predicate"]
                for r in conn.execute(
                    "SELECT DISTINCT predicate FROM triples ORDER BY predicate"
                ).fetchall()
            ]
            
            entity_types = [
                {"type": r["type"], "count": r["cnt"]}
                for r in conn.execute(
                    "SELECT type, COUNT(*) as cnt FROM entities GROUP BY type ORDER BY cnt DESC"
                ).fetchall()
            ]
        
        return {
            "entities": entities,
            "triples": triples,
            "current_facts": current,
            "expired_facts": expired,
            "relationship_types": predicates,
            "entity_types": entity_types,
            "db_path": self.db_path,
        }
    
    def clear(self) -> None:
        """Clear all data (use with caution!)."""
        with self._lock:
            conn = self._conn()
            with conn:
                conn.execute("DELETE FROM triples")
                conn.execute("DELETE FROM entities")
        
        logger.warning("kg.cleared")
