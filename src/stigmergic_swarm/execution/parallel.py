"""
Parallel execution primitives for StigmergicSwarm.

Provides three core patterns:
1. fan_out: Execute the same task on N agents concurrently.
2. ensemble: fan_out + aggregation (voting, ranking, consensus).
3. debate: Structured multi-round advocate-critic-judge pattern.

These primitives respect budget caps and short-circuit gracefully on errors.
"""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING, Any, Callable

import structlog

if TYPE_CHECKING:
    from ..agent.base import StigmergicAgent

logger = structlog.get_logger(__name__)


async def fan_out(
    task: dict[str, Any],
    agents: list["StigmergicAgent"],
    timeout: float | None = None,
) -> list[dict[str, Any]]:
    """Execute the same task on N agents concurrently.

    Args:
        task: Task payload (passed to each agent's execute() method).
        agents: List of agents to execute the task.
        timeout: Optional per-agent timeout in seconds.

    Returns:
        List of result dicts (one per agent). Failed executions return
        {"error": str, "agent": str}.
    """
    logger.info("fan_out.start", agents=len(agents))

    async def _execute_one(agent: "StigmergicAgent") -> dict[str, Any]:
        try:
            if timeout:
                result = await asyncio.wait_for(
                    agent.execute(task, context_traces=[]),
                    timeout=timeout,
                )
            else:
                result = await agent.execute(task, context_traces=[])
            return result
        except asyncio.TimeoutError:
            logger.warning("fan_out.timeout", agent=agent.name)
            return {"error": "timeout", "agent": agent.name}
        except Exception as exc:
            logger.error("fan_out.error", agent=agent.name, error=str(exc))
            return {"error": str(exc), "agent": agent.name}

    results = await asyncio.gather(*[_execute_one(a) for a in agents])
    logger.info("fan_out.complete", results=len(results))
    return list(results)


async def ensemble(
    task: dict[str, Any],
    agents: list["StigmergicAgent"],
    aggregator: Callable[[list[dict[str, Any]]], dict[str, Any]],
    timeout: float | None = None,
) -> dict[str, Any]:
    """Execute task on multiple agents and aggregate results.

    Args:
        task: Task payload.
        agents: List of agents to execute the task.
        aggregator: Function that takes list of results and returns aggregated result.
        timeout: Optional per-agent timeout in seconds.

    Returns:
        Aggregated result dict.

    Example aggregators:
        - majority_vote: Return most common result.
        - average_confidence: Average numeric confidence scores.
        - concatenate: Merge all text outputs.
    """
    logger.info("ensemble.start", agents=len(agents))
    results = await fan_out(task, agents, timeout)
    aggregated = aggregator(results)
    logger.info("ensemble.complete")
    return aggregated


async def debate(
    task: dict[str, Any],
    advocate: "StigmergicAgent",
    critic: "StigmergicAgent",
    judge: "StigmergicAgent",
    max_rounds: int = 3,
    timeout_per_turn: float | None = None,
) -> dict[str, Any]:
    """Structured multi-round debate: advocate proposes, critic challenges, judge decides.

    Args:
        task: Initial task payload.
        advocate: Agent that proposes solutions.
        critic: Agent that challenges proposals.
        judge: Agent that makes final decision.
        max_rounds: Maximum debate rounds.
        timeout_per_turn: Optional timeout per agent turn.

    Returns:
        Final judgment dict from the judge agent.
    """
    logger.info("debate.start", max_rounds=max_rounds)
    history: list[dict[str, Any]] = []

    for round_num in range(max_rounds):
        logger.debug("debate.round", round=round_num + 1)

        # Advocate proposes
        advocate_task = {**task, "history": history, "role": "advocate"}
        try:
            if timeout_per_turn:
                advocate_result = await asyncio.wait_for(
                    advocate.execute(advocate_task, context_traces=[]),
                    timeout=timeout_per_turn,
                )
            else:
                advocate_result = await advocate.execute(advocate_task, context_traces=[])
        except Exception as exc:
            logger.error("debate.advocate_error", error=str(exc))
            advocate_result = {"error": str(exc)}

        history.append({"agent": advocate.name, "role": "advocate", "output": advocate_result})

        # Critic challenges
        critic_task = {**task, "history": history, "role": "critic"}
        try:
            if timeout_per_turn:
                critic_result = await asyncio.wait_for(
                    critic.execute(critic_task, context_traces=[]),
                    timeout=timeout_per_turn,
                )
            else:
                critic_result = await critic.execute(critic_task, context_traces=[])
        except Exception as exc:
            logger.error("debate.critic_error", error=str(exc))
            critic_result = {"error": str(exc)}

        history.append({"agent": critic.name, "role": "critic", "output": critic_result})

    # Judge makes final decision
    judge_task = {**task, "history": history, "role": "judge"}
    try:
        if timeout_per_turn:
            judgment = await asyncio.wait_for(
                judge.execute(judge_task, context_traces=[]),
                timeout=timeout_per_turn,
            )
        else:
            judgment = await judge.execute(judge_task, context_traces=[])
    except Exception as exc:
        logger.error("debate.judge_error", error=str(exc))
        judgment = {"error": str(exc), "history": history}

    logger.info("debate.complete", rounds=len(history) // 2)
    return judgment


# ------------------------------------------------------------------
# Common aggregators for ensemble()
# ------------------------------------------------------------------


def majority_vote_aggregator(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Return the most common result (by string representation)."""
    from collections import Counter

    result_strs = [str(r) for r in results]
    most_common = Counter(result_strs).most_common(1)
    if not most_common:
        return {"error": "no results"}
    # Return the original dict that matches the most common string
    winner_str = most_common[0][0]
    for r in results:
        if str(r) == winner_str:
            return r
    return results[0]


def average_confidence_aggregator(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Average numeric 'confidence' field across results."""
    confidences = [r.get("confidence", 0.0) for r in results if "confidence" in r]
    if not confidences:
        return {"error": "no confidence scores"}
    avg = sum(confidences) / len(confidences)
    return {"confidence": avg, "source_count": len(confidences)}


def concatenate_aggregator(results: list[dict[str, Any]], key: str = "output") -> dict[str, Any]:
    """Concatenate text outputs from all results."""
    texts = [r.get(key, "") for r in results if key in r]
    return {key: "\n\n".join(texts), "source_count": len(texts)}
