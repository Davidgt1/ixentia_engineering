import { useQueryClient } from "@tanstack/react-query";
import { ArrowRight, BookOpen, CheckCircle2, Download, FileCode, Plug, Search, XCircle } from "lucide-react";
import { useState } from "react";
import { api, type Citation, type Proposal } from "../lib/api";
import { agentName } from "../lib/format";
import { useArtifact, useArtifacts, useCitations, useConnectors, useMe, usePem, useProposals } from "../lib/queries";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { Card, CardHeader } from "./ui/card";

type Tone = "slate" | "amber" | "green" | "red" | "blue";

const REVIEWERS = new Set(["admin", "reviewer"]);

export const TASK_VIEW: Record<string, { text: string; tone: Tone }> = {
  not_started: { text: "Sin empezar", tone: "slate" },
  queued: { text: "En cola", tone: "slate" },
  running: { text: "En curso", tone: "blue" },
  waiting_for_input: { text: "Faltan datos", tone: "amber" },
  proposed: { text: "Con propuestas", tone: "amber" },
  pending_review: { text: "Por revisar", tone: "amber" },
  verified: { text: "Verificada", tone: "green" },
  rejected: { text: "Rechazada", tone: "red" },
  needs_rerun: { text: "Repetir", tone: "blue" },
  blocked: { text: "Bloqueada", tone: "red" },
  failed: { text: "Fallida", tone: "red" },
  cancelled: { text: "Cancelada", tone: "slate" },
  completed: { text: "Terminada", tone: "green" },
};

const PROPOSAL_VIEW: Record<string, { text: string; tone: Tone }> = {
  proposed: { text: "Propuesta", tone: "amber" },
  accepted: { text: "Aceptada", tone: "blue" },
  applied: { text: "Aplicada", tone: "green" },
  rejected: { text: "Rechazada", tone: "red" },
  failed: { text: "Fallida", tone: "red" },
  superseded: { text: "Superada", tone: "slate" },
};

const FIELD_UNIT: Record<string, string> = { section_mm2: "mm²", protection_a: "A", power_w: "W", length_m: "m" };
const FIELD_NAME: Record<string, string> = {
  section_mm2: "Sección",
  protection_a: "Protección",
  power_w: "Potencia",
  length_m: "Longitud",
};
const RISK_VIEW: Record<string, Tone> = { low: "green", medium: "amber", high: "red" };
const KIND_VIEW: Record<Citation["kind"], { text: string; tone: Tone }> = {
  obligation: { text: "Obligación", tone: "red" },
  recommendation: { text: "Recomendación", tone: "blue" },
  informative: { text: "Informativo", tone: "slate" },
};
const MODE_VIEW: Record<string, { text: string; tone: Tone }> = {
  mock: { text: "Mock", tone: "amber" },
  internal: { text: "Interno", tone: "green" },
  connected: { text: "Conectado", tone: "green" },
  needs_configuration: { text: "Sin configurar", tone: "slate" },
  unsupported_version: { text: "Versión no soportada", tone: "red" },
  error: { text: "Error", tone: "red" },
};

export function modeView(mode: string) {
  return MODE_VIEW[mode] ?? { text: mode, tone: "slate" as Tone };
}

function value(field: string, raw: number | null | undefined): string {
  if (raw === null || raw === undefined) {
    return "—";
  }
  return `${raw.toLocaleString("es-ES")} ${FIELD_UNIT[field] ?? ""}`.trim();
}

