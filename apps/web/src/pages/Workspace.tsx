import { useQueryClient } from "@tanstack/react-query";
import { Bot, ChevronRight, CircleStop, FolderTree, Send, Sparkles } from "lucide-react";
import { useEffect, useState } from "react";
import {
  ArtifactList,
  ArtifactViewer,
  CitationList,
  NormativaSearch,
  ProposalReview,
  TASK_VIEW,
} from "../components/EngineeringPanels";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { Card } from "../components/ui/card";
import { Progress } from "../components/ui/progress";
import { api, type AgentTask, type Finding, type Orchestration } from "../lib/api";
import { agentName } from "../lib/format";
import { useOrchestration, useOrchestrations, usePem, useProjects, useProposals, useRuns } from "../lib/queries";
import { cn } from "../lib/utils";
import { ProjectSelect } from "./Department";

type Tab = "tasks" | "changes" | "artifact" | "normativa";

const TABS: { id: Tab; label: string }[] = [
  { id: "tasks", label: "Tareas" },
  { id: "changes", label: "Cambios" },
  { id: "artifact", label: "Artefacto" },
  { id: "normativa", label: "Normativa" },
];

const QUICK = [
  "Prepara el expediente completo",
  "Revisa el cálculo de secciones y caídas de tensión",
  "Genera el presupuesto y la exportación a Menfis",
  "Dibuja el unifilar",
];

const SEVERITY_TONE: Record<Finding["severity"], "slate" | "amber" | "red" | "blue"> = {
  info: "slate",
  warning: "amber",
  error: "red",
  blocking: "red",
};

const RUNNING = new Set(["queued", "running"]);

export function WorkspacePage({ projectId, onProject }: { projectId: string; onProject: (id: string) => void }) {
  const projects = useProjects();
  const orchestrations = useOrchestrations(projectId);
  const [selected, setSelected] = useState("");
  const [tab, setTab] = useState<Tab>("tasks");
  const [artifact, setArtifact] = useState("");
  const current = selected || orchestrations.data?.[0]?.id || "";

  useEffect(() => {
    setSelected("");
    setArtifact("");
  }, [projectId]);

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow">Workspace de ingeniería</p>
          <h1 className="mt-1 text-3xl font-semibold text-white">Workspace IA</h1>
          <p className="mt-1 max-w-2xl text-sm text-mist">
            Pide trabajo al orquestador, revisa lo que cada agente propone y acepta solo lo que des por bueno.
          </p>
        </div>
        <ProjectSelect projects={projects.data ?? []} value={projectId} onChange={onProject} />
      </div>
      {projectId ? (
        <div className="grid gap-4 xl:grid-cols-[260px_minmax(0,1fr)_360px]">
          <Explorer
            projectId={projectId}
            artifact={artifact}
            onArtifact={(id) => {
              setArtifact(id);
              setTab("artifact");
            }}
          />
          <Card className="min-w-0">
            <div className="flex gap-1 border-b border-edge px-3 pt-3">
              {TABS.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setTab(item.id)}
                  className={cn(
                    "rounded-t-lg px-4 py-2 text-sm",
                    tab === item.id ? "bg-deep text-white shadow-[inset_0_-2px_0_#00A8FF]" : "text-mist hover:text-white",
                  )}
                >
                  {item.label}
                </button>
              ))}
            </div>
            {tab === "tasks" ? <TaskBoard orchestrationId={current} /> : null}
            {tab === "changes" ? (
              <div className="p-4">
                <ProposalReview projectId={projectId} />
              </div>
            ) : null}
            {tab === "artifact" ? <ArtifactViewer id={artifact} /> : null}
            {tab === "normativa" ? (
              <div className="p-4">
                <NormativaSearch />
              </div>
            ) : null}
          </Card>
          <AiPanel
            projectId={projectId}
            orchestrations={orchestrations.data ?? []}
            current={current}
            onSelect={(id) => {
              setSelected(id);
              setTab("tasks");
            }}
          />
        </div>
      ) : (
        <Card className="p-6 text-sm text-mist">No hay proyectos todavía.</Card>
      )}
    </section>
  );
}

