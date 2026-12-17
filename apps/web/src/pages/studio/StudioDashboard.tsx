import { Activity, BookOpen, Bot, Boxes, FileStack, Wrench } from "lucide-react";
import { Badge } from "../../components/ui/badge";
import { Card, CardHeader } from "../../components/ui/card";
import { ACTION_LABEL, studioDate, useStudioOverview } from "../../lib/studio";

function Kpi({
  icon: Icon,
  label,
  value,
  detail,
}: {
  icon: typeof Bot;
  label: string;
  value: string;
  detail: string;
}) {
  return (
    <Card className="p-4">
      <div className="flex items-center gap-2 text-mist">
        <Icon className="h-4 w-4 text-ai" />
        <span className="text-[11px] font-semibold uppercase tracking-[0.12em]">{label}</span>
      </div>
      <p className="mt-2 text-2xl font-semibold text-white">{value}</p>
      <p className="mt-1 text-xs text-mist">{detail}</p>
    </Card>
  );
}

export function StudioDashboard({ onAgent }: { onAgent: (id: string) => void }) {
  const overview = useStudioOverview();
  const data = overview.data;
  if (!data) {
    return <p className="text-sm text-mist">{overview.isError ? "No se ha podido cargar el panel." : "Cargando…"}</p>;
  }
  const custom = data.agents_total - data.agents_system;
  const rebt = data.knowledge.find((item) => item.id === "rebt-boe-codigo-326");
  const library = data.knowledge.filter((item) => item.id.startsWith("doc."));
  return (
    <div className="space-y-5">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <Kpi
          icon={Bot}
          label="Agentes"
          value={String(data.agents_total)}
          detail={`${data.agents_system} del sistema · ${custom} configurables · ${data.agents_by_status.active ?? 0} activos · ${data.agents_by_status.draft ?? 0} en borrador`}
        />
        <Kpi
          icon={Boxes}
          label="Skills"
          value={String(data.skills_total)}
          detail={`${data.skills_system} del sistema · ${data.skills_total - data.skills_system} propias`}
        />
        <Kpi
          icon={Wrench}
          label="Herramientas"
          value={String(data.tools_real + data.tools_mock)}
          detail={`${data.tools_real} reales · ${data.tools_mock} conectores mock`}
        />
        <Kpi
          icon={BookOpen}
          label="Normativa indexada"
          value={rebt?.available ? String(rebt.chunks) : "—"}
          detail={rebt?.available ? `fragmentos del REBT · ${rebt.detail}` : "Índice no generado"}
        />
        <Kpi
          icon={FileStack}
          label="Biblioteca de documentos"
          value={data.documents_available ? String(library.length) : "No disponible"}
          detail={
            data.documents_available
              ? `${library.filter((item) => item.available).length} consultables · el resto sigue procesándose o ha fallado`
              : "document-service no responde"
          }
        />
        <Kpi
          icon={Activity}
          label="Modelo LLM"
          value={data.llm_available ? "Configurado" : "No configurado"}
          detail={
            data.llm_available
              ? "Los agentes publicados se prueban sin modificar el expediente."
              : "Sin clave no se ejecutan. La configuración sí se puede guardar."
          }
        />
      </div>
      <Card>
        <CardHeader title="Actividad reciente" subtitle={`${data.events_total} cambios registrados`} />
        <ul className="divide-y divide-edge/70 px-5 py-2">
          {data.recent.map((event, index) => (
            <li key={`${event.entity_id}-${index}`} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
              <span className="text-sm text-slate-200">
                <Badge tone={event.entity === "agent" ? "cyan" : "blue"} className="mr-2">
                  {event.entity === "agent" ? "Agente" : "Skill"}
                </Badge>
                {event.entity === "agent" && event.action !== "deleted" ? (
                  <button type="button" className="text-white hover:text-electric" onClick={() => onAgent(event.entity_id)}>
                    {event.entity_name}
                  </button>
                ) : (
                  <span className="text-white">{event.entity_name}</span>
                )}{" "}
                {ACTION_LABEL[event.action] ?? event.action}
                {event.detail ? <span className="ml-1 font-mono text-xs text-mist">{event.detail}</span> : null}
              </span>
              <span className="text-[11px] text-mist">{studioDate(event.created_at)}</span>
            </li>
          ))}
          {data.recent.length === 0 ? (
            <li className="py-6 text-sm text-mist">Sin actividad todavía. Crea un agente o una skill para empezar.</li>
          ) : null}
        </ul>
      </Card>
    </div>
  );
}
