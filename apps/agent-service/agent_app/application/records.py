"""Estado de validación por departamento, compartido por ejecuciones manuales y orquestadas."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agent_app.domain import validation as rules
from agent_app.infrastructure.models import AgentValidation


def now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


async def project_rows(session: AsyncSession, tenant_id: str, project_id: str) -> dict[str, AgentValidation]:
    rows = (
        await session.scalars(
            select(AgentValidation).where(
                AgentValidation.tenant_id == tenant_id, AgentValidation.project_id == project_id
            )
        )
    ).all()
    return {row.agent_id: row for row in rows}


def invalidate_downstream(
    rows: dict[str, AgentValidation], agent_id: str, when: datetime, *, include_pending: bool = False
) -> list[str]:
    changed = []
    states = {rules.APPROVED, rules.PENDING} if include_pending else {rules.APPROVED}
    for name in rules.downstream(agent_id):
        row = rows.get(name)
        if row is not None and row.status in states:
            row.status = rules.OUTDATED
            row.updated_at = when
            changed.append(name)
    return changed


async def register_run(
    session: AsyncSession, tenant_id: str, project_id: str, agent_id: str, run_id: str, when: datetime
) -> None:
    rows = await project_rows(session, tenant_id, project_id)
    current = rows.get(agent_id)
    if current is None:
        session.add(
            AgentValidation(
                id=str(uuid4()),
                tenant_id=tenant_id,
                project_id=project_id,
                agent_id=agent_id,
                run_id=run_id,
                status=rules.PENDING,
                reviewer_id=None,
                comment=None,
                updated_at=when,
            )
        )
    else:
        current.run_id = run_id
        current.status = rules.PENDING
        current.reviewer_id = None
        current.comment = None
        current.updated_at = when
    invalidate_downstream(rows, agent_id, when)
