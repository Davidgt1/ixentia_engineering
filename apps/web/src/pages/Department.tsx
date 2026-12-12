import { useQueryClient } from "@tanstack/react-query";
import { Gauge, ShieldAlert } from "lucide-react";
import { lazy, Suspense, useState } from "react";
import { AgentPanel } from "../components/AgentPanel";
import { HorizontalBars } from "../components/charts";
import {
  ArtifactList,
  ArtifactViewer,
  CircuitTable,
  ConnectorStatus,
  NormativaSearch,
  ProposalReview,
} from "../components/EngineeringPanels";
import {
  ChangeList,
  DocumentsPanel,
  EquipmentTable,
  IssueList,
  RequirementList,
} from "../components/ProjectSections";
import { StatusMark } from "../components/StatusMark";
import { UnifilarDiagram } from "../components/UnifilarDiagram";
import { ValidationChain } from "../components/ValidationChain";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { Card, CardHeader } from "../components/ui/card";
import { Progress } from "../components/ui/progress";
import { api, type Circuit, type Project } from "../lib/api";
import {
  BY_ID,
  DEPARTMENTS,
  statusMap,
  verifiedCount,
  type DepartmentId,
} from "../lib/departments";
import { kilowatts } from "../lib/format";
import {
  useBoards,
  useChanges,
  useCircuits,
  useDeliverables,
  useEquipment,
  useIssues,
  useProjects,
  useRequirements,
  useValidations,
} from "../lib/queries";
import { BudgetPage } from "./Budget";

const SwitchgearScene = lazy(() => import("../components/SwitchgearScene"));

