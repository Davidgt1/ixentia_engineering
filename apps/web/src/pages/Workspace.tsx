import { FileText } from "lucide-react";
import { useEffect, useRef, useState, type PointerEvent as ReactPointerEvent } from "react";
import { AcceptWork } from "../components/AcceptWork";
import { AssistantPanel } from "../components/AssistantPanel";
import { Markdown } from "../components/Markdown";
import { Card } from "../components/ui/card";
import { DEPARTMENTS } from "../lib/departments";
import { projectDocument } from "../lib/projectDocument";
import { useArtifacts, useOrchestrations, usePem, useProjects, useProposals, useValidations } from "../lib/queries";
import { cn } from "../lib/utils";
import { ProjectSelect } from "./Department";

const ASSISTANT_WIDTH_KEY = "ixentia.assistant-width";
const ASSISTANT_MIN = 320;

function readAssistantWidth(): number {
  const saved = Number(sessionStorage.getItem(ASSISTANT_WIDTH_KEY));
  return Number.isFinite(saved) && saved >= ASSISTANT_MIN ? saved : 480;
}

export function WorkspacePage({ projectId, onProject }: { projectId: string; onProject: (id: string) => void }) {
  const projects = useProjects();
  const pem = usePem(projectId, 3000);
  const orchestrations = useOrchestrations(projectId);
  const splitRef = useRef<HTMLDivElement>(null);
  const [selected, setSelected] = useState("");
  const [assistantWidth, setAssistantWidth] = useState(readAssistantWidth);
  const [desktop, setDesktop] = useState(false);
  const current = selected || orchestrations.data?.[0]?.id || "";

  useEffect(() => {
    const media = window.matchMedia("(min-width: 1280px)");
    const apply = () => setDesktop(media.matches);
    apply();
    media.addEventListener("change", apply);
    return () => media.removeEventListener("change", apply);
  }, []);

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

  useEffect(() => {
    setSelected("");
  }, [projectId]);

  return (
    <section className="flex min-h-0 w-full flex-1 flex-col">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="eyebrow">Workspace de ingeniería</p>
          <h1 className="text-xl font-semibold text-white">Workspace IA</h1>
        </div>
        <ProjectSelect projects={projects.data ?? []} value={projectId} onChange={onProject} />
      </div>
      {projectId ? (
        <div ref={splitRef} className={cn("flex min-h-0 w-full flex-1 items-stretch", desktop ? "flex-row" : "flex-col gap-3")}>
          <Card className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
            <ProjectFile projectId={projectId} />
          </Card>
          {desktop ? (
            <div
              role="separator"
              tabIndex={0}
              aria-orientation="vertical"
              aria-label="Ajustar anchura del asistente"
              aria-valuemin={ASSISTANT_MIN}
              aria-valuenow={assistantWidth}
              className="sash group relative z-20 w-1 shrink-0"
              onPointerEnter={() => document.documentElement.classList.add("is-col-resize")}
              onPointerLeave={() => {
                if (!document.documentElement.dataset.resizing) {
                  document.documentElement.classList.remove("is-col-resize");
                }
              }}
              onPointerDown={resizeAssistant}
              onKeyDown={(event) => {
                const step = event.shiftKey ? 80 : 24;
                if (event.key === "ArrowLeft") {
                  event.preventDefault();
                  setAssistantWidth((currentWidth) => storeWidth(currentWidth + step));
                }
                if (event.key === "ArrowRight") {
                  event.preventDefault();
                  setAssistantWidth((currentWidth) => storeWidth(currentWidth - step));
                }
              }}
            >
              <span className="pointer-events-none absolute inset-y-0 left-1/2 w-px -translate-x-1/2 bg-edge transition-all group-hover:w-0.5 group-hover:bg-electric group-focus-visible:w-0.5 group-focus-visible:bg-electric" />
            </div>
          ) : null}
          <div className={cn("flex min-h-0 shrink-0 flex-col self-stretch", desktop ? "" : "min-h-[28rem]")} style={desktop ? { width: assistantWidth } : undefined}>
            <AssistantPanel
              projectId={projectId}
              scope="workspace"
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
        <Card className="p-6 text-sm text-mist">No hay proyectos todavía.</Card>
      )}
    </section>
  );
}

function ProjectFile({ projectId }: { projectId: string }) {
  const pem = usePem(projectId, 3000);
  const proposals = useProposals(projectId, 3000);
  const artifacts = useArtifacts(projectId, 3000);
  const validations = useValidations();
  const openAgents = DEPARTMENTS.map((item) => item.id).filter(
    (id) =>
      (proposals.data ?? []).some((item) => item.status === "proposed" && item.agent_id === id) ||
      (validations.data ?? []).some((item) => item.project_id === projectId && item.agent_id === id && item.status === "pending"),
  );
  const text = pem.data ? projectDocument(pem.data, proposals.data ?? [], artifacts.data ?? []) : "";
  const previous = useRef('');
  const [fresh, setFresh] = useState(false);

  useEffect(() => {
    if (!text || text === previous.current) {
      return;
    }
    const first = previous.current === '';
    previous.current = text;
    if (first) {
      return;
    }
    setFresh(true);
    const timer = window.setTimeout(() => setFresh(false), 1600);
    return () => window.clearTimeout(timer);
  }, [text]);

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-edge px-4 py-2">
        <p className="flex items-center gap-2 font-mono text-xs text-electric">
          <FileText className="h-3.5 w-3.5" /> proyecto.md
        </p>
        <p className="text-[11px] text-mist">
          {pem.data ? `PEM v${pem.data.project.pem_version ?? 1}` : "Cargando"}
          {fresh ? <span className="ml-2 text-ok">actualizado</span> : null}
        </p>
      </div>
      {openAgents.length > 0 ? (
        <AcceptWork projectId={projectId} part="workspace" agents={openAgents} proposals={proposals.data ?? []} multiple />
      ) : null}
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
