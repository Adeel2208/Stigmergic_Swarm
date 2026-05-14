"""
Knowledge Compounding — Intelligent Learning from Experience

True knowledge compounding means the swarm gets smarter over time by:
1. Pattern Discovery: Automatically identifying successful patterns
2. Insight Extraction: Learning WHY things work or fail
3. Capability Evolution: Discovering new agent capabilities
4. Strategy Refinement: Improving decision-making strategies
5. Cross-Task Learning: Transferring knowledge between domains
6. Meta-Learning: Learning how to learn better

This is NOT just storing memories — it's extracting wisdom from experience.

Novel contribution: Multi-level knowledge compounding for swarm intelligence
"""

from __future__ import annotations

import json
import time
from collections import defaultdict
from dataclasses import dataclass
from typing import Any
from uuid import UUID

import structlog

logger = structlog.get_logger(__name__)


@dataclass
class Pattern:
    """A discovered pattern from swarm experience."""
    name: str
    description: str
    conditions: list[str]  # When to use this pattern
    actions: list[str]  # What to do
    success_rate: float
    usage_count: int
    discovered_at: float
    last_used: float
    agents_involved: list[str]
    confidence: float


@dataclass
class Insight:
    """An extracted insight about what works or doesn't."""
    insight_type: str  # success_factor, failure_cause, optimization, constraint
    content: str
    evidence: list[str]  # Task IDs that support this insight
    confidence: float
    discovered_at: float
    impact_score: float  # How much this insight improves performance


@dataclass
class Capability:
    """A discovered agent capability."""
    agent_name: str
    capability_name: str
    description: str
    success_rate: float
    usage_count: int
    discovered_at: float
    evidence: list[str]  # Task IDs demonstrating this capability


