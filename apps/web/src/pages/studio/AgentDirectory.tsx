import { Lock, Plus, Search } from "lucide-react";
import { useMemo, useState } from "react";
import { Badge } from "../../components/ui/badge";
import { Button } from "../../components/ui/button";
import { Card } from "../../components/ui/card";
import { AGENT_STATUS, KIND_LABEL, studioDate, useStudioAgents, type AgentKind } from "../../lib/studio";
import { useIsAdmin } from "./shared";

export function AgentDirectory({ onOpen, onCreate }: { onOpen: (id: string) => void; onCreate: () => void }) {
  const agents = useStudioAgents();
  const admin = useIsAdmin();
  const [query, setQuery] = useState("");
  const [kind, setKind] = useState<"" | AgentKind>("");
  const [status, setStatus] = useState("");
  const [origin, setOrigin] = useState<"" | "system" | "custom">("");
  const rows = useMemo(
    () =>
      (agents.data ?? []).filter((item) => {
        const text = `${item.name} ${item.slug} ${item.description} ${item.department}`.toLowerCase();
        return (
          (!query || text.includes(query.toLowerCase())) &&
          (!kind || item.kind === kind) &&
          (!status || item.status === status) &&
          (!origin || (origin === "system") === item.is_system)
        );
      }),
    [agents.data, query, kind, status, origin],
  );
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative min-w-56 flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-mist" />
          <input
            className="field pl-9"
            placeholder="Buscar por nombre, identificador o departamento"
            value={query}
            maxLength={80}
            onChange={(event) => setQuery(event.target.value)}
          />
        </div>
        <select className="field w-auto" value={kind} onChange={(event) => setKind(event.target.value as "" | AgentKind)}>
          <option value="">Todos los tipos</option>
          {Object.entries(KIND_LABEL).map(([id, text]) => (
            <option key={id} value={id}>
              {text}
            </option>
          ))}
        </select>
        <select className="field w-auto" value={status} onChange={(event) => setStatus(event.target.value)}>
          <option value="">Todos los estados</option>
          {Object.entries(AGENT_STATUS).map(([id, view]) => (
            <option key={id} value={id}>
              {view.text}
            </option>
          ))}
        </select>
        <select
          className="field w-auto"
          value={origin}
          onChange={(event) => setOrigin(event.target.value as "" | "system" | "custom")}
        >
          <option value="">Sistema y propios</option>
          <option value="system">Del sistema</option>
          <option value="custom">Propios</option>
        </select>
        {admin ? (
          <Button onClick={onCreate}>
            <Plus className="h-4 w-4" />
            Nuevo agente
          </Button>
        ) : null}
      </div>
      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="data-table">
            <thead>
              <tr>
                <th>Agente</th>
                <th>Tipo</th>
                <th>Estado</th>
                <th>Versión</th>
                <th>Skills</th>
                <th>Herramientas</th>
                <th>Conocimiento</th>
                <th>Actualizado</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((item) => {
                const view = AGENT_STATUS[item.status] ?? { text: item.status, tone: "slate" as const };
                const pending = item.published_version !== null && item.published_version !== item.current_version;
                return (
                  <tr key={item.id} className="cursor-pointer hover:bg-raised/40" onClick={() => onOpen(item.id)}>
                    <td className="min-w-64">
                      <p className="flex items-center gap-1.5 font-medium text-white">
                        {item.is_system ? <Lock className="h-3.5 w-3.5 text-mist" aria-label="Del sistema" /> : null}
                        {item.name}
                      </p>
                      <p className="mt-0.5 line-clamp-1 text-xs text-mist">{item.description || item.slug}</p>
                    </td>
                    <td>
                      <Badge tone={item.kind === "deterministic" ? "blue" : "cyan"}>{KIND_LABEL[item.kind]}</Badge>
                    </td>
                    <td>
                      <Badge tone={view.tone}>{view.text}</Badge>
                    </td>
                    <td className="whitespace-nowrap font-mono text-xs">
                      v{item.current_version}
                      {pending ? <span className="ml-1 text-risk">(publicada v{item.published_version})</span> : null}
                    </td>
                    <td className="font-mono text-xs">{item.skills}</td>
                    <td className="font-mono text-xs">{item.tools}</td>
                    <td className="font-mono text-xs">{item.knowledge}</td>
                    <td className="whitespace-nowrap text-xs text-mist">{studioDate(item.updated_at)}</td>
                  </tr>
                );
              })}
              {rows.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-sm text-mist">
                    {agents.isLoading ? "Cargando…" : "Ningún agente coincide con los filtros."}
                  </td>
                </tr>
              ) : null}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
