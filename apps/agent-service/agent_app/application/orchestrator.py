"""Orquestador: convierte una instrucción en tareas, las ejecuta por niveles y guarda resultados.

Los especialistas trabajan sobre una instantánea del PEM tomada al lanzar la orquestación. El
token del usuario no viaja a las tareas en segundo plano.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from uuid import uuid4

from ixentia_obs import get_logger
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from agent_app.application import records
from agent_app.application.knowledge import KnowledgeBase
from agent_app.application.specialists import SPECIALISTS, SpecialistOutput, TaskContext
from agent_app.domain import validation as rules
from agent_app.domain.contracts import AgentResult, ArtifactRef
from agent_app.infrastructure.models import AgentArtifact, AgentRun, AgentTask, ChangeProposal, Orchestration

LOG = get_logger("agent-service")
MAX_TASKS = 20
MAX_ACTIVE_PER_TENANT = 3
TASK_TIMEOUT_S = 30
MAX_ATTEMPTS = 2
MAX_ARTIFACT_BYTES = 2_000_000
ACTIVE = {"queued", "running"}
INTENTS: tuple[tuple[str, tuple[str, ...], tuple[str, ...]], ...] = (
    ("normativa", ("normativa", "itc", "rebt", "reglamento"), ("regulations",)),
    (
        "calculo",
        ("calcul", "seccion", "sección", "caida", "caída", "protecci"),
        ("electrical-design", "electrical-calculation", "technical-qa"),
    ),
    ("cad", ("unifilar", "plano", "cad", "dwg", "dxf"), ("cad-unifilar",)),
    (
        "presupuesto",
        ("presupuesto", "medicion", "medición", "bc3", "menfis"),
        ("measurement-engineer", "budget-engineer"),
    ),
    ("documentacion", ("memoria", "documenta"), ("documentation",)),
    ("qa", ("qa", "revisa", "incoheren", "comprueba"), ("technical-qa",)),
    ("impacto", ("impacto", "cambio"), ("revision-impact",)),
)
ACCEPTANCE = {
    "electrical-calculation": ["Cada circuito con potencia y longitud tiene sección propuesta o verificada."],
    "technical-qa": ["Toda incoherencia grave aparece como hallazgo bloqueante o error."],
    "chief-engineer": ["El veredicto refleja los bloqueos de QA y las verificaciones pendientes."],
}


@dataclass(frozen=True)
class Plan:
    intent: str
    agents: list[str]


def classify(instruction: str, requested: list[str] | None = None) -> Plan:
    order = [item.agent_id for item in rules.DEPARTMENTS]
    if requested:
        chosen = {agent for agent in requested if agent in SPECIALISTS}
        return Plan("manual", [agent for agent in order if agent in chosen])
    lowered = instruction.lower()
    for intent, words, agents in INTENTS:
        if any(word in lowered for word in words):
            return Plan(intent, [agent for agent in order if agent in agents])
    return Plan("expediente_completo", order)


def _levels(agents: list[str]) -> list[list[str]]:
    selected = set(agents)

    def ancestors(agent_id: str) -> set[str]:
        found: set[str] = set()
        frontier = list(rules.BY_ID[agent_id].requires)
        while frontier:
            current = frontier.pop()
            if current not in found:
                found.add(current)
                frontier.extend(rules.BY_ID[current].requires)
        return found & selected

    done: set[str] = set()
    levels: list[list[str]] = []
    pending = list(agents)
    while pending:
        ready = [agent for agent in pending if ancestors(agent) <= done]
        if not ready:
            ready = pending[:]
        levels.append(ready)
        done.update(ready)
        pending = [agent for agent in pending if agent not in done]
    return levels


def _task_status(result: AgentResult) -> str:
    if result.status == "failed":
        return "failed"
    if result.status == "blocked":
        return "blocked"
    if result.status == "needs_input":
        return "waiting_for_input"
    return "proposed" if result.proposed_changes else "pending_review"


class Orchestrator:
    def __init__(self) -> None:
        self._running: dict[str, asyncio.Task] = {}

    async def create(
        self,
        session: AsyncSession,
        *,
        tenant_id: str,
        actor_id: str,
        project_id: str,
        instruction: str,
        requested: list[str] | None,
        pem_version: int,
    ) -> tuple[Orchestration, list[AgentTask]]:
        plan = classify(instruction, requested)
        if not plan.agents or len(plan.agents) > MAX_TASKS:
            raise ValueError("plan no valido")
        when = records.now()
        orchestration = Orchestration(
            id=str(uuid4()),
            tenant_id=tenant_id,
            project_id=project_id,
            actor_id=actor_id,
            instruction=instruction,
            intent=plan.intent,
            plan=plan.agents,
            status="queued",
            pem_version=pem_version,
            limits={
                "max_tasks": MAX_TASKS,
                "task_timeout_s": TASK_TIMEOUT_S,
                "max_attempts": MAX_ATTEMPTS,
                "budget_tokens": 0,
            },
            created_at=when,
            updated_at=when,
        )
        session.add(orchestration)
        tasks: dict[str, AgentTask] = {}
        for agent_id in plan.agents:
            parents = [item for item in rules.BY_ID[agent_id].requires if item in tasks]
            task = AgentTask(
                id=str(uuid4()),
                tenant_id=tenant_id,
                orchestration_id=orchestration.id,
                parent_task_id=tasks[parents[0]].id if parents else None,
                project_id=project_id,
                agent_id=agent_id,
                status="queued",
                input_refs=[f"pem:{project_id}@v{pem_version}", *(f"task:{tasks[item].id}" for item in parents)],
                expected_output_schema="AgentResult/1",
                acceptance_criteria=ACCEPTANCE.get(agent_id, ["Salida válida según el contrato AgentResult."]),
                attempts=0,
                max_attempts=MAX_ATTEMPTS,
                timeout_s=TASK_TIMEOUT_S,
                budget_limit=0,
                created_at=when,
            )
            tasks[agent_id] = task
            session.add(task)
        await session.commit()
        return orchestration, list(tasks.values())

    def start(
        self,
        factory: async_sessionmaker[AsyncSession],
        orchestration_id: str,
        tenant_id: str,
        pem: dict,
        changes: list[dict],
        kb: KnowledgeBase,
    ) -> None:
        task = asyncio.create_task(self._execute(factory, orchestration_id, tenant_id, pem, changes, kb))
        self._running[orchestration_id] = task
        task.add_done_callback(lambda _done: self._running.pop(orchestration_id, None))

    async def wait(self, orchestration_id: str) -> None:
        task = self._running.get(orchestration_id)
        if task is not None:
            await asyncio.gather(task, return_exceptions=True)

    def cancel(self, orchestration_id: str) -> None:
        task = self._running.get(orchestration_id)
        if task is not None:
            task.cancel()

    async def _execute(
        self,
        factory: async_sessionmaker[AsyncSession],
        orchestration_id: str,
        tenant_id: str,
        pem: dict,
        changes: list[dict],
        kb: KnowledgeBase,
    ) -> None:
        async with factory() as session:
            orchestration = await session.scalar(
                select(Orchestration).where(Orchestration.id == orchestration_id, Orchestration.tenant_id == tenant_id)
            )
            if orchestration is None or orchestration.status != "queued":
                return
            orchestration.status = "running"
            orchestration.updated_at = records.now()
            await session.commit()
            tasks = {
                item.agent_id: item
                for item in (
                    await session.scalars(select(AgentTask).where(AgentTask.orchestration_id == orchestration_id))
                ).all()
            }
            prior = await self._prior_results(session, tenant_id, orchestration.project_id)
            failed: set[str] = set()
            try:
                for level in _levels(list(orchestration.plan)):
                    await session.refresh(orchestration)
                    if orchestration.status == "cancelled":
                        break
                    statuses = {
                        name: row.status
                        for name, row in (
                            await records.project_rows(session, tenant_id, orchestration.project_id)
                        ).items()
                    }
                    runnable = []
                    for agent_id in level:
                        task = tasks[agent_id]
                        if any(item in failed for item in rules.BY_ID[agent_id].requires):
                            task.status = "blocked"
                            task.error = "Una tarea de la que depende ha fallado."
                            task.finished_at = records.now()
                            failed.add(agent_id)
                            continue
                        task.status = "running"
                        task.started_at = records.now()
                        runnable.append(task)
                    await session.commit()
                    outputs = await asyncio.gather(
                        *(
                            self._run_task(task, orchestration.project_id, pem, changes, kb, prior, statuses)
                            for task in runnable
                        )
                    )
                    for task, output in zip(runnable, outputs, strict=True):
                        if output is None:
                            failed.add(task.agent_id)
                            continue
                        await self._store(session, orchestration, task, output)
                        prior[task.agent_id] = output.result
                    await session.commit()
                await session.refresh(orchestration)
                if orchestration.status != "cancelled":
                    orchestration.status = "failed" if failed and len(failed) == len(tasks) else "completed"
            except asyncio.CancelledError:
                orchestration.status = "cancelled"
                raise
            finally:
                for task in tasks.values():
                    if task.status in {"queued", "running"}:
                        task.status = "cancelled" if orchestration.status == "cancelled" else "failed"
                        task.finished_at = records.now()
                orchestration.updated_at = records.now()
                await session.commit()
                LOG.info("orchestration %s %s", orchestration_id, orchestration.status)

    async def _prior_results(self, session: AsyncSession, tenant_id: str, project_id: str) -> dict[str, AgentResult]:
        rows = (
            await session.scalars(
                select(AgentRun)
                .where(AgentRun.tenant_id == tenant_id, AgentRun.project_id == project_id)
                .order_by(AgentRun.created_at.desc())
                .limit(100)
            )
        ).all()
        found: dict[str, AgentResult] = {}
        for row in rows:
            if row.agent_id in found or row.output.get("provider_mode") != "deterministic":
                continue
            try:
                found[row.agent_id] = AgentResult.model_validate(row.output)
            except ValidationError:
                continue
        return found

    async def _run_task(
        self,
        task: AgentTask,
        project_id: str,
        pem: dict,
        changes: list[dict],
        kb: KnowledgeBase,
        prior: dict[str, AgentResult],
        statuses: dict[str, str],
    ) -> SpecialistOutput | None:
        specialist = SPECIALISTS[task.agent_id]
        context = TaskContext(
            task_id=task.id,
            project_id=project_id,
            pem=pem,
            kb=kb,
            prior=dict(prior),
            statuses=statuses,
            changes=changes,
        )
        while task.attempts < task.max_attempts:
            task.attempts += 1
            try:
                return await asyncio.wait_for(asyncio.to_thread(specialist, context), timeout=task.timeout_s)
            except asyncio.TimeoutError:
                task.error = "Tiempo agotado."
            except (ValueError, KeyError, TypeError, ValidationError) as exc:
                task.error = f"Error interno ({type(exc).__name__})."
                LOG.warning("task %s %s fallo", task.id, task.agent_id)
        task.status = "failed"
        task.finished_at = records.now()
        return None

    async def _store(
        self, session: AsyncSession, orchestration: Orchestration, task: AgentTask, output: SpecialistOutput
    ) -> None:
        when = records.now()
        refs = []
        for payload in output.files:
            size = len(payload.content.encode("utf-8"))
            if size > MAX_ARTIFACT_BYTES:
                output.result.warnings.append(f"{payload.name} supera el tamaño máximo y no se guarda.")
                continue
            artifact = AgentArtifact(
                id=str(uuid4()),
                tenant_id=orchestration.tenant_id,
                project_id=orchestration.project_id,
                orchestration_id=orchestration.id,
                task_id=task.id,
                agent_id=task.agent_id,
                name=payload.name,
                kind=payload.kind,
                media_type=payload.media_type,
                connector=payload.connector,
                connector_mode=payload.connector_mode,
                content=payload.content,
                size=size,
                pem_version=orchestration.pem_version,
                created_at=when,
            )
            session.add(artifact)
            refs.append(
                ArtifactRef(
                    id=artifact.id,
                    name=artifact.name,
                    kind=artifact.kind,
                    media_type=artifact.media_type,
                    connector=artifact.connector,
                    connector_mode=payload.connector_mode,  # type: ignore[arg-type]
                    size=size,
                )
            )
        result = output.result.model_copy(update={"artifacts": refs})
        run = AgentRun(
            id=str(uuid4()),
            tenant_id=orchestration.tenant_id,
            agent_id=task.agent_id,
            actor_id=orchestration.actor_id,
            project_id=orchestration.project_id,
            output=result.model_dump(mode="json"),
            created_at=when,
        )
        session.add(run)
        await records.register_run(
            session, orchestration.tenant_id, orchestration.project_id, task.agent_id, run.id, when
        )
        for change in result.proposed_changes:
            previous = (
                await session.scalars(
                    select(ChangeProposal).where(
                        ChangeProposal.tenant_id == orchestration.tenant_id,
                        ChangeProposal.project_id == orchestration.project_id,
                        ChangeProposal.target_id == change.target_id,
                        ChangeProposal.field == change.field,
                        ChangeProposal.status == "proposed",
                    )
                )
            ).all()
            for item in previous:
                item.status = "superseded"
            session.add(
                ChangeProposal(
                    id=str(uuid4()),
                    tenant_id=orchestration.tenant_id,
                    project_id=orchestration.project_id,
                    orchestration_id=orchestration.id,
                    task_id=task.id,
                    agent_id=task.agent_id,
                    requested_by=orchestration.actor_id,
                    operation=change.operation,
                    target_id=change.target_id,
                    target_label=change.target_label,
                    field=change.field,
                    before={change.field: change.before},
                    after={change.field: change.after},
                    reason=change.reason,
                    risk=change.risk,
                    affected=change.affected_deliverables,
                    evidence=[f"run:{run.id}", f"pem:v{orchestration.pem_version}"],
                    base_version=orchestration.pem_version,
                    status="proposed",
                    created_at=when,
                )
            )
        task.run_id = run.id
        task.summary = result.summary
        task.status = _task_status(result)
        task.finished_at = when


ORCHESTRATOR = Orchestrator()
