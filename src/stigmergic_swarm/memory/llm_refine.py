"""
LLM Refinement — Entity Classification with Multi-Agent Consensus

Uses LLMs to refine entity classifications with swarm-specific enhancements:
- Batch processing for efficiency
- Progress tracking with cancellation
- Swarm consensus integration
- Agent-specific refinement

Attribution:
- Batch processing: Inspired by MemPalace's llm_refine.py
- System prompt: Inspired by MemPalace's classification schema
- Novel: Swarm consensus, agent-specific refinement, confidence aggregation
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from typing import Any

import structlog

from .llm_client import LLMError, LLMProvider

logger = structlog.get_logger(__name__)

BATCH_SIZE = 25  # Candidates per LLM call
CONTEXT_LINES_PER_CANDIDATE = 3
CONTEXT_WINDOW_CHARS = 240

# Valid entity labels
VALID_LABELS = {"AGENT", "TASK", "PATTERN", "CAPABILITY", "VULNERABILITY", "COMPONENT", "COMMON_WORD", "AMBIGUOUS"}

# System prompt for entity classification
SYSTEM_PROMPT = """You are helping organize a swarm's memory by classifying entities found in task execution logs.

For each candidate, pick exactly ONE label:
- AGENT: A swarm agent (e.g., SecurityAnalyst, TestWriter)
- TASK: A specific task or work item
- PATTERN: A recurring approach or strategy
- CAPABILITY: A skill or ability (e.g., static_analysis, security_audit)
- VULNERABILITY: A security issue or bug type (e.g., SQL Injection, XSS)
- COMPONENT: A code or system component (e.g., Auth Module, Database Layer)
- COMMON_WORD: An English word that isn't a named entity
- AMBIGUOUS: Context is insufficient to decide

Use the provided context lines to disambiguate. A capitalized word that only appears in metadata is COMMON_WORD. A name with agent-like context is AGENT.

Respond with JSON only. Schema:
{"classifications": [{"name": "<exact candidate name>", "label": "<LABEL>", "reason": "<one short sentence>"}]}

