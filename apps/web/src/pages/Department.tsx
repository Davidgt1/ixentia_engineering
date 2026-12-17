import { FileText } from "lucide-react";
import { useEffect, useRef, useState, type PointerEvent as ReactPointerEvent } from "react";
import { AcceptWork, proposalsFor } from "../components/AcceptWork";
import { AssistantPanel } from "../components/AssistantPanel";
import { Markdown } from "../components/Markdown";
import { Badge } from "../components/ui/badge";
import { Card } from "../components/ui/card";
import type { Project } from "../lib/api";
import {
  PART_BY_ID,
  WORK_VIEW,
  runningAgents,
  statusMap,
  workSignal,
  type PartId,
} from "../lib/departments";
import { lightingCircuitTags, partDocument } from "../lib/projectDocument";
import { useArtifacts, useOrchestrations, usePem, useProjects, useProposals, useValidations } from "../lib/queries";
import { cn } from "../lib/utils";

const ASSISTANT_WIDTH_KEY = "ixentia.assistant-width";
const ASSISTANT_MIN = 320;

function readAssistantWidth(): number {
  const saved = Number(sessionStorage.getItem(ASSISTANT_WIDTH_KEY));
  return Number.isFinite(saved) && saved >= ASSISTANT_MIN ? saved : 480;
}

export function DepartmentPage({
  id,
  projectId,
  onProject,
}: {
  id: PartId;
  projectId: string;
  onProject: (id: string) => void;
}) {
  const part = PART_BY_ID[id];
  const projects = useProjects();
  const pem = usePem(projectId, 3000);
  const orchestrations = useOrchestrations(projectId);
  const validations = useValidations();
  const proposals = useProposals(projectId, 3000);
  const splitRef = useRef<HTMLDivElement>(null);
  const [selected, setSelected] = useState("");
  const [assistantWidth, setAssistantWidth] = useState(readAssistantWidth);
  const [desktop, setDesktop] = useState(false);
  const current = selected || orchestrations.data?.[0]?.id || "";
  const lightTags = lightingCircuitTags(pem.data);
  const openWork = proposalsFor(id, part.agents, proposals.data ?? [], lightTags);
  const signal = workSignal(
    statusMap(validations.data ?? [], projectId),
    part,
    runningAgents(orchestrations.data ?? []),
    openWork.length,
  );
  const view = WORK_VIEW[signal];

  useEffect(() => {
    const media = window.matchMedia("(min-width: 1280px)");
    const apply = () => setDesktop(media.matches);
    apply();
    media.addEventListener("change", apply);
    return () => media.removeEventListener("change", apply);
  }, []);

  useEffect(() => {
    setSelected("");
  }, [projectId, id]);

  const limitWidth = (value: number) => {
    const total = splitRef.current?.getBoundingClientRect().width ?? 1200;
    return Math.round(Math.min(Math.max(value, ASSISTANT_MIN), Math.max(ASSISTANT_MIN, total - 360)));
  };
  const storeWidth = (value: number) => {
    const next = limitWidth(value);
    sessionStorage.setItem(ASSISTANT_WIDTH_KEY, String(next));
    return next;
  };
  const resizeAssistant = (event: ReactPointerEvent<HTMLDivElement>) => {
    event.preventDefault();
    const handle = event.currentTarget;
    handle.setPointerCapture(event.pointerId);
    document.documentElement.dataset.resizing = "1";
    document.documentElement.classList.add("is-col-resize");
    const originX = event.clientX;
    const origin = assistantWidth;
    const move = (ev: PointerEvent) => setAssistantWidth(limitWidth(origin - (ev.clientX - originX)));
    const stop = () => {
      delete document.documentElement.dataset.resizing;
      document.documentElement.classList.remove("is-col-resize");
      handle.removeEventListener("pointermove", move);
      handle.removeEventListener("pointerup", stop);
      handle.removeEventListener("pointercancel", stop);
      setAssistantWidth((currentWidth) => storeWidth(currentWidth));
    };
    handle.addEventListener("pointermove", move);
    handle.addEventListener("pointerup", stop);
    handle.addEventListener("pointercancel", stop);
  };

  return (
    <section className="flex min-h-0 w-full flex-1 flex-col">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div>
            <p className="eyebrow">Parte del expediente</p>
            <h1 className="text-xl font-semibold text-white">{part.name}</h1>
          </div>
          <Badge tone={view.tone} pulse={signal === "working"}>
            {view.text}
          </Badge>
        </div>
        <ProjectSelect projects={projects.data ?? []} value={projectId} onChange={onProject} />
      </div>
      {projectId ? (
        <div ref={splitRef} className={cn("flex min-h-0 w-full flex-1 items-stretch", desktop ? "flex-row" : "flex-col gap-3")}>
          <Card className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
            <AcceptWork
              projectId={projectId}
              part={id}
              agents={part.agents}
              proposals={proposals.data ?? []}
              lightTags={lightTags}
            />
            <PartFile part={id} projectId={projectId} />
          </Card>
          {desktop ? (
            <div
              role="separator"
              tabIndex={0}
              aria-orientation="vertical"
              aria-label="Ajustar anchura del asistente"
              className="sash group relative z-20 w-1 shrink-0"
              onPointerEnter={() => document.documentElement.classList.add("is-col-resize")}
              onPointerLeave={() => {
                if (!document.documentElement.dataset.resizing) {
                  document.documentElement.classList.remove("is-col-resize");
                }
              }}
              onPointerDown={resizeAssistant}
            >
              <span className="pointer-events-none absolute inset-y-0 left-1/2 w-px -translate-x-1/2 bg-edge transition-all group-hover:w-0.5 group-hover:bg-electric" />
            </div>
          ) : null}
          <div className={cn("flex min-h-0 shrink-0 flex-col self-stretch", desktop ? "" : "min-h-[28rem]")} style={desktop ? { width: assistantWidth } : undefined}>
            <AssistantPanel
              projectId={projectId}
              scope={id}
              intake={pem.data ? pem.data.circuits.length === 0 || (pem.data.premises?.pending.length ?? 0) > 0 : false}
              pending={pem.data?.premises?.pending ?? []}
              ready={Boolean(pem.data)}
              orchestrations={orchestrations.data ?? []}
              current={current}
              onSelect={setSelected}
            />
          </div>
        </div>
      ) : (
        <Card className="p-6 text-sm text-mist">Este workspace todavía no tiene expediente.</Card>
      )}
    </section>
  );
}