function Explorer({
  projectId,
  artifact,
  onArtifact,
}: {
  projectId: string;
  artifact: string;
  onArtifact: (id: string) => void;
}) {
  const pem = usePem(projectId);
  const [open, setOpen] = useState<Record<string, boolean>>({});
  const data = pem.data;
  return (
    <Card className="p-4">
      <p className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-wider text-mist">
        <FolderTree className="h-3.5 w-3.5" /> Explorador
      </p>
      {data ? (
        <>
          <div className="mt-3 rounded-lg border border-edge bg-deep px-3 py-2">
            <p className="font-mono text-xs text-electric">{data.project.code}</p>
            <p className="text-sm text-white">{data.project.name}</p>
            <p className="mt-1 text-[11px] text-mist">
              PEM v{data.project.pem_version ?? 1} · {data.project.building_use || "uso sin definir"}
            </p>
          </div>
          <p className="mt-4 text-[10px] font-semibold uppercase tracking-[0.14em] text-mist">Modelo (PEM)</p>
          <ul className="mt-1 space-y-0.5">
            {data.boards.map((board) => {
              const circuits = data.circuits.filter((item) => item.board_id === board.id);
              const expanded = open[board.id] ?? true;
              return (
                <li key={board.id}>
                  <button
                    type="button"
                    className="flex w-full items-center gap-1.5 rounded-md px-1.5 py-1 text-left text-xs text-slate-200 hover:bg-panel"
                    onClick={() => setOpen((state) => ({ ...state, [board.id]: !expanded }))}
                  >
                    <ChevronRight className={cn("h-3.5 w-3.5 text-mist transition-transform", expanded && "rotate-90")} />
                    <span className="font-mono text-electric">{board.tag}</span>
                    <span className="truncate">{board.name}</span>
                  </button>
                  {expanded ? (
                    <ul className="ml-5 border-l border-edge pl-2">
                      {circuits.map((item) => (
                        <li key={item.id} className="flex items-center justify-between gap-2 py-0.5 text-[11px]">
                          <span className="truncate text-slate-300">
                            <span className="mr-1 font-mono text-ai">{item.tag}</span>
                            {item.description}
                          </span>
                          <span className="whitespace-nowrap font-mono text-mist">
                            {item.section_mm2 ? `${item.section_mm2}` : "?"}mm² · {item.protection_a ?? "?"}A
                          </span>
                        </li>
                      ))}
                    </ul>
                  ) : null}
                </li>
              );
            })}
          </ul>
        </>
      ) : (
        <p className="mt-3 text-xs text-mist">{pem.isError ? "No se puede leer el PEM." : "Cargando…"}</p>
      )}
      <p className="mt-4 text-[10px] font-semibold uppercase tracking-[0.14em] text-mist">Artefactos</p>
      <div className="mt-1">
        <ArtifactList projectId={projectId} selected={artifact} onSelect={onArtifact} />
      </div>
    </Card>
  );
}

