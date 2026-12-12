import { AlertTriangle, Bell, Bot, FolderKanban, GitBranch, ShieldCheck } from "lucide-react";
import { Donut, PowerBars, CHART_COLORS } from "../components/charts";
import { StatusMark } from "../components/StatusMark";
import { Badge } from "../components/ui/badge";
import { Card, CardHeader } from "../components/ui/card";
import { Progress } from "../components/ui/progress";
import { agentName, label, money, riskLevel, riskScore } from "../lib/format";
import { DEPARTMENTS, STATUS_VIEW, statusMap, verifiedCount, type StatusKey } from "../lib/departments";
import {
  useIssues,
  useNotices,
  usePortfolio,
  useProjects,
  useProposals,
  useRequirements,
  useRuns,
  useTasks,
  useValidations,
} from "../lib/queries";
import { TASK_VIEW } from "../components/EngineeringPanels";

export function DashboardPage({ onOpen }: { onOpen: (id: string) => void }) {
  const projects = useProjects();
  const requirements = useRequirements();
  const issues = useIssues();
  const notices = useNotices();
  const runs = useRuns();
  const validations = useValidations();
  const tasks = useTasks();
  const proposals = useProposals();
  const portfolio = usePortfolio(projects.data ?? []);
  const checks = validations.data ?? [];
  const toVerify = checks.filter((item) => item.status === "pending").length;
  const validProjects = (projects.data ?? []).filter(
    (project) => verifiedCount(statusMap(checks, project.id)) === DEPARTMENTS.length,
  ).length;
  const runState = new Map(checks.map((item) => [item.run_id, item.status as StatusKey]));
  const activeTasks = (tasks.data ?? []).filter((item) => item.status === "running" || item.status === "queued").length;
  const blockedTasks = (tasks.data ?? []).filter((item) => item.status === "blocked").length;
  const openProposals = (proposals.data ?? []).filter((item) => item.status === "proposed");

  const reqs = requirements.data ?? [];
  const approved = reqs.filter((item) => item.status === "approved").length;
  const pending = reqs.length - approved;
  const openIssues = (issues.data ?? []).filter((item) => item.status === "OPEN");
  const coverage = reqs.length ? (approved / reqs.length) * 100 : 0;
  const codes = new Map((projects.data ?? []).map((item) => [item.id, item.code]));

  const power = portfolio.map(({ project, circuits }) => ({
    name: project.code,
    alumbrado: circuits.filter((c) => /alumbrado/i.test(c.description)).reduce((s, c) => s + c.power_w, 0) / 1000,
    fuerza: circuits
      .filter((c) => c.phases === 1 && !/alumbrado/i.test(c.description))
      .reduce((s, c) => s + c.power_w, 0) / 1000,
    trifasica: circuits.filter((c) => c.phases === 3).reduce((s, c) => s + c.power_w, 0) / 1000,
  }));
  const budgetByProject = portfolio
    .map(({ project, budget }) => ({ name: project.code, value: budget.reduce((s, item) => s + item.amount, 0) }))
    .filter((item) => item.value > 0);
  const budgetTotal = budgetByProject.reduce((s, item) => s + item.value, 0);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h1 className="text-3xl font-semibold text-white">Project Command Center</h1>
        <p className="text-sm text-mist">Baja tensión · Tenant de demostración</p>
      </div>

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Kpi icon={FolderKanban} value={String(projects.data?.length ?? 0).padStart(2, "0")} label="Proyectos activos" tone="text-electric" />
        <Kpi
          icon={ShieldCheck}
          value={`${validProjects}/${projects.data?.length ?? 0}`}
          label="Proyectos validados por toda la jerarquía"
          tone="text-ok"
        />
        <Kpi icon={Bot} value={String(toVerify).padStart(2, "0")} label="Trabajos de agentes por verificar" tone="text-risk" />
        <Kpi
          icon={GitBranch}
          value={`${coverage.toLocaleString("es-ES", { maximumFractionDigits: 1 })} %`}
          label={`Trazabilidad de requisitos · ${pending} sin aprobar`}
          tone="text-ai"
        />
      </section>

      <div className="grid gap-4 xl:grid-cols-2">
        <Card>
          <CardHeader
            title="Tareas de agentes"
            subtitle={`${activeTasks} en curso · ${blockedTasks} bloqueadas · se actualiza cada 5 s`}
            action={
              <Badge tone={activeTasks ? "blue" : "green"} pulse={activeTasks > 0}>
                {activeTasks ? "Trabajando" : "En reposo"}
              </Badge>
            }
          />
          <ul className="mt-3 divide-y divide-edge/70 px-5 pb-2">
            {(tasks.data ?? []).slice(0, 6).map((task) => {
              const view = TASK_VIEW[task.status] ?? { text: task.status, tone: "slate" as const };
              return (
                <li key={task.id} className="flex items-center gap-3 py-2.5">
                  <Bot className="h-4 w-4 shrink-0 text-ai" />
                  <div className="min-w-0 flex-1">
                    <p className="text-sm text-white">
                      {agentName(task.agent_id)}
                      <span className="ml-2 font-mono text-[11px] text-electric">{codes.get(task.project_id) ?? ""}</span>
                    </p>
                    <p className="truncate text-xs text-mist">{task.summary ?? task.error ?? "En espera"}</p>
                  </div>
                  <Badge tone={view.tone} pulse={task.status === "running"}>
                    {view.text}
                  </Badge>
                </li>
              );
            })}
            {tasks.data && tasks.data.length === 0 ? (
              <li className="py-6 text-sm text-mist">Sin tareas. Lanza una orquestación desde el Workspace IA.</li>
            ) : null}
          </ul>
        </Card>
        <Card>
          <CardHeader title="Cambios pendientes de decisión" subtitle={`${openProposals.length} propuestas de agentes esperan a una persona`} />
          <ul className="mt-3 divide-y divide-edge/70 px-5 pb-2">
            {openProposals.slice(0, 6).map((item) => (
              <li key={item.id} className="flex items-center gap-3 py-2.5 text-sm">
                <span className="font-mono text-[11px] text-electric">{codes.get(item.project_id) ?? ""}</span>
                <span className="min-w-0 flex-1 truncate text-slate-200">
                  <span className="mr-1.5 font-mono text-ai">{item.target_label}</span>
                  {item.field} {String(item.before[item.field] ?? "—")} → {String(item.after[item.field])}
                </span>
                <Badge tone={item.risk === "high" ? "red" : item.risk === "medium" ? "amber" : "green"}>{item.risk}</Badge>
              </li>
            ))}
            {openProposals.length === 0 ? <li className="py-6 text-sm text-mist">No hay cambios pendientes.</li> : null}
          </ul>
        </Card>
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.35fr_1fr]">
        <Card>
          <CardHeader
            title="Potencia instalada por expediente"
            subtitle="Suma de circuitos registrados, agrupada por tipo de carga"
          />
          <div className="px-3 pb-4 pt-2">
            <PowerBars data={power} />
          </div>
        </Card>
        <Card>
          <CardHeader
            title="Actividad de agentes IA"
            subtitle="Últimas ejecuciones guardadas"
            action={
              <Badge tone="green" pulse>
                Live
              </Badge>
            }
          />
          <ul className="mt-3 divide-y divide-edge/70 px-5 pb-2">
            {(runs.data ?? []).slice(0, 4).map((run) => (
              <li key={run.id} className="flex items-center gap-3 py-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-raised">
                  <Bot className="h-4 w-4 text-ai" />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium text-white">
                    {agentName(run.agent_id)}
                    <span className="ml-2 font-mono text-[11px] text-electric">{codes.get(run.project_id ?? "") ?? ""}</span>
                  </p>
                  <p className="truncate text-xs text-mist">{run.output.summary}</p>
                </div>
                {runState.has(run.id) ? (
                  <Badge tone={STATUS_VIEW[runState.get(run.id) ?? "none"].tone}>
                    {STATUS_VIEW[runState.get(run.id) ?? "none"].text}
                  </Badge>
                ) : (
                  <Badge tone="slate">Sin proyecto</Badge>
                )}
              </li>
            ))}
            {runs.data && runs.data.length === 0 ? (
              <li className="py-6 text-sm text-mist">Todavía no hay ejecuciones de agentes.</li>
            ) : null}
          </ul>
        </Card>
      </div>

      <div className="grid gap-4 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <CardHeader title="Riesgo por proyecto" subtitle="Ponderado por la severidad de las incidencias abiertas" />
          <ul className="space-y-4 px-5 pb-5 pt-4">
            {(projects.data ?? []).map((project) => {
              const score = riskScore(openIssues.filter((i) => i.project_id === project.id).map((i) => i.severity));
              const level = riskLevel(score);
              return (
                <li key={project.id}>
                  <button type="button" className="w-full text-left" onClick={() => onOpen(project.id)}>
                    <div className="mb-2 flex items-center justify-between gap-3">
                      <p className="text-sm text-slate-200">
                        <span className="mr-2 font-mono text-electric">{project.code}</span>
                        {project.name}
                      </p>
                      <Badge tone={level.tone}>{level.text}</Badge>
                    </div>
                    <Progress value={Math.max(score, 4)} tone={level.tone === "green" ? "green" : level.tone === "amber" ? "amber" : "red"} />
                  </button>
                </li>
              );
            })}
          </ul>
        </Card>
        <Card>
          <CardHeader title="Presupuesto comprometido" subtitle={money(budgetTotal)} />
          <Donut data={budgetByProject} height={190} />
          <ul className="space-y-1.5 px-5 pb-4">
            {budgetByProject.map((item, index) => (
              <li key={item.name} className="flex items-center justify-between text-sm">
                <span className="flex items-center gap-2 text-mist">
                  <span className="h-2 w-2 rounded-full" style={{ background: CHART_COLORS[index % CHART_COLORS.length] }} />
                  {item.name}
                </span>
                <span className="font-mono text-slate-200">{money(item.value)}</span>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <Card>
          <CardHeader
            title="Incidencias abiertas"
            action={<AlertTriangle className="h-4 w-4 text-risk" />}
          />
          <ul className="divide-y divide-edge/70 px-5 pb-2 pt-2">
            {openIssues.map((item) => (
              <li key={item.id} className="flex items-start gap-3 py-3">
                <StatusMark value={item.severity} />
                <div>
                  <p className="text-sm text-slate-200">{item.description}</p>
                  <p className="mt-0.5 font-mono text-[11px] text-electric">{codes.get(item.project_id) ?? ""}</p>
                </div>
              </li>
            ))}
          </ul>
        </Card>
        <Card>
          <CardHeader title="Alertas del sistema" action={<Bell className="h-4 w-4 text-ai" />} />
          <ul className="divide-y divide-edge/70 px-5 pb-2 pt-2">
            {(notices.data?.items ?? []).map((item) => (
              <li key={item.id} className="flex items-center gap-3 py-3 text-sm text-slate-200">
                <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-ai" />
                {item.message}
              </li>
            ))}
            {reqs.slice(0, 3).map((item) => (
              <li key={item.id} className="flex items-center justify-between gap-3 py-3 text-sm">
                <span className="text-slate-200">
                  <span className="mr-2 font-mono text-electric">{item.code}</span>
                  {item.description}
                </span>
                <Badge tone={item.status === "approved" ? "green" : "blue"}>{label(item.status)}</Badge>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </div>
  );
}

function Kpi({
  icon: Icon,
  value,
  label: text,
  tone,
}: {
  icon: typeof Bot;
  value: string;
  label: string;
  tone: string;
}) {
  return (
    <Card className="relative overflow-hidden p-5">
      <div className="absolute -right-6 -top-6 h-24 w-24 rounded-full bg-electric/10 blur-2xl" />
      <Icon className={`h-5 w-5 ${tone}`} />
      <p className="mt-4 text-3xl font-semibold text-white">{value}</p>
      <p className="mt-1 text-sm text-mist">{text}</p>
    </Card>
  );
}
