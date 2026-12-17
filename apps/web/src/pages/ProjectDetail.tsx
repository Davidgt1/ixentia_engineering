import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Box, Cpu, FileText, GitBranch, Network, ShieldCheck, Wallet } from "lucide-react";
import { lazy, Suspense, useState } from "react";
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
import { Card, CardHeader } from "../components/ui/card";
import { Progress } from "../components/ui/progress";
import { api, type Project } from "../lib/api";
import { DEPARTMENTS, PARTS, partStatus, statusMap, verifiedCount, type PartId, type StatusKey } from "../lib/departments";
import { kilowatts, label } from "../lib/format";
import {
  useBoards,
  useChanges,
  useCircuits,
  useDeliverables,
  useEquipment,
  useIssues,
  useRequirements,
  useValidations,
} from "../lib/queries";
import { cn } from "../lib/utils";
import { BudgetPage } from "./Budget";

const SwitchgearScene = lazy(() => import("../components/SwitchgearScene"));

type Tab = "validacion" | "unifilar" | "gemelo" | "equipos" | "presupuesto" | "calidad" | "documentos";

const TABS: { id: Tab; label: string; icon: typeof Network }[] = [
  { id: "validacion", label: "Validación", icon: ShieldCheck },
  { id: "unifilar", label: "Unifilar", icon: Network },
  { id: "gemelo", label: "Gemelo 3D", icon: Box },
  { id: "equipos", label: "Equipos", icon: Cpu },
  { id: "presupuesto", label: "Presupuesto", icon: Wallet },
  { id: "calidad", label: "Calidad", icon: GitBranch },
  { id: "documentos", label: "Documentos", icon: FileText },
];

export function ProjectDetail({
  projectId,
  onBack,
  onDepartment,
}: {
  projectId: string;
  onBack: () => void;
  onDepartment: (id: PartId) => void;
}) {
  const [tab, setTab] = useState<Tab>("validacion");
  const project = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => api<Project>(`/api/v1/projects/${projectId}`),
  });
  const boards = useBoards(projectId);
  const circuits = useCircuits(projectId);
  const equipment = useEquipment(projectId);
  const deliverables = useDeliverables(projectId);
  const requirements = useRequirements();
  const issues = useIssues();
  const changes = useChanges();
  const validations = useValidations();
  const statuses = statusMap(validations.data ?? [], projectId);
  const parts = Object.fromEntries(PARTS.map((item) => [item.id, partStatus(statuses, item)])) as Record<PartId, StatusKey>;
  const done = verifiedCount(statuses);
  const valid = done === DEPARTMENTS.length;
  const data = project.data;
  const power = (circuits.data ?? []).reduce((sum, item) => sum + item.power_w, 0);
  return (
    <section className="space-y-5">
      <button type="button" className="flex items-center gap-2 text-sm text-mist hover:text-electric" onClick={onBack}>
        <ArrowLeft className="h-4 w-4" /> Volver a proyectos
      </button>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-sm text-electric">{data?.code ?? "—"}</p>
          <h1 className="text-3xl font-semibold text-white">{data?.name ?? "Proyecto"}</h1>
          {data ? (
            <p className="mt-1 text-sm text-mist">
              {label(data.project_type)} · {[data.region, data.country].filter(Boolean).join(", ")} · Revisión {data.revision}
            </p>
          ) : null}
        </div>
        <div className="flex items-center gap-2">
          <Badge tone={valid ? "green" : "amber"}>{valid ? "Validado" : `Validación ${done}/${DEPARTMENTS.length}`}</Badge>
          {data ? <StatusMark value={data.status} /> : null}
        </div>
      </div>
      <div className="grid gap-3 sm:grid-cols-4">
        <Mini label="Cuadros" value={String(boards.data?.length ?? 0)} />
        <Mini label="Circuitos" value={String(circuits.data?.length ?? 0)} />
        <Mini label="Potencia instalada" value={kilowatts(power)} />
        <Mini label="Entregables" value={String(deliverables.data?.length ?? 0)} />
      </div>
      <div className="flex flex-wrap gap-1 rounded-xl border border-edge bg-deep p-1">
        {TABS.map((item) => {
          const Icon = item.icon;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => setTab(item.id)}
              className={cn(
                "flex items-center gap-2 rounded-lg px-3 py-2 text-sm",
                tab === item.id ? "bg-panel text-white shadow-glow" : "text-mist hover:text-white",
              )}
            >
              <Icon className="h-4 w-4" />
              {item.label}
            </button>
          );
        })}
      </div>
      {tab === "validacion" ? (
        <Card className="p-5">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-[15px] font-semibold text-white">Partes del expediente</h2>
              <p className="text-xs text-mist">
                Siete partes, las del expediente de pública concurrencia. Detrás siguen los especialistas. El proyecto es
                válido cuando una persona los ha verificado todos.
              </p>
            </div>
            <span className="font-mono text-sm text-white">
              {done}/{DEPARTMENTS.length}
            </span>
          </div>
          <Progress className="mb-5" value={(done / DEPARTMENTS.length) * 100} tone={valid ? "green" : "amber"} />
          <ValidationChain statuses={parts} onOpen={onDepartment} />
        </Card>
      ) : null}
      {tab === "unifilar" ? (
        <div className="grid gap-4 xl:grid-cols-[1fr_300px]">
          <UnifilarDiagram boards={boards.data ?? []} circuits={circuits.data ?? []} />
          <Card>
            <CardHeader title="Entregables" />
            <ul className="divide-y divide-edge/70 px-5 py-2">
              {(deliverables.data ?? []).map((item) => (
                <li key={item.id} className="flex items-center justify-between gap-3 py-3">
                  <div>
                    <p className="font-mono text-xs text-electric">{item.code}</p>
                    <p className="text-sm text-slate-200">{item.name}</p>
                  </div>
                  <StatusMark value={item.status} />
                </li>
              ))}
            </ul>
          </Card>
        </div>
      ) : null}
      {tab === "gemelo" ? (
        <div>
          <Suspense fallback={<div className="h-[460px] rounded-xl border border-edge bg-deep" />}>
            <SwitchgearScene boards={boards.data ?? []} circuits={circuits.data ?? []} />
          </Suspense>
          <p className="mt-2 text-xs text-mist">
            Vista volumétrica orientativa. La altura de cada aparato es proporcional a la potencia del circuito; verde para
            trifásicos y cian para monofásicos.
          </p>
        </div>
      ) : null}
      {tab === "equipos" ? <EquipmentTable rows={equipment.data ?? []} /> : null}
      {tab === "presupuesto" ? <BudgetPage projectId={projectId} /> : null}
      {tab === "calidad" ? (
        <div className="grid gap-4 xl:grid-cols-2">
          <RequirementList rows={(requirements.data ?? []).filter((item) => item.project_id === projectId)} />
          <div className="space-y-4">
            <IssueList rows={(issues.data ?? []).filter((item) => item.project_id === projectId)} />
            <ChangeList rows={(changes.data ?? []).filter((item) => item.project_id === projectId)} />
          </div>
        </div>
      ) : null}
      {tab === "documentos" ? <DocumentsPanel projectId={projectId} /> : null}
    </section>
  );
}

function Mini({ label: title, value }: { label: string; value: string }) {
  return (
    <Card className="px-4 py-3">
      <p className="text-[11px] uppercase tracking-wider text-mist">{title}</p>
      <p className="mt-1 font-mono text-xl text-white">{value}</p>
    </Card>
  );
}
