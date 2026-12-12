import { ChevronRight, FolderKanban } from "lucide-react";
import { StatusMark } from "../components/StatusMark";
import { Badge } from "../components/ui/badge";
import { Card } from "../components/ui/card";
import { Progress } from "../components/ui/progress";
import { kilowatts, label, money, riskLevel, riskScore } from "../lib/format";
import { DEPARTMENTS, statusMap, verifiedCount } from "../lib/departments";
import { useIssues, usePortfolio, useProjects, useRequirements, useValidations } from "../lib/queries";

export function ProjectsPage({ onOpen }: { onOpen: (id: string) => void }) {
  const projects = useProjects();
  const issues = useIssues();
  const requirements = useRequirements();
  const validations = useValidations();
  const portfolio = usePortfolio(projects.data ?? []);
  return (
    <section>
      <div className="flex items-end justify-between">
        <div>
          <p className="eyebrow">Expedientes</p>
          <h1 className="mt-1 text-3xl font-semibold text-white">Proyectos</h1>
        </div>
        <Badge tone="blue">{projects.data?.length ?? 0} activos</Badge>
      </div>
      <div className="mt-6 grid gap-4 xl:grid-cols-2">
        {portfolio.map(({ project, circuits, budget }) => {
          const own = (requirements.data ?? []).filter((r) => r.project_id === project.id);
          const done = own.filter((r) => r.status === "approved").length;
          const open = (issues.data ?? []).filter((i) => i.project_id === project.id && i.status === "OPEN");
          const level = riskLevel(riskScore(open.map((i) => i.severity)));
          const verified = verifiedCount(statusMap(validations.data ?? [], project.id));
          return (
            <Card key={project.id} className="group cursor-pointer p-5 transition-colors hover:border-electric" onClick={() => onOpen(project.id)}>
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-start gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-raised">
                    <FolderKanban className="h-5 w-5 text-electric" />
                  </div>
                  <div>
                    <p className="font-mono text-xs text-electric">{project.code}</p>
                    <h2 className="text-lg font-semibold text-white">{project.name}</h2>
                    <p className="text-xs text-mist">
                      {label(project.project_type)} · {[project.region, project.country].filter(Boolean).join(", ")} · Rev.{" "}
                      {project.revision}
                    </p>
                  </div>
                </div>
                <ChevronRight className="h-5 w-5 text-mist group-hover:text-electric" />
              </div>
              <div className="mt-5 grid grid-cols-3 gap-3 border-y border-edge py-4">
                <Stat label="Circuitos" value={String(circuits.length)} />
                <Stat label="Potencia" value={kilowatts(circuits.reduce((s, c) => s + c.power_w, 0))} />
                <Stat label="Presupuesto" value={money(budget.reduce((s, b) => s + b.amount, 0))} />
              </div>
              <div className="mt-4 flex items-center justify-between text-xs text-mist">
                <span>
                  Validación de agentes {verified}/{DEPARTMENTS.length} · Requisitos {done}/{own.length}
                </span>
                <div className="flex gap-2">
                  <StatusMark value={project.status} />
                  <Badge tone={level.tone}>{level.text}</Badge>
                </div>
              </div>
              <div className="mt-2">
                <Progress
                  value={(verified / DEPARTMENTS.length) * 100}
                  tone={verified === DEPARTMENTS.length ? "green" : "amber"}
                />
              </div>
            </Card>
          );
        })}
      </div>
      {projects.data && projects.data.length === 0 ? (
        <p className="mt-8 text-sm text-mist">Todavía no hay proyectos.</p>
      ) : null}
    </section>
  );
}

function Stat({ label: title, value }: { label: string; value: string }) {
  return (
    <div>
      <p className="text-[11px] uppercase tracking-wider text-mist">{title}</p>
      <p className="mt-1 font-mono text-sm text-white">{value}</p>
    </div>
  );
}
