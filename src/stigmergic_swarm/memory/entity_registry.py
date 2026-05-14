"""
Entity Registry — Context-Aware Entity Recognition for Swarm

Tracks entities across swarm operations:
- Agents (swarm members)
- Tasks (work items)
- Patterns (successful approaches)
- Capabilities (agent skills)
- Vulnerabilities (discovered issues)
- Components (code/system parts)

Features:
- Context-aware disambiguation (inspired by MemPalace)
- Wikipedia lookup for unknown entities (opt-in, privacy-first)
- Swarm-wide entity learning
- Agent-specific entity models
- Confidence scoring with agent consensus

Attribution:
- Disambiguation patterns: Inspired by MemPalace's entity_registry.py
- Wikipedia lookup: Inspired by MemPalace (with privacy enhancements)
- Novel: Swarm consensus, agent-specific models, capability tracking
"""

from __future__ import annotations

import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

DEFAULT_REGISTRY_PATH = os.path.expanduser("~/.stigmergic_swarm/entity_registry.json")

# Common English words that could be confused with names
COMMON_ENGLISH_WORDS = {
    "ever", "grace", "will", "bill", "mark", "april", "may", "june",
    "joy", "hope", "faith", "chance", "chase", "hunter", "dash",
    "flash", "star", "sky", "river", "brook", "lane", "art", "clay",
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
}

# Context patterns indicating a PERSON (inspired by MemPalace)
PERSON_CONTEXT_PATTERNS = [
    r"\b{name}\s+said\b",
    r"\b{name}\s+told\b",
    r"\b{name}\s+asked\b",
    r"\b{name}\s+was\b",
    r"\b{name}\s+is\b",
    r"\bwith\s+{name}\b",
    r"\bsaw\s+{name}\b",
    r"\b{name}(?:'s|s')\b",  # Possessive
]

# Context patterns indicating NOT a person (inspired by MemPalace)
CONCEPT_CONTEXT_PATTERNS = [
    r"\bhave\s+you\s+{name}\b",  # "have you ever"
    r"\bif\s+you\s+{name}\b",  # "if you ever"
    r"\b{name}\s+since\b",  # "ever since"
    r"\bnot\s+{name}\b",  # "not ever"
]

# Swarm-specific patterns (novel)
AGENT_CONTEXT_PATTERNS = [
    r"\bagent\s+{name}\b",
    r"\b{name}\s+agent\b",
    r"\b{name}\s+executed\b",
    r"\b{name}\s+succeeded\b",
    r"\b{name}\s+failed\b",
    r"\b{name}\s+spawned\b",
]

CAPABILITY_CONTEXT_PATTERNS = [
    r"\bcapability\s+{name}\b",
    r"\b{name}\s+capability\b",
    r"\bhas\s+{name}\b",
    r"\bcan\s+{name}\b",
]


def _wikipedia_lookup(word: str, timeout: int = 5) -> dict[str, Any]:
    """Look up a word via Wikipedia REST API.
    
    Privacy warning: Makes outbound HTTPS request to en.wikipedia.org.
    Only call when user has explicitly opted in via allow_network=True.
    
    Attribution:
        Inspired by MemPalace's _wikipedia_lookup() with identical API usage
    """
    try:
        url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(word)}"
        req = urllib.request.Request(url, headers={"User-Agent": "StigmergicSwarm/0.1"})
        
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read())
        
        page_type = data.get("type", "")
        extract = data.get("extract", "").lower()
        title = data.get("title", word)
        
        # Check for name indicators
        name_indicators = ["given name", "personal name", "first name", "is a name"]
        if any(phrase in extract for phrase in name_indicators):
            return {
                "inferred_type": "person",
                "confidence": 0.85,
                "wiki_summary": extract[:200],
                "wiki_title": title,
            }
        
        # Check for place indicators
        place_indicators = ["city in", "town in", "capital of", "region of"]
        if any(phrase in extract for phrase in place_indicators):
            return {
                "inferred_type": "place",
                "confidence": 0.80,
                "wiki_summary": extract[:200],
                "wiki_title": title,
            }
        
        # Found but doesn't match patterns
        return {
            "inferred_type": "concept",
            "confidence": 0.60,
            "wiki_summary": extract[:200],
            "wiki_title": title,
        }
    
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {
                "inferred_type": "unknown",
                "confidence": 0.3,
                "wiki_summary": None,
                "note": "not found in Wikipedia",
            }
        return {"inferred_type": "unknown", "confidence": 0.0}
    except Exception:
        return {"inferred_type": "unknown", "confidence": 0.0}


