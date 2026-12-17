import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api, type AgentRun } from "../lib/api";
import { BY_ID, STATUS_VIEW, statusMap, type Part } from "../lib/departments";
import { useMe, useRuns, useValidations } from "../lib/queries";
import { ProposalReview } from "./EngineeringPanels";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { Card, CardHeader } from "./ui/card";

const REVIEWERS = new Set(["admin", "reviewer"]);

export function PartRecord({ part, projectId }: { part: Part; projectId: string }) {
  const runs = useRuns();
  const validations = useValidations();
  const history = (runs.data ?? [])
    .filter((item) => item.project_id === projectId && part.agents.includes(item.agent_id as Part["agents"][number]))
    .sort((left, right) => (right.created_at ?? "").localeCompare(left.created_at ?? ""));
  const latest = new Map<string, AgentRun>();
  for (const run of history) {
    if (!latest.has(run.agent_id)) {
      latest.set(run.agent_id, run);
    }
  }
  const statuses = statusMap(validations.data ?? [], projectId);

  return (
    <div className="space-y-4">
      <Card className="p-5">
        <p className="text-[11px] font-semibold uppercase tracking-wider text-mist">Parte del expediente</p>
        <p className="mt-2 text-sm leading-6 text-slate-200">{part.about}</p>
        <ul className="mt-4 space-y-3">
          {part.agents.map((agentId) => {
            const run = latest.get(agentId);
            const view = STATUS_VIEW[statuses[agentId]];
            return (
              <li key={agentId} className="rounded-lg border border-edge bg-deep px-3 py-3">
                <div className="flex items-center justify-between gap-3">
                  <p className="text-sm font-medium text-white">{BY_ID[agentId].name}</p>
                  <Badge tone={view.tone}>{view.text}</Badge>
                </div>
                <p className="mt-1 text-sm text-slate-300">{run?.output.summary || "Todavía no hay un trabajo en este proyecto."}</p>
              </li>
            );
          })}
        </ul>
      </Card>
      <Decision part={part} projectId={projectId} />
      <Card>
        <CardHeader title="Historial" subtitle="Trabajos de esta parte, del más reciente al más antiguo" />
        <ul className="divide-y divide-edge/70 px-5 py-2">
          {history.length === 0 ? <li className="py-4 text-sm text-mist">Sin trabajos registrados.</li> : null}
          {history.map((run) => (
            <li key={run.id} className="py-3">
              <div className="flex items-center justify-between gap-3">
                <p className="text-sm text-white">{BY_ID[run.agent_id as Part["agents"][number]]?.name ?? run.agent_id}</p>
                <time className="text-[11px] text-mist">
                  {run.created_at ? new Date(`${run.created_at}Z`).toLocaleString("es-ES") : ""}
                </time>
              </div>
              <p className="mt-1 text-sm text-slate-300">{run.output.summary}</p>
            </li>
          ))}
        </ul>
      </Card>
      <ProposalReview projectId={projectId} agents={part.agents} />
    </div>
  );
}

function Decision({ part, projectId }: { part: Part; projectId: string }) {
  const client = useQueryClient();
  const me = useMe();
  const validations = useValidations();
  const [comment, setComment] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const canReview = REVIEWERS.has(me.data?.role ?? "");
  const rows = (validations.data ?? []).filter((item) => item.project_id === projectId && part.agents.includes(item.agent_id as Part["agents"][number]));
  if (!canReview || rows.length === 0) {
    return null;
  }

  const decide = async (agentId: string, decision: "approved" | "rejected") => {
    setBusy(agentId);
    setError("");
    try {
      await api(`/api/v1/agents/validations/${projectId}/${agentId}/review`, {
        method: "POST",
        body: JSON.stringify({ decision, comment: comment.trim() }),
      });
      setComment("");
      await client.invalidateQueries({ queryKey: ["validations"] });
    } catch {
      setError("La decisión no se ha podido guardar.");
    } finally {
      setBusy("");
    }
  };

  return (
    <Card className="p-5">
      <p className="text-[11px] font-semibold uppercase tracking-wider text-mist">Decisión de la persona</p>
      <label className="mt-3 block text-sm text-mist">
        Comentario
        <input className="field mt-1.5" maxLength={2000} value={comment} onChange={(event) => setComment(event.target.value)} />
      </label>
      <ul className="mt-3 space-y-2">
        {rows.map((row) => (
          <li key={row.agent_id} className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-sm text-slate-200">{BY_ID[row.agent_id as Part["agents"][number]].name}</span>
            <span className="flex gap-2">
              <Button type="button" disabled={Boolean(busy)} onClick={() => void decide(row.agent_id, "approved")}>
                Verificar
              </Button>
              <Button type="button" variant="outline" disabled={Boolean(busy)} onClick={() => void decide(row.agent_id, "rejected")}>
                Rechazar
              </Button>
            </span>
          </li>
        ))}
      </ul>
      {error ? <p className="mt-2 text-sm text-fault">{error}</p> : null}
    </Card>
  );
}