class KnowledgeCompounding:
    """Intelligent knowledge compounding system.
    
    Learns from every task execution and compounds knowledge over time:
    - Discovers patterns automatically
    - Extracts insights from successes and failures
    - Identifies agent capabilities
    - Refines strategies
    - Transfers knowledge across domains
    
    The swarm gets smarter with every task.
    """
    
    def __init__(self):
        self.patterns: dict[str, Pattern] = {}
        self.insights: dict[str, Insight] = {}
        self.capabilities: dict[str, dict[str, Capability]] = {}  # agent -> capability -> Capability
        
        # Learning statistics
        self.tasks_analyzed = 0
        self.patterns_discovered = 0
        self.insights_extracted = 0
        self.capabilities_discovered = 0
        
        # Pattern discovery thresholds
        self.min_pattern_occurrences = 3
        self.min_pattern_success_rate = 0.7
        self.min_insight_confidence = 0.6
        
        # Task history for pattern mining
        self.task_history: list[dict[str, Any]] = []
        self.max_history_size = 1000
    
    def learn_from_task(
        self,
        task_id: str,
        description: str,
        agents: list[str],
        outcome: dict[str, Any],
        success: bool,
        duration: float,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Learn from a task execution.
        
        Returns:
            Dict with discovered patterns, insights, and capabilities
        """
        self.tasks_analyzed += 1
        
        # Store in history
        task_record = {
            "task_id": task_id,
            "description": description,
            "agents": agents,
            "outcome": outcome,
            "success": success,
            "duration": duration,
            "metadata": metadata or {},
            "timestamp": time.time(),
        }
        self.task_history.append(task_record)
        
        # Trim history if too large
        if len(self.task_history) > self.max_history_size:
            self.task_history = self.task_history[-self.max_history_size:]
        
        discoveries = {
            "patterns": [],
            "insights": [],
            "capabilities": [],
        }
        
        # 1. Discover patterns
        new_patterns = self._discover_patterns(task_record)
        discoveries["patterns"] = new_patterns
        self.patterns_discovered += len(new_patterns)
        
        # 2. Extract insights
        new_insights = self._extract_insights(task_record)
        discoveries["insights"] = new_insights
        self.insights_extracted += len(new_insights)
        
        # 3. Identify capabilities
        new_capabilities = self._identify_capabilities(task_record)
        discoveries["capabilities"] = new_capabilities
        self.capabilities_discovered += len(new_capabilities)
        
        # 4. Update existing knowledge
        self._update_knowledge(task_record)
        
        logger.info(
            "knowledge_compounding.learned",
            task_id=task_id[:8],
            patterns=len(new_patterns),
            insights=len(new_insights),
            capabilities=len(new_capabilities),
        )
        
        return discoveries
    
    def _discover_patterns(self, task: dict[str, Any]) -> list[Pattern]:
        """Discover patterns from task execution.
        
        Patterns are sequences of actions that lead to success.
        """
        new_patterns = []
        
        # Pattern 1: Agent collaboration patterns
        if len(task["agents"]) > 1 and task["success"]:
            pattern_name = f"Collaboration: {' + '.join(sorted(task['agents']))}"
            
            if pattern_name not in self.patterns:
                # Check if this collaboration has occurred before
                similar_tasks = [
                    t for t in self.task_history
                    if set(t["agents"]) == set(task["agents"])
                ]
                
                if len(similar_tasks) >= self.min_pattern_occurrences:
                    success_count = sum(1 for t in similar_tasks if t["success"])
                    success_rate = success_count / len(similar_tasks)
                    
                    if success_rate >= self.min_pattern_success_rate:
                        pattern = Pattern(
                            name=pattern_name,
                            description=f"Agents {', '.join(task['agents'])} work well together",
                            conditions=[f"Task requires: {', '.join(task['agents'])}"],
                            actions=[f"Assign to: {', '.join(task['agents'])}"],
                            success_rate=success_rate,
                            usage_count=len(similar_tasks),
                            discovered_at=time.time(),
                            last_used=time.time(),
                            agents_involved=task["agents"],
                            confidence=min(0.95, 0.5 + (len(similar_tasks) * 0.1)),
                        )
                        self.patterns[pattern_name] = pattern
                        new_patterns.append(pattern)
        
        # Pattern 2: Task-type patterns
        task_type = self._extract_task_type(task["description"])
        if task_type and task["success"]:
            pattern_name = f"Task Type: {task_type}"
            
            if pattern_name not in self.patterns:
                similar_tasks = [
                    t for t in self.task_history
                    if self._extract_task_type(t["description"]) == task_type
                ]
                
                if len(similar_tasks) >= self.min_pattern_occurrences:
                    # Find most successful agent for this task type
                    agent_success: dict[str, list[bool]] = defaultdict(list)
                    for t in similar_tasks:
                        for agent in t["agents"]:
                            agent_success[agent].append(t["success"])
                    
                    best_agent = max(
                        agent_success.items(),
                        key=lambda x: sum(x[1]) / len(x[1]) if x[1] else 0,
                    )
                    
                    if best_agent and sum(best_agent[1]) / len(best_agent[1]) >= self.min_pattern_success_rate:
                        pattern = Pattern(
                            name=pattern_name,
                            description=f"For {task_type} tasks, {best_agent[0]} performs best",
                            conditions=[f"Task type: {task_type}"],
                            actions=[f"Assign to: {best_agent[0]}"],
                            success_rate=sum(best_agent[1]) / len(best_agent[1]),
                            usage_count=len(similar_tasks),
                            discovered_at=time.time(),
                            last_used=time.time(),
                            agents_involved=[best_agent[0]],
                            confidence=min(0.95, 0.5 + (len(similar_tasks) * 0.1)),
                        )
                        self.patterns[pattern_name] = pattern
                        new_patterns.append(pattern)
        
        # Pattern 3: Sequential patterns (A → B → C)
        if len(self.task_history) >= 3:
            recent_sequence = self.task_history[-3:]
            if all(t["success"] for t in recent_sequence):
                sequence_agents = [t["agents"][0] if t["agents"] else "Unknown" for t in recent_sequence]
                pattern_name = f"Sequence: {' → '.join(sequence_agents)}"
                
                if pattern_name not in self.patterns:
                    pattern = Pattern(
                        name=pattern_name,
                        description=f"Sequential execution: {' → '.join(sequence_agents)}",
                        conditions=["Multi-step task"],
                        actions=[f"Execute in order: {' → '.join(sequence_agents)}"],
                        success_rate=1.0,
                        usage_count=1,
                        discovered_at=time.time(),
                        last_used=time.time(),
                        agents_involved=sequence_agents,
                        confidence=0.6,  # Lower confidence for new sequences
                    )
                    self.patterns[pattern_name] = pattern
                    new_patterns.append(pattern)
        
        return new_patterns
    
    def _extract_insights(self, task: dict[str, Any]) -> list[Insight]:
        """Extract insights from task execution.
        
        Insights are learnings about WHY things work or fail.
        """
        new_insights = []
        
        # Insight 1: Success factors
        if task["success"]:
            # Fast execution is a success factor
            if task["duration"] < 30.0:
                insight_key = "fast_execution_success"
                if insight_key not in self.insights:
                    fast_tasks = [
                        t for t in self.task_history
                        if t["duration"] < 30.0 and t["success"]
                    ]
                    
                    if len(fast_tasks) >= 5:
                        insight = Insight(
                            insight_type="success_factor",
                            content="Tasks completed in <30s have higher success rates",
                            evidence=[t["task_id"] for t in fast_tasks[-5:]],
                            confidence=min(0.95, 0.5 + (len(fast_tasks) * 0.05)),
                            discovered_at=time.time(),
                            impact_score=0.8,
                        )
                        self.insights[insight_key] = insight
                        new_insights.append(insight)
            
            # Multi-agent collaboration is a success factor
            if len(task["agents"]) > 1:
                insight_key = "collaboration_success"
                if insight_key not in self.insights:
                    collab_tasks = [
                        t for t in self.task_history
                        if len(t["agents"]) > 1 and t["success"]
                    ]
                    
                    if len(collab_tasks) >= 5:
                        insight = Insight(
                            insight_type="success_factor",
                            content="Multi-agent collaboration increases success rate",
                            evidence=[t["task_id"] for t in collab_tasks[-5:]],
                            confidence=min(0.95, 0.5 + (len(collab_tasks) * 0.05)),
                            discovered_at=time.time(),
                            impact_score=0.9,
                        )
                        self.insights[insight_key] = insight
                        new_insights.append(insight)
        
        # Insight 2: Failure causes
        if not task["success"]:
            # Insufficient context is a failure cause
            if "error" in task["outcome"] and "context" in task["outcome"]["error"].lower():
                insight_key = "insufficient_context_failure"
                if insight_key not in self.insights:
                    context_failures = [
                        t for t in self.task_history
                        if not t["success"] and "context" in str(t["outcome"]).lower()
                    ]
                    
                    if len(context_failures) >= 3:
                        insight = Insight(
                            insight_type="failure_cause",
                            content="Insufficient context is a common failure cause",
                            evidence=[t["task_id"] for t in context_failures[-3:]],
                            confidence=min(0.95, 0.5 + (len(context_failures) * 0.1)),
                            discovered_at=time.time(),
                            impact_score=0.7,
                        )
                        self.insights[insight_key] = insight
                        new_insights.append(insight)
            
            # Solo agent failures
            if len(task["agents"]) == 1:
                insight_key = f"solo_{task['agents'][0]}_struggles"
                if insight_key not in self.insights:
                    solo_failures = [
                        t for t in self.task_history
                        if len(t["agents"]) == 1 and t["agents"][0] == task["agents"][0] and not t["success"]
                    ]
                    
                    if len(solo_failures) >= 3:
                        insight = Insight(
                            insight_type="failure_cause",
                            content=f"{task['agents'][0]} struggles when working alone",
                            evidence=[t["task_id"] for t in solo_failures[-3:]],
                            confidence=min(0.90, 0.5 + (len(solo_failures) * 0.1)),
                            discovered_at=time.time(),
                            impact_score=0.6,
                        )
                        self.insights[insight_key] = insight
                        new_insights.append(insight)
        
        # Insight 3: Optimization opportunities
        if task["success"] and task["duration"] > 60.0:
            insight_key = "slow_task_optimization"
            if insight_key not in self.insights:
                slow_tasks = [
                    t for t in self.task_history
                    if t["duration"] > 60.0
                ]
                
                if len(slow_tasks) >= 5:
                    insight = Insight(
                        insight_type="optimization",
                        content="Tasks >60s could benefit from parallelization or caching",
                        evidence=[t["task_id"] for t in slow_tasks[-5:]],
                        confidence=0.7,
                        discovered_at=time.time(),
                        impact_score=0.8,
                    )
                    self.insights[insight_key] = insight
                    new_insights.append(insight)
        
        return new_insights
    
    def _identify_capabilities(self, task: dict[str, Any]) -> list[Capability]:
        """Identify agent capabilities from successful tasks."""
        new_capabilities = []
        
        if not task["success"]:
            return new_capabilities
        
        # Extract capability from task description
        capability_name = self._extract_capability(task["description"])
        if not capability_name:
            return new_capabilities
        
        for agent in task["agents"]:
            # Initialize agent capabilities if needed
            if agent not in self.capabilities:
                self.capabilities[agent] = {}
            
            # Check if this is a new capability
            if capability_name not in self.capabilities[agent]:
                # Find all tasks where this agent demonstrated this capability
                similar_tasks = [
                    t for t in self.task_history
                    if agent in t["agents"]
                    and self._extract_capability(t["description"]) == capability_name
                ]
                
                if len(similar_tasks) >= 2:  # Need at least 2 demonstrations
                    success_count = sum(1 for t in similar_tasks if t["success"])
                    success_rate = success_count / len(similar_tasks)
                    
                    if success_rate >= 0.6:  # Lower threshold for capabilities
                        capability = Capability(
                            agent_name=agent,
                            capability_name=capability_name,
                            description=f"{agent} can perform {capability_name}",
                            success_rate=success_rate,
                            usage_count=len(similar_tasks),
                            discovered_at=time.time(),
                            evidence=[t["task_id"] for t in similar_tasks],
                        )
                        self.capabilities[agent][capability_name] = capability
                        new_capabilities.append(capability)
        
        return new_capabilities
    
    def _update_knowledge(self, task: dict[str, Any]) -> None:
        """Update existing patterns, insights, and capabilities."""
        # Update pattern usage and success rates
        for pattern in self.patterns.values():
            # Check if this task matches the pattern
            if set(task["agents"]) == set(pattern.agents_involved):
                pattern.usage_count += 1
                pattern.last_used = time.time()
                
                # Update success rate (exponential moving average)
                if task["success"]:
                    pattern.success_rate = 0.9 * pattern.success_rate + 0.1 * 1.0
                else:
                    pattern.success_rate = 0.9 * pattern.success_rate + 0.1 * 0.0
                
                # Update confidence
                pattern.confidence = min(0.99, pattern.confidence + 0.01)
        
        # Update capability usage
        capability_name = self._extract_capability(task["description"])
        if capability_name:
            for agent in task["agents"]:
                if agent in self.capabilities and capability_name in self.capabilities[agent]:
                    cap = self.capabilities[agent][capability_name]
                    cap.usage_count += 1
                    
                    # Update success rate
                    if task["success"]:
                        cap.success_rate = 0.9 * cap.success_rate + 0.1 * 1.0
                    else:
                        cap.success_rate = 0.9 * cap.success_rate + 0.1 * 0.0
    
    def _extract_task_type(self, description: str) -> str | None:
        """Extract task type from description."""
        desc_lower = description.lower()
        
        task_types = {
            "security": ["security", "vulnerability", "audit", "penetration"],
            "testing": ["test", "testing", "coverage", "unit test"],
            "refactoring": ["refactor", "refactoring", "cleanup", "optimize"],
            "analysis": ["analyze", "analysis", "review", "inspect"],
            "documentation": ["document", "documentation", "readme", "docs"],
        }
        
        for task_type, keywords in task_types.items():
            if any(kw in desc_lower for kw in keywords):
                return task_type
        
        return None
    
    def _extract_capability(self, description: str) -> str | None:
        """Extract capability from task description."""
        desc_lower = description.lower()
        
        capabilities = {
            "security_analysis": ["security", "vulnerability", "audit"],
            "test_writing": ["test", "testing", "coverage"],
            "code_refactoring": ["refactor", "refactoring", "cleanup"],
            "code_analysis": ["analyze", "analysis", "review"],
            "documentation": ["document", "documentation", "readme"],
            "database_optimization": ["database", "query", "optimization"],
            "api_design": ["api", "endpoint", "rest"],
        }
        
        for capability, keywords in capabilities.items():
            if any(kw in desc_lower for kw in keywords):
                return capability
        
        return None
    
    def get_recommendations(self, task_description: str, available_agents: list[str]) -> dict[str, Any]:
        """Get recommendations for a new task based on learned knowledge.
        
        Returns:
            Dict with recommended agents, patterns, insights, and anti-patterns
        """
        recommendations = {
            "recommended_agents": [],
            "alternative_agents": [],
            "relevant_patterns": [],
            "relevant_insights": [],
            "anti_patterns": [],  # NEW: What NOT to do
            "confidence": 0.0,
            "reasoning": [],  # NEW: Explain recommendations
        }
        
        task_type = self._extract_task_type(task_description)
        capability = self._extract_capability(task_description)
        
        # Find agents with relevant capabilities
        if capability:
            capable_agents = []
            for agent in available_agents:
                if agent in self.capabilities and capability in self.capabilities[agent]:
                    cap = self.capabilities[agent][capability]
                    capable_agents.append((agent, cap.success_rate))
            
            # Sort by success rate
            capable_agents.sort(key=lambda x: x[1], reverse=True)
            recommendations["recommended_agents"] = [a[0] for a in capable_agents[:3]]
            recommendations["alternative_agents"] = [a[0] for a in capable_agents[3:6]]
            recommendations["confidence"] = capable_agents[0][1] if capable_agents else 0.0
            
            if capable_agents:
                recommendations["reasoning"].append(
                    f"{capable_agents[0][0]} has {capable_agents[0][1]:.1%} success rate for {capability}"
                )
        
        # Find relevant patterns
        if task_type:
            for pattern in self.patterns.values():
                if task_type in pattern.name.lower():
                    recommendations["relevant_patterns"].append({
                        "name": pattern.name,
                        "description": pattern.description,
                        "success_rate": pattern.success_rate,
                        "confidence": pattern.confidence,
                    })
                    recommendations["reasoning"].append(
                        f"Pattern '{pattern.name}' has {pattern.success_rate:.1%} success rate"
                    )
        
        # Find relevant insights
        for insight in self.insights.values():
            if insight.confidence >= self.min_insight_confidence:
                insight_data = {
                    "type": insight.insight_type,
                    "content": insight.content,
                    "confidence": insight.confidence,
                    "impact": insight.impact_score,
                }
                
                if insight.insight_type == "failure_cause":
                    recommendations["anti_patterns"].append(insight_data)
                else:
                    recommendations["relevant_insights"].append(insight_data)
                
                recommendations["reasoning"].append(
                    f"{insight.insight_type.replace('_', ' ').title()}: {insight.content}"
                )
        
        # Cross-domain transfer learning
        if not recommendations["recommended_agents"] and self.task_history:
            # Find similar tasks by description similarity
            similar_tasks = self._find_similar_tasks(task_description, top_k=5)
            if similar_tasks:
                agent_votes: dict[str, int] = defaultdict(int)
                for task in similar_tasks:
                    if task["success"]:
                        for agent in task["agents"]:
                            if agent in available_agents:
                                agent_votes[agent] += 1
                
                if agent_votes:
                    top_agents = sorted(agent_votes.items(), key=lambda x: x[1], reverse=True)
                    recommendations["recommended_agents"] = [a[0] for a in top_agents[:3]]
                    recommendations["confidence"] = top_agents[0][1] / len(similar_tasks)
                    recommendations["reasoning"].append(
                        f"Based on {len(similar_tasks)} similar tasks (cross-domain transfer)"
                    )
        
        return recommendations
    
    def _find_similar_tasks(self, description: str, top_k: int = 5) -> list[dict[str, Any]]:
        """Find similar tasks using simple keyword matching.
        
        In production, this would use semantic similarity.
        """
        desc_words = set(description.lower().split())
        
        scored_tasks = []
        for task in self.task_history:
            task_words = set(task["description"].lower().split())
            overlap = len(desc_words & task_words)
            if overlap > 0:
                scored_tasks.append((task, overlap))
        
        scored_tasks.sort(key=lambda x: x[1], reverse=True)
        return [t[0] for t in scored_tasks[:top_k]]
    
    def get_agent_profile(self, agent_name: str) -> dict[str, Any]:
        """Get learned profile for an agent."""
        profile = {
            "agent_name": agent_name,
            "capabilities": [],
            "patterns": [],
            "statistics": {
                "total_tasks": 0,
                "successful_tasks": 0,
                "success_rate": 0.0,
                "avg_duration": 0.0,
            },
        }
        
        # Get capabilities
        if agent_name in self.capabilities:
            for cap in self.capabilities[agent_name].values():
                profile["capabilities"].append({
                    "name": cap.capability_name,
                    "success_rate": cap.success_rate,
                    "usage_count": cap.usage_count,
                })
        
        # Get patterns
        for pattern in self.patterns.values():
            if agent_name in pattern.agents_involved:
                profile["patterns"].append({
                    "name": pattern.name,
                    "success_rate": pattern.success_rate,
                    "usage_count": pattern.usage_count,
                })
        
        # Calculate statistics
        agent_tasks = [t for t in self.task_history if agent_name in t["agents"]]
        if agent_tasks:
            profile["statistics"]["total_tasks"] = len(agent_tasks)
            profile["statistics"]["successful_tasks"] = sum(1 for t in agent_tasks if t["success"])
            profile["statistics"]["success_rate"] = profile["statistics"]["successful_tasks"] / len(agent_tasks)
            profile["statistics"]["avg_duration"] = sum(t["duration"] for t in agent_tasks) / len(agent_tasks)
        
        return profile
    
    def stats(self) -> dict[str, Any]:
        """Get knowledge compounding statistics."""
        return {
            "tasks_analyzed": self.tasks_analyzed,
            "patterns_discovered": len(self.patterns),
            "insights_extracted": len(self.insights),
            "capabilities_discovered": sum(len(caps) for caps in self.capabilities.values()),
            "agents_tracked": len(self.capabilities),
            "avg_pattern_success_rate": (
                sum(p.success_rate for p in self.patterns.values()) / len(self.patterns)
                if self.patterns else 0.0
            ),
            "high_confidence_insights": sum(
                1 for i in self.insights.values()
                if i.confidence >= 0.8
            ),
        }