function TaskBoard({ orchestrationId }: { orchestrationId: string }) {
  const orchestration = useOrchestration(orchestrationId);
  const runs = useRuns();
  const client = useQueryClient();
  const [focus, setFocus] = useState("");
  const data = orchestration.data;

  useEffect(() => {
    if (data && !RUNNING.has(data.status)) {
      ["runs", "validations", "artifacts", "proposals", "tasks"].forEach((key) =>
        client.invalidateQueries({ queryKey: [key] }),
      );
    }
  }, [data?.status, client, data]);

  if (!orchestrationId) {
    return <p className="p-5 text-sm text-mist">Todavía no hay orquestaciones. Escribe una instrucción en el panel IA.</p>;
  }
  if (!data) {
    return <p className="p-5 text-sm text-mist">Cargando…</p>;
  }
  const done = data.tasks.filter((item) => !RUNNING.has(item.status)).length;
  const task = data.tasks.find((item) => item.id === focus);
  const run = task?.run_id ? (runs.data ?? []).find((item) => item.id === task.run_id) : undefined;
  return (
    <div className="p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm text-white">«{data.instruction}»</p>
          <p className="text-[11px] text-mist">
            Intención {data.intent} · PEM v{data.pem_version} · {data.tasks.length} tareas
          </p>
        </div>
        <Badge tone={TASK_VIEW[data.status]?.tone ?? "slate"} pulse={RUNNING.has(data.status)}>
          {TASK_VIEW[data.status]?.text ?? data.status}
        </Badge>
      </div>
      <Progress className="mt-3" value={(done / Math.max(data.tasks.length, 1)) * 100} tone="green" />
      <div className="mt-4 grid gap-2 md:grid-cols-2 2xl:grid-cols-3">
        {data.tasks.map((item) => (
          <TaskCard key={item.id} task={item} active={item.id === focus} onClick={() => setFocus(item.id === focus ? "" : item.id)} />
        ))}
      </div>
      {task ? (
        <div className="mt-4 rounded-lg border border-edge bg-deep p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="flex items-center gap-2 text-sm font-semibold text-white">
              <Bot className="h-4 w-4 text-ai" /> {agentName(task.agent_id)}
            </p>
            <p className="text-[11px] text-mist">
              Intentos {task.attempts}/{task.max_attempts} · límite {task.timeout_s} s
            </p>
          </div>
          <p className="mt-1 text-[11px] text-mist">Criterio de aceptación: {task.acceptance_criteria.join(" ")}</p>
          {task.error ? <p className="mt-2 text-sm text-fault">{task.error}</p> : null}
          {run ? (
            <div className="mt-3 space-y-3">
              <p className="text-sm text-slate-200">{run.output.summary}</p>
              {(run.output.blocking_issues ?? []).length > 0 ? (
                <ul className="space-y-1">
                  {(run.output.blocking_issues ?? []).map((line) => (
                    <li key={line} className="text-xs text-fault">
                      Bloqueo: {line}
                    </li>
                  ))}
                </ul>
              ) : null}
              <ul className="space-y-1">
                {run.output.findings.slice(0, 20).map((item, index) =>
                  typeof item === "string" ? (
                    <li key={index} className="text-xs text-slate-300">
                      · {item}
                    </li>
                  ) : (
                    <li key={index} className="flex items-start gap-2 text-xs text-slate-300">
                      <Badge tone={SEVERITY_TONE[item.severity]}>{item.severity}</Badge>
                      <span>{item.message}</span>
                    </li>
                  ),
                )}
              </ul>
              {(run.output.open_questions ?? []).map((line) => (
                <p key={line} className="text-xs text-risk">
                  Pregunta: {line}
                </p>
              ))}
              {(run.output.citations ?? []).length > 0 ? <CitationList citations={(run.output.citations ?? []).slice(0, 4)} /> : null}
              {(run.output.warnings ?? []).map((line) => (
                <p key={line} className="text-[11px] text-mist">
                  Aviso: {line}
                </p>
              ))}
            </div>
          ) : null}
        </div>
      ) : (
        <p className="mt-4 text-xs text-mist">Pulsa una tarea para abrir la ventana del agente.</p>
      )}
    </div>
  );
}

function TaskCard({ task, active, onClick }: { task: AgentTask; active: boolean; onClick: () => void }) {
  const view = TASK_VIEW[task.status] ?? { text: task.status, tone: "slate" as const };
  return (
    <button
      type="button"
      onClick={onClick}
      className={cn(
        "rounded-lg border bg-deep p-3 text-left transition-colors",
        active ? "border-electric shadow-glow" : "border-edge hover:border-electric/60",
      )}
    >
      <div className="flex items-center justify-between gap-2">
        <p className="text-sm font-medium text-white">{agentName(task.agent_id)}</p>
        <Badge tone={view.tone} pulse={task.status === "running"}>
          {view.text}
        </Badge>
      </div>
      <p className="mt-1.5 line-clamp-2 text-xs text-mist">{task.summary ?? task.error ?? "Esperando a sus dependencias."}</p>
    </button>
  );
}