function PartFile({ part, projectId }: { part: PartId; projectId: string }) {
  const pem = usePem(projectId, 3000);
  const proposals = useProposals(projectId, 3000);
  const artifacts = useArtifacts(projectId, 3000);
  const text = pem.data ? partDocument(part, pem.data, proposals.data ?? [], artifacts.data ?? []) : "";
  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex items-center gap-2 border-b border-edge px-4 py-2">
        <FileText className="h-3.5 w-3.5 text-electric" />
        <p className="font-mono text-xs text-electric">proyecto.md</p>
      </div>
      {pem.isError ? (
        <p className="p-4 text-sm text-mist">No se puede leer el proyecto.</p>
      ) : (
        <div className="min-h-0 flex-1 overflow-auto bg-deep px-8 py-6">
          {text ? <Markdown document source={text} /> : <p className="text-sm text-mist">Cargando…</p>}
        </div>
      )}
    </div>
  );
}

export function ProjectSelect({
  projects,
  value,
  onChange,
}: {
  projects: Project[];
  value: string;
  onChange: (id: string) => void;
}) {
  return (
    <label className="text-sm text-mist">
      Proyecto
      <select className="field mt-1.5 w-auto min-w-72" value={value} onChange={(event) => onChange(event.target.value)}>
        {projects.map((project) => (
          <option key={project.id} value={project.id}>
            {project.code} · {project.name}
          </option>
        ))}
      </select>
    </label>
  );
}
