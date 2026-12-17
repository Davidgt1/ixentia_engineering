import { useQueryClient } from "@tanstack/react-query";
import { ChevronRight, FolderKanban, Plus } from "lucide-react";
import { useState, type FormEvent } from "react";
import { StatusMark } from "../components/StatusMark";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { Card } from "../components/ui/card";
import { Progress } from "../components/ui/progress";
import { api, type Project, type Workspace } from "../lib/api";
import { kilowatts, label, money, riskLevel, riskScore } from "../lib/format";
import { DEPARTMENTS, statusMap, verifiedCount } from "../lib/departments";
import { useIssues, usePortfolio, useProjects, useRequirements, useValidations } from "../lib/queries";

export function ProjectsPage({
  onOpen,
  onCreated,
  onSwitched,
}: {
  onOpen: (id: string) => void;
  onCreated: (id: string) => void;
  onSwitched: () => void;
}) {
  const client = useQueryClient();
  const projects = useProjects();
  const issues = useIssues();
  const requirements = useRequirements();
  const validations = useValidations();
  const portfolio = usePortfolio(projects.data ?? []);
  const [creating, setCreating] = useState(false);
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [isolated, setIsolated] = useState(false);

  const create = async (event: FormEvent) => {
    event.preventDefault();
    const nextCode = code.trim();
    const nextName = name.trim();
    if (nextCode.length < 1 || nextCode.length > 64 || nextName.length < 1 || nextName.length > 200) {
      setError("Indica un código de hasta 64 caracteres y un nombre de hasta 200.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      if (!isolated) {
        const workspace = await api<Workspace>("/api/v1/auth/workspaces", {
          method: "POST",
          body: JSON.stringify({ name: nextName }),
        });
        await api(`/api/v1/auth/workspaces/${workspace.id}/open`, { method: "POST" });
        setIsolated(true);
        onSwitched();
      }
      const created = await api<Project>("/api/v1/projects", {
        method: "POST",
        body: JSON.stringify({
          code: nextCode,
          name: nextName,
          project_type: "bt",
          country: "ES",
          region: "",
          building_use: "",
        }),
      });
      await client.invalidateQueries({ queryKey: ["projects"] });
      await client.invalidateQueries({ queryKey: ["workspaces"] });
      onCreated(created.id);
    } catch {
      setError("No se ha podido crear el proyecto.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <section>
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="eyebrow">Expedientes</p>
          <h1 className="mt-1 text-3xl font-semibold text-white">Proyectos</h1>
        </div>
        <div className="flex items-center gap-3">
          <Badge tone="blue">{projects.data?.length ?? 0} activos</Badge>
          <Button type="button" onClick={() => setCreating((value) => !value)}>
            <Plus className="h-4 w-4" /> Nuevo proyecto
          </Button>
        </div>
      </div>
      {creating ? (
        <Card className="mt-6 p-5">
          <form className="grid gap-3 sm:grid-cols-[10rem_1fr_auto] sm:items-end" onSubmit={(event) => void create(event)}>
            <label className="text-sm text-mist">
              Código
              <input className="field mt-1.5" maxLength={64} value={code} onChange={(event) => setCode(event.target.value)} />
            </label>
            <label className="text-sm text-mist">
              Nombre
              <input className="field mt-1.5" maxLength={200} value={name} onChange={(event) => setName(event.target.value)} />
            </label>
            <Button type="submit" disabled={busy}>
              Crear workspace
            </Button>
          </form>
          {error ? <p className="mt-3 text-sm text-fault">{error}</p> : null}
          <p className="mt-3 text-xs text-mist">
            Cada proyecto abre un workspace aislado. El expediente nace vacío y lo sigues con el asistente. Los de
            demostración siguen en su workspace.
          </p>
        </Card>
      ) : null}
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