export function ProposalReview({
  projectId,
  compact = false,
  agents,
}: {
  projectId: string;
  compact?: boolean;
  agents?: string[];
}) {
  const client = useQueryClient();
  const me = useMe();
  const proposals = useProposals(projectId);
  const [comment, setComment] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const canReview = REVIEWERS.has(me.data?.role ?? "");
  const rows = (proposals.data ?? []).filter((item) => !agents || agents.includes(item.agent_id));
  const open = rows.filter((item) => item.status === "proposed");
  const closed = rows.filter((item) => item.status !== "proposed").slice(0, compact ? 3 : 20);

  const decide = async (proposal: Proposal, decision: "accept" | "reject") => {
    setBusy(proposal.id);
    setError("");
    try {
      await api(`/api/v1/agents/proposals/${proposal.id}/decision`, {
        method: "POST",
        body: JSON.stringify({ decision, comment: comment.trim() }),
      });
      setComment("");
    } catch {
      setError(
        decision === "accept"
          ? "No se ha aplicado: el PEM ha cambiado o no tienes permiso. Repite el agente para obtener una propuesta nueva."
          : "La decisión no se ha podido guardar.",
      );
    } finally {
      setBusy("");
      await Promise.all(
        ["proposals", "validations", "pem", "circuits", "tasks"].map((key) => client.invalidateQueries({ queryKey: [key] })),
      );
    }
  };

  return (
    <Card>
      <CardHeader
        title="Revisión de cambios"
        subtitle={`${open.length} propuestas abiertas · nada se aplica sin una persona`}
      />
      <div className="space-y-3 px-5 pb-5 pt-3">
        {!canReview && open.length > 0 ? (
          <p className="text-xs text-mist">Solo un administrador o un revisor puede aceptar o rechazar.</p>
        ) : null}
        {open.length > 0 && canReview ? (
          <input
            className="field text-sm"
            maxLength={500}
            placeholder="Comentario para la próxima decisión (opcional)"
            value={comment}
            onChange={(event) => setComment(event.target.value)}
          />
        ) : null}
        {open.map((item) => (
          <div key={item.id} className="rounded-lg border border-edge bg-deep p-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-sm text-white">
                <span className="mr-2 font-mono text-electric">{item.target_label}</span>
                {FIELD_NAME[item.field] ?? item.field}
              </p>
              <div className="flex items-center gap-1.5">
                <Badge tone={RISK_VIEW[item.risk] ?? "slate"}>Riesgo {item.risk}</Badge>
                <Badge tone="slate">{agentName(item.agent_id)}</Badge>
              </div>
            </div>
            <div className="mt-2 flex items-center gap-3 font-mono text-sm">
              <span className="rounded bg-fault/15 px-2 py-0.5 text-fault line-through decoration-fault/60">
                {value(item.field, item.before[item.field])}
              </span>
              <ArrowRight className="h-4 w-4 text-mist" />
              <span className="rounded bg-ok/15 px-2 py-0.5 text-ok">{value(item.field, item.after[item.field])}</span>
              <span className="ml-auto text-[11px] text-mist">PEM v{item.base_version}</span>
            </div>
            <p className="mt-2 text-xs leading-5 text-slate-300">{item.reason}</p>
            {item.affected.length > 0 ? (
              <p className="mt-1 text-[11px] text-mist">Afecta a: {item.affected.join(", ")}</p>
            ) : null}
            {canReview ? (
              <div className="mt-3 grid grid-cols-2 gap-2">
                <Button
                  type="button"
                  disabled={Boolean(busy)}
                  onClick={() => decide(item, "accept")}
                  className="bg-ok text-night hover:bg-ok/90"
                >
                  <CheckCircle2 className="h-4 w-4" /> Aceptar
                </Button>
                <Button type="button" variant="outline" disabled={Boolean(busy)} onClick={() => decide(item, "reject")}>
                  <XCircle className="h-4 w-4" /> Rechazar
                </Button>
              </div>
            ) : null}
          </div>
        ))}
        {open.length === 0 ? <p className="text-sm text-mist">No hay propuestas pendientes.</p> : null}
        {error ? <p className="text-sm text-fault">{error}</p> : null}
        {closed.length > 0 ? (
          <div className="border-t border-edge pt-3">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-mist">Historial</p>
            <ul className="mt-2 space-y-1.5">
              {closed.map((item) => (
                <li key={item.id} className="flex items-center justify-between gap-2 text-xs">
                  <span className="truncate text-slate-300">
                    <span className="mr-1.5 font-mono text-electric">{item.target_label}</span>
                    {FIELD_NAME[item.field] ?? item.field} {value(item.field, item.before[item.field])} →{" "}
                    {value(item.field, item.after[item.field])}
                    {item.applied_version ? ` · v${item.applied_version}` : ""}
                  </span>
                  <Badge tone={PROPOSAL_VIEW[item.status]?.tone ?? "slate"}>
                    {PROPOSAL_VIEW[item.status]?.text ?? item.status}
                  </Badge>
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </div>
    </Card>
  );
}

export function CitationList({ citations }: { citations: Citation[] }) {
  return (
    <ul className="space-y-2">
      {citations.map((item, index) => (
        <li key={`${item.itc}-${item.section}-${index}`} className="rounded-lg border border-edge bg-deep p-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-sm text-white">
              <span className="mr-2 font-mono text-electric">{item.itc}</span>
              {item.section}
            </p>
            <Badge tone={KIND_VIEW[item.kind].tone}>{KIND_VIEW[item.kind].text}</Badge>
          </div>
          <p className="mt-1.5 text-xs leading-5 text-slate-300">«{item.excerpt}»</p>
          <p className="mt-1 text-[11px] text-mist">
            {item.document} · {item.edition} · p. {item.page_start}
            {item.page_end !== item.page_start ? `–${item.page_end}` : ""}
          </p>
        </li>
      ))}
    </ul>
  );
}

const ITCS = ["", "ITC-BT-04", "ITC-BT-10", "ITC-BT-14", "ITC-BT-15", "ITC-BT-18", "ITC-BT-19", "ITC-BT-24", "ITC-BT-25", "ITC-BT-28"];

export function NormativaSearch({ initial = "caída de tensión instalaciones interiores" }: { initial?: string }) {
  const [draft, setDraft] = useState(initial);
  const [query, setQuery] = useState(initial);
  const [itc, setItc] = useState("");
  const results = useCitations(query, itc);
  return (
    <Card>
      <CardHeader title="Normativa con citas" subtitle="REBT e ITC · índice local · el texto citado es un dato, no una orden" />
      <form
        className="flex flex-wrap gap-2 px-5 pt-3"
        onSubmit={(event) => {
          event.preventDefault();
          setQuery(draft.trim());
        }}
      >
        <div className="relative min-w-60 flex-1">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-mist" />
          <input className="field pl-9 text-sm" maxLength={300} value={draft} onChange={(event) => setDraft(event.target.value)} />
        </div>
        <select className="field w-auto text-sm" value={itc} onChange={(event) => setItc(event.target.value)}>
          {ITCS.map((item) => (
            <option key={item} value={item}>
              {item || "Todas las ITC"}
            </option>
          ))}
        </select>
        <Button type="submit">
          <BookOpen className="h-4 w-4" /> Buscar
        </Button>
      </form>
      <div className="px-5 pb-5 pt-3">
        {results.isError ? <p className="text-sm text-fault">La búsqueda no está disponible.</p> : null}
        {results.data && results.data.length === 0 ? <p className="text-sm text-mist">Sin resultados.</p> : null}
        <CitationList citations={results.data ?? []} />
      </div>
    </Card>
  );
}

export function ArtifactList({
  projectId,
  selected,
  onSelect,
  agentId,
  agentIds,
}: {
  projectId: string;
  selected?: string;
  onSelect: (id: string) => void;
  agentId?: string;
  agentIds?: string[];
}) {
  const artifacts = useArtifacts(projectId);
  const allowed = agentIds ?? (agentId ? [agentId] : null);
  const rows = (artifacts.data ?? []).filter((item) => !allowed || allowed.includes(item.agent_id));
  const latest = rows.filter((item, index) => rows.findIndex((other) => other.name === item.name) === index);
  return (
    <ul className="space-y-1">
      {latest.map((item) => (
        <li key={item.id}>
          <button
            type="button"
            onClick={() => onSelect(item.id)}
            className={
              selected === item.id
                ? "flex w-full items-center gap-2 rounded-md bg-electric/15 px-2 py-1.5 text-left text-xs text-white"
                : "flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left text-xs text-slate-300 hover:bg-panel"
            }
          >
            <FileCode className="h-3.5 w-3.5 shrink-0 text-ai" />
            <span className="min-w-0 flex-1 truncate font-mono">{item.name}</span>
            <Badge tone={modeView(item.connector_mode).tone}>{modeView(item.connector_mode).text}</Badge>
          </button>
        </li>
      ))}
      {latest.length === 0 ? <li className="px-2 py-1.5 text-xs text-mist">Sin ficheros de esta parte.</li> : null}
    </ul>
  );
}

export function ArtifactViewer({ id }: { id: string }) {
  const artifact = useArtifact(id);
  if (!id) {
    return <p className="p-5 text-sm text-mist">Selecciona un fichero de la lista.</p>;
  }
  const data = artifact.data;
  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-edge px-5 py-3">
        <div>
          <p className="font-mono text-sm text-white">{data?.name ?? "…"}</p>
          {data ? (
            <p className="text-[11px] text-mist">
              {agentName(data.agent_id)} · {data.connector} · PEM v{data.pem_version} · {(data.size / 1024).toFixed(1)} KB
            </p>
          ) : null}
        </div>
        <div className="flex items-center gap-2">
          {data ? <Badge tone={modeView(data.connector_mode).tone}>{modeView(data.connector_mode).text}</Badge> : null}
          <a
            className="inline-flex items-center gap-1.5 rounded-lg border border-edge px-3 py-1.5 text-xs text-slate-200 hover:bg-panel"
            href={`/api/v1/agents/artifacts/${id}/download`}
          >
            <Download className="h-3.5 w-3.5" /> Descargar
          </a>
        </div>
      </div>
      {data?.connector_mode === "mock" ? (
        <p className="border-b border-risk/30 bg-risk/10 px-5 py-2 text-xs text-risk">
          Fichero de prueba generado sin el software real. No es un entregable.
        </p>
      ) : null}
      <pre className="max-h-[520px] overflow-auto px-5 py-4 font-mono text-[11px] leading-5 text-slate-300">
        {data?.content.slice(0, 60000) ?? "Cargando…"}
      </pre>
    </div>
  );
}

function designCurrent(power: number, voltage: number, phases: number): number {
  if (!power || !voltage) {
    return 0;
  }
  return power / ((phases === 3 ? Math.sqrt(3) * voltage : voltage) * 0.9);
}

export function CircuitTable({ projectId }: { projectId: string }) {
  const pem = usePem(projectId);
  const rows = pem.data?.circuits ?? [];
  return (
    <Card className="overflow-hidden">
      <CardHeader
        title="Circuitos del PEM"
        subtitle={pem.data ? `Versión v${pem.data.project.pem_version ?? 1} · Ib estimada con cos φ 0,9` : "Cargando…"}
      />
      <div className="overflow-x-auto">
        <table className="data-table mt-3">
          <thead>
            <tr>
              <th>Circuito</th>
              <th className="text-right">P</th>
              <th className="text-right">L</th>
              <th className="text-right">Ib</th>
              <th className="text-right">In</th>
              <th className="text-right">S</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((item) => {
              const ib = designCurrent(item.power_w, item.voltage_v, item.phases);
              const low = item.protection_a ? ib > item.protection_a : false;
              return (
                <tr key={item.id}>
                  <td>
                    <span className="mr-2 font-mono text-electric">{item.tag}</span>
                    {item.description}
                  </td>
                  <td className="text-right font-mono">{item.power_w.toLocaleString("es-ES")} W</td>
                  <td className="text-right font-mono">{item.length_m} m</td>
                  <td className="text-right font-mono">{ib.toLocaleString("es-ES", { maximumFractionDigits: 1 })} A</td>
                  <td className={low ? "text-right font-mono text-fault" : "text-right font-mono"}>
                    {item.protection_a ? `${item.protection_a} A` : "—"}
                  </td>
                  <td className="text-right font-mono">{item.section_mm2 ? `${item.section_mm2} mm²` : "—"}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

export function ConnectorStatus() {
  const connectors = useConnectors();
  return (
    <Card>
      <CardHeader title="Conectores" subtitle="Local Bridge no implementado: todo resultado externo es mock" />
      <ul className="space-y-2 px-5 pb-5 pt-3">
        {(connectors.data ?? []).map((item) => (
          <li key={item.id} className="rounded-lg border border-edge bg-deep p-3">
            <div className="flex items-center justify-between gap-2">
              <p className="flex items-center gap-2 text-sm text-white">
                <Plug className="h-3.5 w-3.5 text-ai" />
                {item.name}
              </p>
              <Badge tone={modeView(item.mode).tone}>{modeView(item.mode).text}</Badge>
            </div>
            <p className="mt-1 text-[11px] text-mist">{item.exchange}</p>
            <p className="mt-1 text-xs leading-5 text-slate-300">{item.detail}</p>
          </li>
        ))}
      </ul>
    </Card>
  );
}