function AiPanel({
  projectId,
  orchestrations,
  current,
  onSelect,
}: {
  projectId: string;
  orchestrations: Orchestration[];
  current: string;
  onSelect: (id: string) => void;
}) {
  const client = useQueryClient();
  const proposals = useProposals(projectId);
  const [instruction, setInstruction] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const open = (proposals.data ?? []).filter((item) => item.status === "proposed").length;

  const send = async (text: string) => {
    setBusy(true);
    setError("");
    try {
      const created = await api<Orchestration>("/api/v1/agents/orchestrations", {
        method: "POST",
        body: JSON.stringify({ project_id: projectId, instruction: text }),
      });
      setInstruction("");
      await client.invalidateQueries({ queryKey: ["orchestrations", projectId] });
      onSelect(created.id);
    } catch {
      setError("El orquestador no ha aceptado la petición. Puede haber demasiadas en curso o falta de permisos.");
    } finally {
      setBusy(false);
    }
  };

  const cancel = async (id: string) => {
    try {
      await api(`/api/v1/agents/orchestrations/${id}/cancel`, { method: "POST" });
    } finally {
      await client.invalidateQueries({ queryKey: ["orchestrations", projectId] });
      await client.invalidateQueries({ queryKey: ["orchestration", id] });
    }
  };

  return (
    <Card className="flex flex-col p-4">
      <div className="flex items-center gap-3">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-raised shadow-glow">
          <Sparkles className="h-4 w-4 text-ai" />
        </div>
        <div>
          <p className="text-sm font-semibold text-white">Orquestador</p>
          <p className="text-[11px] text-mist">12 agentes · deterministas · {open} propuestas abiertas</p>
        </div>
      </div>
      <div className="mt-4 max-h-[460px] flex-1 space-y-3 overflow-y-auto pr-1">
        {[...orchestrations].reverse().map((item) => {
          const view = TASK_VIEW[item.status] ?? { text: item.status, tone: "slate" as const };
          return (
            <div key={item.id} className="space-y-1.5">
              <p className="ml-8 rounded-lg rounded-tr-sm bg-electric/15 px-3 py-2 text-sm text-white">{item.instruction}</p>
              <button
                type="button"
                onClick={() => onSelect(item.id)}
                className={cn(
                  "mr-8 block w-[calc(100%-2rem)] rounded-lg rounded-tl-sm border px-3 py-2 text-left text-xs",
                  item.id === current ? "border-electric bg-deep" : "border-edge bg-deep hover:border-electric/60",
                )}
              >
                <span className="flex items-center justify-between gap-2">
                  <span className="text-slate-200">
                    Plan: {item.plan.length} agentes ({item.intent})
                  </span>
                  <Badge tone={view.tone} pulse={RUNNING.has(item.status)}>
                    {view.text}
                  </Badge>
                </span>
                <span className="mt-1 block text-mist">{item.plan.map(agentName).join(" → ")}</span>
              </button>
              {RUNNING.has(item.status) ? (
                <button type="button" className="ml-1 flex items-center gap-1 text-[11px] text-fault hover:underline" onClick={() => cancel(item.id)}>
                  <CircleStop className="h-3 w-3" /> Cancelar
                </button>
              ) : null}
            </div>
          );
        })}
        {orchestrations.length === 0 ? (
          <p className="text-sm text-mist">Escribe qué necesitas. El orquestador decide qué agentes intervienen y en qué orden.</p>
        ) : null}
      </div>
      <div className="mt-3 flex flex-wrap gap-1.5">
        {QUICK.map((text) => (
          <button
            key={text}
            type="button"
            disabled={busy}
            onClick={() => send(text)}
            className="rounded-full border border-edge px-2.5 py-1 text-[11px] text-slate-300 hover:border-electric hover:text-white disabled:opacity-50"
          >
            {text}
          </button>
        ))}
      </div>
      <form
        className="mt-3"
        onSubmit={(event) => {
          event.preventDefault();
          if (instruction.trim().length >= 3) {
            void send(instruction.trim());
          }
        }}
      >
        <textarea
          className="field h-20 resize-none text-sm"
          maxLength={2000}
          placeholder="Ej.: revisa las caídas de tensión del cuadro general"
          value={instruction}
          onChange={(event) => setInstruction(event.target.value)}
        />
        <Button className="mt-2 w-full" type="submit" disabled={busy || instruction.trim().length < 3}>
          <Send className="h-4 w-4" /> Enviar al orquestador
        </Button>
      </form>
      {error ? <p className="mt-2 text-sm text-fault">{error}</p> : null}
      <p className="mt-3 text-[11px] leading-4 text-mist">
        Caneco, ZWCAD y Menfis no están conectados: sus ficheros son mock y van marcados como tal.
      </p>
    </Card>
  );
}
