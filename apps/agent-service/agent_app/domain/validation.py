"""Jerarquía de departamentos. Un proyecto es válido cuando una persona verifica los doce."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Department:
    agent_id: str
    phase: int
    requires: tuple[str, ...]


DEPARTMENTS: tuple[Department, ...] = (
    Department("requirements-engineer", 1, ()),
    Department("regulations", 1, ()),
    Department("electrical-design", 2, ("requirements-engineer", "regulations")),
    Department("electrical-calculation", 2, ("electrical-design",)),
    Department("cad-unifilar", 2, ("electrical-calculation",)),
    Department("equipment", 2, ("electrical-calculation",)),
    Department("measurement-engineer", 3, ("cad-unifilar", "equipment")),
    Department("budget-engineer", 3, ("measurement-engineer",)),
    Department("documentation", 4, ("cad-unifilar", "budget-engineer")),
    Department("technical-qa", 5, ("documentation",)),
    Department("revision-impact", 5, ("documentation",)),
    Department("chief-engineer", 6, ("technical-qa", "revision-impact")),
)

BY_ID = {item.agent_id: item for item in DEPARTMENTS}

PENDING = "pending"
APPROVED = "approved"
REJECTED = "rejected"
OUTDATED = "outdated"


def blockers(agent_id: str, statuses: dict[str, str]) -> list[str]:
    return [item for item in BY_ID[agent_id].requires if statuses.get(item) != APPROVED]


def downstream(agent_id: str) -> set[str]:
    found: set[str] = set()
    frontier = {agent_id}
    while frontier:
        current = frontier.pop()
        for item in DEPARTMENTS:
            if current in item.requires and item.agent_id not in found:
                found.add(item.agent_id)
                frontier.add(item.agent_id)
    return found


def project_valid(statuses: dict[str, str]) -> bool:
    return all(statuses.get(item.agent_id) == APPROVED for item in DEPARTMENTS)