export function DepartmentPage({
  id,
  projectId,
  onProject,
  onDepartment,
}: {
  id: DepartmentId;
  projectId: string;
  onProject: (id: string) => void;
  onDepartment: (id: DepartmentId) => void;
}) {
  const department = BY_ID[id];
  const projects = useProjects();
  const Icon = department.icon;
  return (
    <section className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="flex items-start gap-4">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-gradient-to-br from-electric/30 to-ai/10 shadow-glow">
            <Icon className="h-6 w-6 text-ai" />
          </div>
          <div>
            <p className="eyebrow">Departamento de ingeniería</p>
            <h1 className="mt-1 text-3xl font-semibold text-white">{department.name}</h1>
            <p className="mt-1 max-w-2xl text-sm text-mist">{department.mission}</p>
          </div>
        </div>
        <ProjectSelect projects={projects.data ?? []} value={projectId} onChange={onProject} />
      </div>

      {projectId ? (
        <div className="grid gap-4 xl:grid-cols-[1fr_360px]">
          <div className="min-w-0 space-y-4">
            <Card className="p-5">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-mist">Qué comprueba el agente</p>
              <ul className="mt-3 grid gap-2 md:grid-cols-3">
                {department.checks.map((check) => (
                  <li key={check} className="rounded-lg border border-edge bg-deep px-3 py-2 text-sm text-slate-200">
                    {check}
                  </li>
                ))}
              </ul>
            </Card>
            <Work id={id} projectId={projectId} onDepartment={onDepartment} />
            <AgentFiles agentId={id} projectId={projectId} />
          </div>
          <div>
            <AgentPanel key={`${id}-${projectId}`} department={department} projectId={projectId} />
          </div>
        </div>
      ) : (
        <Card className="p-6 text-sm text-mist">No hay proyectos todavía.</Card>
      )}
    </section>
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

function Work({
  id,
  projectId,
  onDepartment,
}: {
  id: DepartmentId;
  projectId: string;
  onDepartment: (id: DepartmentId) => void;
}) {
  switch (id) {
    case "requirements-engineer":
      return <RequirementsWork projectId={projectId} />;
    case "regulations":
      return (
        <div className="space-y-4">
          <NormativaSearch />
        </div>
      );
    case "electrical-design":
      return (
        <div className="space-y-4">
          <CircuitTable projectId={projectId} />
          <ProposalReview projectId={projectId} />
        </div>
      );
    case "electrical-calculation":
      return (
        <div className="space-y-4">
          <CalculationWork projectId={projectId} />
          <CircuitTable projectId={projectId} />
          <ProposalReview projectId={projectId} />
        </div>
      );
    case "cad-unifilar":
      return <CadWork projectId={projectId} />;
    case "equipment":
      return <EquipmentWork projectId={projectId} />;
    case "measurement-engineer":
      return <MeasurementWork projectId={projectId} />;
    case "budget-engineer":
      return <BudgetPage projectId={projectId} />;
    case "documentation":
      return <DocumentationWork projectId={projectId} />;
    case "technical-qa":
      return <QaWork projectId={projectId} />;
    case "revision-impact":
      return <RevisionWork projectId={projectId} />;
    case "chief-engineer":
      return <ChiefWork projectId={projectId} onDepartment={onDepartment} />;
  }
}

const FILE_AGENTS = new Set<DepartmentId>([
  "electrical-calculation",
  "cad-unifilar",
  "measurement-engineer",
  "budget-engineer",
  "documentation",
]);

function AgentFiles({ agentId, projectId }: { agentId: DepartmentId; projectId: string }) {
  const [selected, setSelected] = useState("");
  if (!FILE_AGENTS.has(agentId)) {
    return null;
  }
  return (
    <Card className="overflow-hidden">
      <CardHeader title="Ficheros generados por el agente" subtitle="Última versión de cada fichero · los mock van marcados" />
      <div className="grid gap-0 lg:grid-cols-[260px_1fr]">
        <div className="border-edge p-3 lg:border-r">
          <ArtifactList projectId={projectId} agentId={agentId} selected={selected} onSelect={setSelected} />
        </div>
        <div className="min-w-0">
          <ArtifactViewer id={selected} />
        </div>
      </div>
    </Card>
  );
}

function EquipmentWork({ projectId }: { projectId: string }) {
  const equipment = useEquipment(projectId);
  return (
    <div className="space-y-4">
      <CircuitTable projectId={projectId} />
      <EquipmentTable rows={equipment.data ?? []} />
      <ConnectorStatus />
    </div>
  );
}

function RequirementsWork({ projectId }: { projectId: string }) {
  const requirements = useRequirements();
  const rows = (requirements.data ?? []).filter((item) => item.project_id === projectId);
  const approved = rows.filter((item) => item.status === "approved").length;
  const coverage = rows.length ? (approved / rows.length) * 100 : 0;
  return (
    <div className="space-y-4">
      <Card className="p-5">
        <div className="flex items-center justify-between text-sm">
          <span className="text-slate-200">Requisitos aprobados</span>
          <span className="font-mono text-white">
            {approved}/{rows.length}
          </span>
        </div>
        <Progress className="mt-3" value={coverage} tone={coverage === 100 ? "green" : "amber"} />
      </Card>
      <RequirementList rows={rows} />
    </div>
  );
}

function estimatedCurrent(circuit: Circuit): number {
  const factor = circuit.phases === 3 ? Math.sqrt(3) * circuit.voltage_v : circuit.voltage_v;
  return circuit.power_w / (factor * 0.9);
}

function CalculationWork({ projectId }: { projectId: string }) {
  const projects = useProjects();
  const boards = useBoards(projectId);
  const circuits = useCircuits(projectId);
  const [selected, setSelected] = useState<Circuit | null>(null);
  const [jobs, setJobs] = useState<{ mode: string; at: string }[]>([]);
  const [error, setError] = useState("");
  const project = (projects.data ?? []).find((item) => item.id === projectId);
  const rows = circuits.data ?? [];
  const board = selected ? (boards.data ?? []).find((item) => item.id === selected.board_id) : undefined;
  return (
    <div className="space-y-4">
      <div className="grid gap-4 2xl:grid-cols-[1fr_300px]">
        <UnifilarDiagram boards={boards.data ?? []} circuits={rows} height={440} onSelect={setSelected} />
        <Card className="p-5">
          <div className="flex items-center gap-2">
            <Gauge className="h-4 w-4 text-ai" />
            <h2 className="text-[15px] font-semibold text-white">Propiedades técnicas</h2>
          </div>
          {selected ? (
            <dl className="mt-4 space-y-2.5 text-sm">
              <Row label="Circuito" value={selected.tag} accent />
              <Row label="Descripción" value={selected.description} />
              <Row label="Cuadro" value={board ? board.tag : "—"} />
              <Row label="Tensión" value={`${selected.voltage_v} V · ${selected.phases}F`} />
              <Row label="Potencia" value={kilowatts(selected.power_w)} />
              <Row label="Longitud" value={`${selected.length_m} m`} />
              <Row
                label="Intensidad estimada"
                value={`${estimatedCurrent(selected).toLocaleString("es-ES", { maximumFractionDigits: 1 })} A`}
                accent
              />
              <p className="pt-2 text-xs leading-5 text-mist">
                Estimación con cos φ 0,9. No sustituye el cálculo de sección, caída de tensión ni selectividad.
              </p>
            </dl>
          ) : (
            <p className="mt-3 text-sm text-mist">Selecciona un circuito en el esquema para ver sus datos.</p>
          )}
        </Card>
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        <Card>
          <CardHeader title="Carga por circuito" subtitle="Potencia registrada en vatios" />
          <div className="px-2 pb-3">
            <HorizontalBars
              data={rows.map((c) => ({ name: `${c.tag} ${c.description.slice(0, 14)}`, value: c.power_w }))}
              unit="W"
              color="#32D5F5"
            />
          </div>
        </Card>
        <Card className="p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-[15px] font-semibold text-white">Caneco BT</h2>
            <Badge tone="amber">Mock</Badge>
          </div>
          <p className="mt-2 text-sm text-mist">
            Envía el expediente al conector simulado. La lista solo recuerda los trabajos de esta visita.
          </p>
          <Button
            className="mt-4"
            type="button"
            disabled={!project}
            onClick={async () => {
              if (!project) {
                return;
              }
              setError("");
              try {
                const body = await api<{ provider_mode: string }>("/api/v1/integrations/caneco/jobs", {
                  method: "POST",
                  body: JSON.stringify({ project_code: project.code }),
                });
                setJobs((current) => [
                  { mode: body.provider_mode, at: new Date().toLocaleTimeString("es-ES") },
                  ...current,
                ]);
              } catch {
                setError("La simulación no se ha podido lanzar.");
              }
            }}
          >
            Lanzar simulación
          </Button>
          {error ? <p className="mt-2 text-sm text-fault">{error}</p> : null}
          <ul className="mt-3 space-y-1.5">
            {jobs.map((job, index) => (
              <li key={`${job.at}-${index}`} className="flex items-center justify-between text-sm">
                <span className="font-mono text-electric">{project?.code}</span>
                <span className="text-mist">{job.at}</span>
                <Badge tone="amber">{job.mode}</Badge>
              </li>
            ))}
          </ul>
          <div className="mt-4 flex items-start gap-2 rounded-lg border border-risk/40 p-3 text-xs leading-5 text-mist">
            <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-risk" />
            Resultado no validado. No se usa para dimensionar secciones, protecciones ni selectividad.
          </div>
        </Card>
      </div>
    </div>
  );
}

function CadWork({ projectId }: { projectId: string }) {
  const boards = useBoards(projectId);
  const circuits = useCircuits(projectId);
  const [view, setView] = useState<"unifilar" | "3d">("unifilar");
  const orphan = (circuits.data ?? []).filter(
    (circuit) => !(boards.data ?? []).some((board) => board.id === circuit.board_id),
  );
  const empty = (boards.data ?? []).filter(
    (board) => !(circuits.data ?? []).some((circuit) => circuit.board_id === board.id),
  );
  return (
    <div className="space-y-4">
      <div className="flex gap-1 rounded-xl border border-edge bg-deep p-1">
        {(["unifilar", "3d"] as const).map((item) => (
          <button
            key={item}
            type="button"
            onClick={() => setView(item)}
            className={
              view === item
                ? "rounded-lg bg-panel px-3 py-2 text-sm text-white shadow-glow"
                : "rounded-lg px-3 py-2 text-sm text-mist hover:text-white"
            }
          >
            {item === "unifilar" ? "Esquema unifilar" : "Gemelo 3D"}
          </button>
        ))}
      </div>
      {view === "unifilar" ? (
        <UnifilarDiagram boards={boards.data ?? []} circuits={circuits.data ?? []} height={480} />
      ) : (
        <Suspense fallback={<div className="h-[460px] rounded-xl border border-edge bg-deep" />}>
          <SwitchgearScene boards={boards.data ?? []} circuits={circuits.data ?? []} />
        </Suspense>
      )}
      <Card className="p-5">
        <p className="text-[11px] font-semibold uppercase tracking-wider text-mist">Coherencia del esquema</p>
        <div className="mt-3 grid gap-3 md:grid-cols-3">
          <Figure label="Cuadros" value={String(boards.data?.length ?? 0)} />
          <Figure label="Circuitos sin cuadro" value={String(orphan.length)} warn={orphan.length > 0} />
          <Figure label="Cuadros sin circuitos" value={String(empty.length)} warn={empty.length > 0} />
        </div>
      </Card>
    </div>
  );
}

function MeasurementWork({ projectId }: { projectId: string }) {
  const circuits = useCircuits(projectId);
  const equipment = useEquipment(projectId);
  const rows = circuits.data ?? [];
  const total = rows.reduce((sum, item) => sum + item.length_m, 0);
  return (
    <div className="space-y-4">
      <div className="grid gap-4 xl:grid-cols-2">
        <Card>
          <CardHeader title="Longitud de línea" subtitle={`${total.toLocaleString("es-ES")} m en ${rows.length} circuitos`} />
          <div className="px-2 pb-3">
            <HorizontalBars
              data={rows.map((c) => ({ name: `${c.tag} ${c.description.slice(0, 14)}`, value: c.length_m }))}
              unit="m"
              color="#20D6A0"
            />
          </div>
        </Card>
        <Card className="overflow-hidden">
          <CardHeader title="Medición por circuito" />
          <table className="data-table mt-3">
            <thead>
              <tr>
                <th>Circuito</th>
                <th>Fases</th>
                <th className="text-right">Longitud</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((item) => (
                <tr key={item.id}>
                  <td>
                    <span className="mr-2 font-mono text-electric">{item.tag}</span>
                    {item.description}
                  </td>
                  <td className="font-mono">{item.phases}F</td>
                  <td className="text-right font-mono">{item.length_m} m</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      </div>
      <EquipmentTable rows={equipment.data ?? []} />
    </div>
  );
}

function DocumentationWork({ projectId }: { projectId: string }) {
  const deliverables = useDeliverables(projectId);
  return (
    <div className="space-y-4">
      <Card>
        <CardHeader title="Entregables" subtitle="Unifilar, memoria y medición" />
        <ul className="divide-y divide-edge/70 px-5 py-2">
          {(deliverables.data ?? []).map((item) => (
            <li key={item.id} className="flex items-center justify-between gap-3 py-3">
              <div>
                <p className="font-mono text-xs text-electric">
                  {item.code} · Rev. {item.revision}
                </p>
                <p className="text-sm text-slate-200">{item.name}</p>
              </div>
              <StatusMark value={item.status} />
            </li>
          ))}
          {(deliverables.data ?? []).length === 0 ? (
            <li className="py-5 text-sm text-mist">Sin entregables registrados.</li>
          ) : null}
        </ul>
      </Card>
      <DocumentsPanel projectId={projectId} />
    </div>
  );
}

function QaWork({ projectId }: { projectId: string }) {
  const issues = useIssues();
  const requirements = useRequirements();
  const open = (issues.data ?? []).filter((item) => item.project_id === projectId && item.status === "OPEN");
  const rows = (requirements.data ?? []).filter((item) => item.project_id === projectId);
  return (
    <div className="grid gap-4 xl:grid-cols-2">
      <IssueList rows={open} title="Inconsistencias detectadas" />
      <RequirementList rows={rows} />
    </div>
  );
}

function RevisionWork({ projectId }: { projectId: string }) {
  const changes = useChanges();
  return <ChangeList rows={(changes.data ?? []).filter((item) => item.project_id === projectId)} />;
}

function ChiefWork({ projectId, onDepartment }: { projectId: string; onDepartment: (id: DepartmentId) => void }) {
  const validations = useValidations();
  const client = useQueryClient();
  const statuses = statusMap(validations.data ?? [], projectId);
  const done = verifiedCount(statuses);
  const valid = done === DEPARTMENTS.length;
  return (
    <div className="space-y-4">
      <Card className={valid ? "border-ok/60 p-5" : "p-5"}>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-mist">Dictamen del expediente</p>
            <p className="mt-1 text-xl font-semibold text-white">
              {valid ? "Proyecto validado por toda la jerarquía" : "Proyecto en validación"}
            </p>
          </div>
          <Badge tone={valid ? "green" : "amber"}>
            {done}/{DEPARTMENTS.length} verificados
          </Badge>
        </div>
        <Progress className="mt-4" value={(done / DEPARTMENTS.length) * 100} tone={valid ? "green" : "amber"} />
        <p className="mt-3 text-xs text-mist">
          El ingeniero jefe solo se puede verificar cuando QA técnico e Impacto de revisión lo están. La decisión final la
          toma la persona que revisa, no el agente.
        </p>
        <button
          type="button"
          className="mt-2 text-xs text-electric hover:underline"
          onClick={() => client.invalidateQueries({ queryKey: ["validations"] })}
        >
          Actualizar estado
        </button>
      </Card>
      <Card className="p-5">
        <ValidationChain statuses={statuses} onOpen={onDepartment} />
      </Card>
    </div>
  );
}

function Row({ label, value, accent = false }: { label: string; value: string; accent?: boolean }) {
  return (
    <div className="flex justify-between gap-3">
      <dt className="text-mist">{label}</dt>
      <dd className={accent ? "font-mono text-electric" : "text-right text-slate-200"}>{value}</dd>
    </div>
  );
}

function Figure({ label, value, warn = false }: { label: string; value: string; warn?: boolean }) {
  return (
    <div className="rounded-lg border border-edge bg-deep px-4 py-3">
      <p className="text-[11px] uppercase tracking-wider text-mist">{label}</p>
      <p className={warn ? "mt-1 font-mono text-xl text-risk" : "mt-1 font-mono text-xl text-white"}>{value}</p>
    </div>
  );
}
