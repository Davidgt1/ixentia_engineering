import { useQuery, useQueryClient } from "@tanstack/react-query";
import { FileText } from "lucide-react";
import { api, type Change, type Equipment, type Issue, type Requirement } from "../lib/api";
import { StatusMark } from "./StatusMark";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { Card, CardHeader } from "./ui/card";

type Doc = { id: string; original_name: string; revision: number; status: string };

const IMPACT: Record<string, string> = { high: "alto", medium: "medio", low: "bajo" };

export function EquipmentTable({ rows }: { rows: Equipment[] }) {
  return (
    <Card className="overflow-hidden">
      <CardHeader title="Aparamenta" subtitle={`${rows.length} equipos`} />
      <table className="data-table mt-3">
        <thead>
          <tr>
            <th>Marca</th>
            <th>Tipo</th>
            <th>Fabricante</th>
            <th>Modelo</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((item) => (
            <tr key={item.id}>
              <td className="font-mono text-electric">{item.tag}</td>
              <td>{item.asset_type}</td>
              <td>{item.manufacturer}</td>
              <td className="font-mono text-xs">{item.model}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  );
}

export function RequirementList({ rows }: { rows: Requirement[] }) {
  return (
    <Card>
      <CardHeader title="Requisitos" subtitle="Matriz de trazabilidad" />
      <ul className="divide-y divide-edge/70 px-5 py-2">
        {rows.map((item) => (
          <li key={item.id} className="py-3">
            <div className="flex items-center justify-between gap-3">
              <span className="font-mono text-xs text-electric">{item.code}</span>
              <StatusMark value={item.status} />
            </div>
            <p className="mt-1 text-sm text-slate-200">{item.description}</p>
          </li>
        ))}
        {rows.length === 0 ? <li className="py-5 text-sm text-mist">Sin requisitos registrados.</li> : null}
      </ul>
    </Card>
  );
}

export function IssueList({ rows, title = "Incidencias" }: { rows: Issue[]; title?: string }) {
  return (
    <Card>
      <CardHeader title={title} />
      <ul className="divide-y divide-edge/70 px-5 py-2">
        {rows.map((item) => (
          <li key={item.id} className="flex items-start gap-3 py-3">
            <StatusMark value={item.severity} />
            <p className="text-sm text-slate-200">{item.description}</p>
          </li>
        ))}
        {rows.length === 0 ? (
          <li className="py-4">
            <Badge tone="green">Sin incidencias abiertas</Badge>
          </li>
        ) : null}
      </ul>
    </Card>
  );
}

export function ChangeList({ rows }: { rows: Change[] }) {
  return (
    <Card>
      <CardHeader title="Cambios de revisión" />
      <ul className="divide-y divide-edge/70 px-5 py-2">
        {rows.map((item) => (
          <li key={item.id} className="py-3 text-sm">
            <div className="flex items-center gap-2">
              <Badge tone="blue">
                {item.old_revision} → {item.new_revision}
              </Badge>
              <Badge tone={item.impact_level === "high" ? "amber" : "slate"}>
                Impacto {IMPACT[item.impact_level] ?? item.impact_level}
              </Badge>
            </div>
            <p className="mt-1.5 text-slate-200">{item.description}</p>
          </li>
        ))}
        {rows.length === 0 ? <li className="py-5 text-sm text-mist">Sin cambios de revisión.</li> : null}
      </ul>
    </Card>
  );
}

export function DocumentsPanel({ projectId }: { projectId: string }) {
  const client = useQueryClient();
  const documents = useQuery({
    queryKey: ["documents", projectId],
    queryFn: () => api<Doc[]>(`/api/v1/documents?project_id=${projectId}`),
    enabled: Boolean(projectId),
  });
  const rows = documents.data ?? [];
  return (
    <div className="space-y-4">
      <Card className="p-4">
        <form
          className="flex flex-wrap items-center gap-3"
          onSubmit={async (event) => {
            event.preventDefault();
            const target = event.currentTarget;
            const form = new FormData(target);
            form.set("project_id", projectId);
            await api("/api/v1/documents", { method: "POST", body: form });
            target.reset();
            await client.invalidateQueries({ queryKey: ["documents", projectId] });
          }}
        >
          <input
            name="upload"
            type="file"
            className="text-sm text-mist file:mr-3 file:rounded-md file:border-0 file:bg-raised file:px-3 file:py-1.5 file:text-slate-100"
          />
          <Button type="submit">Subir documento</Button>
        </form>
      </Card>
      <Card>
        <ul className="divide-y divide-edge/70 px-5 py-2">
          {rows.map((item) => (
            <li key={item.id} className="flex items-center justify-between py-3">
              <span className="flex items-center gap-2 text-sm text-slate-200">
                <FileText className="h-4 w-4 text-ai" />
                {item.original_name}
              </span>
              <span className="flex items-center gap-2 text-xs text-mist">
                r{item.revision} <StatusMark value={item.status} />
              </span>
            </li>
          ))}
          {rows.length === 0 ? <li className="py-6 text-sm text-mist">Sin documentos.</li> : null}
        </ul>
      </Card>
    </div>
  );
}