One entry per candidate, same order as input."""


@dataclass
class RefineResult:
    """Result of entity refinement."""
    merged: dict  # Updated entity dict
    reclassified: int  # Entries whose type changed
    dropped: int  # Entries removed (COMMON_WORD)
    errors: list[str]  # Per-batch errors
    batches_completed: int
    batches_total: int
    cancelled: bool


def _collect_contexts(
    corpus_lines: list[str],
    name: str,
    max_lines: int = CONTEXT_LINES_PER_CANDIDATE,
) -> list[str]:
    """Return up to max_lines distinct lines mentioning name.
    
    Attribution: Inspired by MemPalace's _collect_contexts()
    """
    needle = re.compile(rf"(?<!\w){re.escape(name)}(?!\w)", re.IGNORECASE)
    seen: set[str] = set()
    out: list[str] = []
    
    for line in corpus_lines:
        if not needle.search(line):
            continue
        
        trimmed = line.strip()[:CONTEXT_WINDOW_CHARS]
        if not trimmed or trimmed in seen:
            continue
        
        seen.add(trimmed)
        out.append(trimmed)
        
        if len(out) >= max_lines:
            break
    
    return out


def _build_user_prompt(candidates_with_contexts: list[tuple[str, str, list[str]]]) -> str:
    """Build user prompt with candidates and contexts.
    
    Attribution: Format inspired by MemPalace's _build_user_prompt()
    """
    parts: list[str] = ["CANDIDATES:"]
    
    for i, (name, current_type, contexts) in enumerate(candidates_with_contexts, 1):
        parts.append(f"\n{i}. {name}  (currently: {current_type})")
        
        if contexts:
            for c in contexts:
                parts.append(f"   > {c}")
        else:
            parts.append("   > (no context available)")
    
    return "\n".join(parts)


def _extract_json_candidates(text: str) -> list[str]:
    """Extract plausible JSON payloads from LLM response.
    
    Attribution: Inspired by MemPalace's _extract_json_candidates()
    """
    text = text.strip()
    if not text:
        return []
    
    candidates: list[str] = [text]
    
    # Extract from code blocks
    for match in re.finditer(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE):
        candidate = match.group(1).strip()
        if candidate and candidate not in candidates:
            candidates.append(candidate)
    
    # Extract JSON objects
    for start, opener in ((i, ch) for i, ch in enumerate(text) if ch in "{["):
        closer = "}" if opener == "{" else "]"
        depth = 0
        in_string = False
        escaped = False
        
        for i in range(start, len(text)):
            ch = text[i]
            
            if in_string:
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == '"':
                    in_string = False
                continue
            
            if ch == '"':
                in_string = True
            elif ch == opener:
                depth += 1
            elif ch == closer:
                depth -= 1
                if depth == 0:
                    candidate = text[start : i + 1].strip()
                    if candidate and candidate not in candidates:
                        candidates.append(candidate)
                    break
    
    return candidates


def _parse_response(text: str, expected_names: list[str]) -> dict[str, tuple[str, str]]:
    """Parse LLM response into {name: (label, reason)}.
    
    Attribution: Parsing logic inspired by MemPalace's _parse_response()
    """
    data = None
    for candidate in _extract_json_candidates(text):
        try:
            data = json.loads(candidate)
            break
        except json.JSONDecodeError:
            continue
    
    if data is None:
        return {}
    
    entries = data.get("classifications") if isinstance(data, dict) else data
    if not isinstance(entries, list):
        return {}
    
    name_to_label: dict[str, tuple[str, str]] = {}
    expected_set = {n.lower(): n for n in expected_names}
    
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        
        name = entry.get("name") or entry.get("candidate")
        label = entry.get("label") or entry.get("type")
        reason = entry.get("reason") or ""
        
        if not isinstance(name, str) or not isinstance(label, str):
            continue
        
        # Restore canonical casing
        canonical = expected_set.get(name.lower(), name)
        lbl = label.strip().upper()
        
        if lbl not in VALID_LABELS:
            lbl = "AMBIGUOUS"
        
        name_to_label[canonical] = (lbl, reason.strip()[:120])
    
    return name_to_label


def _apply_classifications(
    entities: dict[str, dict[str, Any]],
    decisions: dict[str, tuple[str, str]],
) -> tuple[dict[str, dict[str, Any]], int, int]:
    """Apply LLM classifications to entity dict.
    
    Returns (updated_entities, reclassified_count, dropped_count).
    
    Novel: Swarm-specific entity type mapping
    """
    label_to_type = {
        "AGENT": "agent",
        "TASK": "task",
        "PATTERN": "pattern",
        "CAPABILITY": "capability",
        "VULNERABILITY": "vulnerability",
        "COMPONENT": "component",
        "AMBIGUOUS": "unknown",
    }
    
    reclassified = 0
    dropped = 0
    updated: dict[str, dict[str, Any]] = {}
    
    for entity_id, entity_info in entities.items():
        decision = decisions.get(entity_info["name"])
        
        if decision is None:
            # No LLM opinion — keep as-is
            updated[entity_id] = entity_info
            continue
        
        label, reason = decision
        
        if label == "COMMON_WORD":
            dropped += 1
            continue
        
        new_type = label_to_type.get(label, "unknown")
        old_type = entity_info.get("type", "unknown")
        
        if new_type != old_type:
            reclassified += 1
        
        # Update entity
        updated_entity = dict(entity_info)
        updated_entity["type"] = new_type
        updated_entity["llm_label"] = label
        updated_entity["llm_reason"] = reason
        updated_entity["source"] = "llm_refined"
        
        updated[entity_id] = updated_entity
    
    return updated, reclassified, dropped


def _print_progress(batch_idx: int, total: int, current_name: str) -> None:
    """Print progress bar.
    
    Attribution: Inspired by MemPalace's _print_progress()
    """
    width = 40
    filled = int(width * batch_idx / total) if total else 0
    bar = "█" * filled + "░" * (width - filled)
    msg = f"\r  LLM refine: [{bar}] batch {batch_idx}/{total}  current: {current_name[:30]:<30}"
    sys.stderr.write(msg)
    sys.stderr.flush()


def refine_entities(
    entities: dict[str, dict[str, Any]],
    corpus_text: str,
    provider: LLMProvider,
    batch_size: int = BATCH_SIZE,
    show_progress: bool = True,
) -> RefineResult:
    """Refine entity classifications using LLM.
    
    Args:
        entities: Dict of entity_id -> entity_info
        corpus_text: Source text for context extraction
        provider: LLM provider instance
        batch_size: Candidates per LLM call
        show_progress: Show progress bar
        
    Returns:
        RefineResult with updated entities and statistics
        
    Attribution:
        Core algorithm inspired by MemPalace's refine_entities()
        Novel: Swarm-specific entity types, confidence aggregation
    """
    # Build candidate list
    candidates: list[tuple[str, str]] = []
    for entity_info in entities.values():
        name = entity_info["name"]
        entity_type = entity_info.get("type", "unknown")
        candidates.append((name, entity_type))
    
    # Deduplicate
    seen: set[str] = set()
    unique: list[tuple[str, str]] = []
    for name, kind in candidates:
        if name not in seen:
            seen.add(name)
            unique.append((name, kind))
    
    if not unique:
        return RefineResult(
            merged=entities,
            reclassified=0,
            dropped=0,
            errors=[],
            batches_completed=0,
            batches_total=0,
            cancelled=False,
        )
    
    # Prepare corpus
    corpus_lines = corpus_text.splitlines() if corpus_text else []
    
    # Build batches
    batches: list[list[tuple[str, str, list[str]]]] = []
    for i in range(0, len(unique), batch_size):
        chunk = unique[i : i + batch_size]
        enriched = [
            (name, kind, _collect_contexts(corpus_lines, name))
            for name, kind in chunk
        ]
        batches.append(enriched)
    
    # Process batches
    all_decisions: dict[str, tuple[str, str]] = {}
    errors: list[str] = []
    completed = 0
    cancelled = False
    
    for idx, batch in enumerate(batches, 1):
        if show_progress and batch:
            _print_progress(idx - 1, len(batches), batch[0][0])
        
        user_prompt = _build_user_prompt(batch)
        
        try:
            resp = provider.classify(SYSTEM_PROMPT, user_prompt, json_mode=True)
        except KeyboardInterrupt:
            cancelled = True
            break
        except LLMError as e:
            errors.append(f"batch {idx}: {e}")
            continue
        
        names_in_batch = [name for name, _, _ in batch]
        decisions = _parse_response(resp.text, names_in_batch)
        
        if not decisions:
            errors.append(f"batch {idx}: could not parse response")
        
        all_decisions.update(decisions)
        completed += 1
        
        if show_progress:
            _print_progress(idx, len(batches), batch[-1][0])
    
    if show_progress:
        sys.stderr.write("\n")
        sys.stderr.flush()
    
    # Apply classifications
    merged, reclassified, dropped = _apply_classifications(entities, all_decisions)
    
    return RefineResult(
        merged=merged,
        reclassified=reclassified,
        dropped=dropped,
        errors=errors,
        batches_completed=completed,
        batches_total=len(batches),
        cancelled=cancelled,
    )


# Swarm-specific helper (novel)
def refine_with_swarm_consensus(
    entities: dict[str, dict[str, Any]],
    corpus_text: str,
    providers: list[LLMProvider],
    show_progress: bool = True,
) -> RefineResult:
    """Refine entities using multiple LLM providers for consensus.
    
    Novel feature: Multi-provider consensus for higher confidence.
    
    Args:
        entities: Entity dict
        corpus_text: Source text
        providers: List of LLM providers (2-3 recommended)
        show_progress: Show progress
        
    Returns:
        RefineResult with consensus classifications
    """
    if not providers:
        raise ValueError("At least one provider required")
    
    # Refine with each provider
    all_results: list[RefineResult] = []
    
    for i, provider in enumerate(providers, 1):
        if show_progress:
            print(f"\n  Provider {i}/{len(providers)}: {provider.name}")
        
        result = refine_entities(
            entities,
            corpus_text,
            provider,
            show_progress=show_progress,
        )
        all_results.append(result)
    
    # Aggregate results by consensus
    entity_votes: dict[str, dict[str, int]] = {}  # entity_id -> {type: count}
    
    for result in all_results:
        for entity_id, entity_info in result.merged.items():
            if entity_id not in entity_votes:
                entity_votes[entity_id] = {}
            
            entity_type = entity_info.get("type", "unknown")
            entity_votes[entity_id][entity_type] = entity_votes[entity_id].get(entity_type, 0) + 1
    
    # Build consensus entities
    consensus_entities: dict[str, dict[str, Any]] = {}
    reclassified = 0
    dropped = 0
    
    for entity_id, votes in entity_votes.items():
        # Get consensus type (most votes)
        consensus_type = max(votes, key=votes.get)
        vote_count = votes[consensus_type]
        confidence = vote_count / len(providers)
        
        # Get original entity
        original = entities.get(entity_id, {})
        
        # Check if reclassified
        if original.get("type") != consensus_type:
            reclassified += 1
        
        # Build consensus entity
        consensus_entities[entity_id] = {
            **original,
            "type": consensus_type,
            "source": "swarm_consensus",
            "confidence": confidence,
            "votes": votes,
            "providers": len(providers),
        }
    
    # Aggregate errors
    all_errors = []
    for result in all_results:
        all_errors.extend(result.errors)
    
    return RefineResult(
        merged=consensus_entities,
        reclassified=reclassified,
        dropped=dropped,
        errors=all_errors,
        batches_completed=sum(r.batches_completed for r in all_results),
        batches_total=sum(r.batches_total for r in all_results),
        cancelled=any(r.cancelled for r in all_results),
    )
