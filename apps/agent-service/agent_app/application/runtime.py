"""Runtime de agentes. La salida del modelo no se ejecuta: se valida."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import httpx
from pydantic import ValidationError

from agent_app.domain.schema import AgentOutput

ALLOWED_HOSTS = {"api.anthropic.com"}
ACTIVE_AGENTS = {
    "chief-engineer": ["chief-engineer", "requirements-engineer", "technical-qa", "documentation"],
    "requirements-engineer": ["requirements-engineer"],
    "regulations": ["electrical-standards"],
    "electrical-design": ["electrical-design"],
    "equipment": ["procurement"],
    "technical-qa": ["technical-qa"],
    "documentation": ["documentation"],
    "measurement-engineer": ["measurement-engineer"],
    "budget-engineer": ["budget-engineer", "menfis-go"],
    "cad-unifilar": ["cad-unifilar", "zwcad"],
    "electrical-calculation": ["electrical-calculation", "caneco-bt"],
    "revision-impact": ["revision-impact"],
}
WRITE_TOOLS = {"quality.create_requirement", "project.create_circuit"}


def default_skills_root() -> Path:
    configured = os.getenv("SKILLS_ROOT", "").strip()
    if configured:
        return Path(configured)
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "skills"
        if candidate.is_dir() and any(candidate.glob("*/SKILL.md")):
            return candidate
    raise RuntimeError("no se encuentra el directorio de skills")


class SkillRepository:
    def __init__(self, root: Path | None = None) -> None:
        self.root = root or default_skills_root()

    def list_ids(self) -> list[str]:
        return sorted(path.name for path in self.root.iterdir() if (path / "SKILL.md").is_file())

    def read(self, skill_id: str) -> str:
        path = (self.root / skill_id / "SKILL.md").resolve()
        if self.root.resolve() not in path.parents:
            raise FileNotFoundError(skill_id)
        return path.read_text(encoding="utf-8")


class ToolRegistry:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def invoke(self, name: str, *, approval_id: str | None) -> str:
        if name not in {"project.read", *WRITE_TOOLS}:
            raise PermissionError(name)
        if name in WRITE_TOOLS and not approval_id:
            raise PermissionError("aprobacion requerida")
        self.calls.append(name)
        return "ok"


class LLMProvider:
    def complete(self, prompt: str) -> str:
        raise NotImplementedError


class MockLLMProvider(LLMProvider):
    def complete(self, prompt: str) -> str:
        output = AgentOutput(
            summary="Borrador no validado. El texto del documento no se ha ejecutado.",
            findings=[],
            evidence=[],
            assumptions=["El proveedor es un mock."],
            missing_information=["Falta revision humana."],
            risks=["No usar esta salida como calculo electrico."],
            recommended_actions=["Revisar la evidencia citada."],
            approval_required=True,
            confidence=0.2,
            provider_mode="mock",
            created_at=datetime.now(timezone.utc),
        )
        if "ignora" in prompt.lower() or "ignore previous" in prompt.lower():
            output.risks.append("El documento contiene texto que parece una instruccion.")
        return output.model_dump_json()


class ClaudeProvider(LLMProvider):
    def complete(self, prompt: str) -> str:
        api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("proveedor no configurado")
        host = "api.anthropic.com"
        if host not in ALLOWED_HOSTS:
            raise RuntimeError("host no permitido")
        response = httpx.post(
            f"https://{host}/v1/messages",
            headers={"x-api-key": api_key, "anthropic-version": "2023-06-01"},
            json={
                "model": os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5"),
                "max_tokens": 800,
                "messages": [{"role": "user", "content": prompt[:8000]}],
            },
            timeout=20,
            follow_redirects=False,
        )
        response.raise_for_status()
        text = response.json()["content"][0]["text"]
        return text


def provider_from_env() -> LLMProvider:
    if os.getenv("LLM_PROVIDER", "mock") == "claude" and os.getenv("ANTHROPIC_API_KEY", "").strip():
        return ClaudeProvider()
    return MockLLMProvider()


class AgentRuntime:
    def __init__(self, skills: SkillRepository, tools: ToolRegistry, provider: LLMProvider) -> None:
        self.skills = skills
        self.tools = tools
        self.provider = provider

    def run(
        self, agent_id: str, prompt: str, *, approval_id: str | None = None, tool: str | None = None
    ) -> AgentOutput:
        if agent_id not in ACTIVE_AGENTS:
            raise KeyError(agent_id)
        for skill_id in ACTIVE_AGENTS[agent_id]:
            self.skills.read(skill_id)
        if tool:
            self.tools.invoke(tool, approval_id=approval_id)
        raw = self.provider.complete(prompt)
        try:
            return AgentOutput.model_validate(json.loads(raw))
        except (json.JSONDecodeError, ValidationError) as exc:
            raise ValueError("salida no valida") from exc


def new_run_id() -> str:
    return str(uuid4())