class SwarmEntityRegistry:
    """Entity registry for swarm operations.
    
    Tracks entities with swarm-specific features:
    - Agent consensus for entity classification
    - Agent-specific entity models
    - Capability and vulnerability tracking
    - Temporal entity validity
    
    Usage:
        registry = SwarmEntityRegistry()
        
        # Add entities
        registry.add_entity("SecurityAnalyst", entity_type="agent")
        registry.add_entity("SQL Injection", entity_type="vulnerability")
        
        # Lookup with context
        result = registry.lookup("SecurityAnalyst", context="SecurityAnalyst found a bug")
        
        # Learn from swarm activity
        registry.learn_from_swarm_session(session_data)
    """
    
    def __init__(self, registry_path: str | None = None):
        self.registry_path = registry_path or DEFAULT_REGISTRY_PATH
        self._data: dict[str, Any] = self._load()
    
    def _load(self) -> dict[str, Any]:
        """Load registry from disk."""
        if os.path.exists(self.registry_path):
            try:
                with open(self.registry_path, "r") as f:
                    return json.load(f)
            except Exception as exc:
                logger.warning("entity_registry.load_failed", error=str(exc))
        
        return self._empty()
    
    def _save(self) -> None:
        """Save registry to disk."""
        Path(self.registry_path).parent.mkdir(parents=True, exist_ok=True)
        
        try:
            # Atomic write
            tmp_path = self.registry_path + ".tmp"
            with open(tmp_path, "w") as f:
                json.dump(self._data, f, indent=2)
            os.replace(tmp_path, self.registry_path)
            
            logger.debug("entity_registry.saved", path=self.registry_path)
        except Exception as exc:
            logger.error("entity_registry.save_failed", error=str(exc))
    
    @staticmethod
    def _empty() -> dict[str, Any]:
        """Create empty registry structure."""
        return {
            "version": 1,
            "entities": {},
            "ambiguous_flags": [],
            "wiki_cache": {},
            "agent_models": {},  # Novel: per-agent entity models
            "swarm_consensus": {},  # Novel: entity classification by consensus
        }
    
    def add_entity(
        self,
        name: str,
        entity_type: str = "unknown",
        properties: dict[str, Any] | None = None,
        source: str = "manual",
        confidence: float = 1.0,
    ) -> None:
        """Add or update an entity.
        
        Args:
            name: Entity name
            entity_type: Type (agent, task, pattern, capability, vulnerability, component)
            properties: Additional properties
            source: Source of entity (manual, learned, wiki, swarm)
            confidence: Confidence score [0.0, 1.0]
        """
        entity_id = name.lower().replace(" ", "_")
        
        self._data["entities"][entity_id] = {
            "name": name,
            "type": entity_type,
            "properties": properties or {},
            "source": source,
            "confidence": confidence,
            "seen_count": self._data["entities"].get(entity_id, {}).get("seen_count", 0) + 1,
        }
        
        # Flag ambiguous words
        if name.lower() in COMMON_ENGLISH_WORDS:
            if name.lower() not in self._data["ambiguous_flags"]:
                self._data["ambiguous_flags"].append(name.lower())
        
        self._save()
        logger.debug("entity_registry.entity_added", name=name, type=entity_type)
    
    def lookup(
        self,
        name: str,
        context: str = "",
        agent_name: str | None = None,
    ) -> dict[str, Any]:
        """Look up an entity with context-aware disambiguation.
        
        Args:
            name: Entity name to look up
            context: Surrounding text for disambiguation
            agent_name: Agent performing lookup (for agent-specific models)
            
        Returns:
            Entity info dict with type, confidence, source
            
        Attribution:
            Disambiguation logic inspired by MemPalace's lookup()
        """
        entity_id = name.lower().replace(" ", "_")
        
        # Check registry
        if entity_id in self._data["entities"]:
            entity = self._data["entities"][entity_id]
            
            # Check if ambiguous and needs disambiguation
            if name.lower() in self._data["ambiguous_flags"] and context:
                resolved = self._disambiguate(name, context, entity)
                if resolved:
                    return resolved
            
            return {
                "name": entity["name"],
                "type": entity["type"],
                "confidence": entity["confidence"],
                "source": entity["source"],
                "properties": entity.get("properties", {}),
                "needs_disambiguation": False,
            }
        
        # Check agent-specific model (novel feature)
        if agent_name and agent_name in self._data.get("agent_models", {}):
            agent_model = self._data["agent_models"][agent_name]
            if entity_id in agent_model:
                return {
                    "name": name,
                    "type": agent_model[entity_id]["type"],
                    "confidence": agent_model[entity_id]["confidence"],
                    "source": f"agent_model:{agent_name}",
                    "needs_disambiguation": False,
                }
        
        # Check wiki cache
        if entity_id in self._data.get("wiki_cache", {}):
            cached = self._data["wiki_cache"][entity_id]
            if cached.get("confirmed"):
                return {
                    "name": name,
                    "type": cached["inferred_type"],
                    "confidence": cached["confidence"],
                    "source": "wiki",
                    "needs_disambiguation": False,
                }
        
        # Unknown
        return {
            "name": name,
            "type": "unknown",
            "confidence": 0.0,
            "source": "none",
            "needs_disambiguation": False,
        }
    
    def _disambiguate(
        self,
        name: str,
        context: str,
        entity_info: dict[str, Any],
    ) -> dict[str, Any] | None:
        """Disambiguate ambiguous words using context patterns.
        
        Attribution:
            Pattern matching inspired by MemPalace's _disambiguate()
        """
        name_lower = name.lower()
        ctx_lower = context.lower()
        
        # Check person patterns
        person_score = 0
        for pat in PERSON_CONTEXT_PATTERNS:
            if re.search(pat.format(name=re.escape(name_lower)), ctx_lower):
                person_score += 1
        
        # Check concept patterns
        concept_score = 0
        for pat in CONCEPT_CONTEXT_PATTERNS:
            if re.search(pat.format(name=re.escape(name_lower)), ctx_lower):
                concept_score += 1
        
        # Check agent patterns (novel)
        agent_score = 0
        for pat in AGENT_CONTEXT_PATTERNS:
            if re.search(pat.format(name=re.escape(name_lower)), ctx_lower):
                agent_score += 1
        
        # Check capability patterns (novel)
        capability_score = 0
        for pat in CAPABILITY_CONTEXT_PATTERNS:
            if re.search(pat.format(name=re.escape(name_lower)), ctx_lower):
                capability_score += 1
        
        # Determine type
        if agent_score > 0:
            return {
                "name": name,
                "type": "agent",
                "confidence": min(0.95, 0.7 + agent_score * 0.1),
                "source": "context_disambiguated",
                "needs_disambiguation": False,
            }
        
        if capability_score > 0:
            return {
                "name": name,
                "type": "capability",
                "confidence": min(0.90, 0.7 + capability_score * 0.1),
                "source": "context_disambiguated",
                "needs_disambiguation": False,
            }
        
        if person_score > concept_score:
            return {
                "name": name,
                "type": "person",
                "confidence": min(0.95, 0.7 + person_score * 0.1),
                "source": "context_disambiguated",
                "needs_disambiguation": False,
            }
        
        if concept_score > person_score:
            return {
                "name": name,
                "type": "concept",
                "confidence": min(0.90, 0.7 + concept_score * 0.1),
                "source": "context_disambiguated",
                "needs_disambiguation": False,
            }
        
        # Truly ambiguous
        return None
    
    def research(
        self,
        name: str,
        allow_network: bool = False,
        auto_confirm: bool = False,
    ) -> dict[str, Any]:
        """Research an unknown entity via Wikipedia.
        
        Privacy-first: local-only by default, network opt-in required.
        
        Args:
            name: Entity name to research
            allow_network: Explicitly opt-in to network lookup
            auto_confirm: Automatically confirm result
            
        Returns:
            Research result dict
            
        Attribution:
            Inspired by MemPalace's research() with identical privacy model
        """
        entity_id = name.lower().replace(" ", "_")
        
        # Check cache
        if entity_id in self._data.get("wiki_cache", {}):
            return self._data["wiki_cache"][entity_id]
        
        if not allow_network:
            return {
                "inferred_type": "unknown",
                "confidence": 0.0,
                "wiki_summary": None,
                "note": "network lookup disabled — pass allow_network=True to query Wikipedia",
            }
        
        # Network lookup
        result = _wikipedia_lookup(name)
        result["word"] = name
        result["confirmed"] = auto_confirm
        
        # Cache result
        self._data.setdefault("wiki_cache", {})[entity_id] = result
        self._save()
        
        return result
    
    def learn_from_swarm_session(
        self,
        session_data: dict[str, Any],
        min_confidence: float = 0.75,
    ) -> list[dict[str, Any]]:
        """Learn entities from swarm session data.
        
        Novel feature: Extract entities from agent interactions, task descriptions,
        and execution traces.
        
        Args:
            session_data: Session data with agents, tasks, traces
            min_confidence: Minimum confidence to add entity
            
        Returns:
            List of newly discovered entities
        """
        discovered = []
        
        # Extract agent names
        agents = session_data.get("agents", [])
        for agent_name in agents:
            if agent_name not in self._data["entities"]:
                self.add_entity(
                    agent_name,
                    entity_type="agent",
                    source="swarm_session",
                    confidence=1.0,
                )
                discovered.append({"name": agent_name, "type": "agent"})
        
        # Extract capabilities from agent metadata
        agent_capabilities = session_data.get("agent_capabilities", {})
        for agent, caps in agent_capabilities.items():
            for cap in caps:
                cap_id = cap.lower().replace(" ", "_")
                if cap_id not in self._data["entities"]:
                    self.add_entity(
                        cap,
                        entity_type="capability",
                        source="swarm_session",
                        confidence=0.9,
                    )
                    discovered.append({"name": cap, "type": "capability"})
        
        # Extract patterns from successful tasks
        patterns = session_data.get("patterns", [])
        for pattern in patterns:
            pattern_name = pattern.get("name", "")
            if pattern_name and pattern_name not in self._data["entities"]:
                self.add_entity(
                    pattern_name,
                    entity_type="pattern",
                    properties={"success_rate": pattern.get("success_rate", 0.0)},
                    source="swarm_session",
                    confidence=pattern.get("success_rate", 0.5),
                )
                discovered.append({"name": pattern_name, "type": "pattern"})
        
        if discovered:
            self._save()
            logger.info("entity_registry.learned_from_session", count=len(discovered))
        
        return discovered
    
    def update_agent_model(
        self,
        agent_name: str,
        entity_name: str,
        entity_type: str,
        confidence: float = 0.8,
    ) -> None:
        """Update agent-specific entity model.
        
        Novel feature: Each agent learns its own entity classifications.
        
        Args:
            agent_name: Agent name
            entity_name: Entity to classify
            entity_type: Entity type
            confidence: Confidence score
        """
        entity_id = entity_name.lower().replace(" ", "_")
        
        if "agent_models" not in self._data:
            self._data["agent_models"] = {}
        
        if agent_name not in self._data["agent_models"]:
            self._data["agent_models"][agent_name] = {}
        
        self._data["agent_models"][agent_name][entity_id] = {
            "type": entity_type,
            "confidence": confidence,
        }
        
        self._save()
        logger.debug("entity_registry.agent_model_updated", agent=agent_name, entity=entity_name)
    
    def get_swarm_consensus(
        self,
        entity_name: str,
    ) -> dict[str, Any] | None:
        """Get swarm consensus on entity classification.
        
        Novel feature: Aggregate classifications from multiple agents.
        
        Args:
            entity_name: Entity to get consensus for
            
        Returns:
            Consensus dict with type, confidence, agent_votes
        """
        entity_id = entity_name.lower().replace(" ", "_")
        
        # Collect votes from agent models
        votes: dict[str, list[float]] = {}  # type -> [confidences]
        
        for agent_name, model in self._data.get("agent_models", {}).items():
            if entity_id in model:
                entity_type = model[entity_id]["type"]
                confidence = model[entity_id]["confidence"]
                
                if entity_type not in votes:
                    votes[entity_type] = []
                votes[entity_type].append(confidence)
        
        if not votes:
            return None
        
        # Calculate consensus
        consensus_type = max(votes, key=lambda t: len(votes[t]))
        consensus_confidence = sum(votes[consensus_type]) / len(votes[consensus_type])
        
        return {
            "entity_name": entity_name,
            "consensus_type": consensus_type,
            "consensus_confidence": consensus_confidence,
            "agent_votes": len(votes[consensus_type]),
            "total_agents": sum(len(v) for v in votes.values()),
        }
    
    def stats(self) -> dict[str, Any]:
        """Get registry statistics."""
        entities_by_type: dict[str, int] = {}
        for entity in self._data.get("entities", {}).values():
            entity_type = entity.get("type", "unknown")
            entities_by_type[entity_type] = entities_by_type.get(entity_type, 0) + 1
        
        return {
            "total_entities": len(self._data.get("entities", {})),
            "by_type": entities_by_type,
            "ambiguous_flags": len(self._data.get("ambiguous_flags", [])),
            "wiki_cache_size": len(self._data.get("wiki_cache", {})),
            "agent_models": len(self._data.get("agent_models", {})),
            "registry_path": self.registry_path,
        }
