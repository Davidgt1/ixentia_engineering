import { useQueryClient } from "@tanstack/react-query";
import { Bot, CheckCircle2, Lock, Play, XCircle } from "lucide-react";
import { useState } from "react";
import { api, type AgentRun, type Orchestration } from "../lib/api";
import { BY_ID, blockers, PHASES, STATUS_VIEW, statusMap, type Department } from "../lib/departments";
import { useMe, useRuns, useValidations } from "../lib/queries";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { Card } from "./ui/card";
import { Progress } from "./ui/progress";

const REVIEWERS = new Set(["admin", "reviewer"]);

export function AgentPanel({ department, projectId }: { department: Department; projectId: string }) {
  const client = useQueryClient();
  const me = useMe();
  const runs = useRuns();
  const validations = useValidations();
  const [prompt, setPrompt] = useState(department.prompt);
  const [comment, setComment] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const statuses = statusMap(validations.data ?? [], projectId);
  const status = statuses[department.id];
  const view = STATUS_VIEW[status];
  const missing = blockers(department.id, statuses);
  const row = (validations.data ?? []).find((item) => item.project_id === projectId && item.agent_id === department.id);
  const run: AgentRun | undefined = (runs.data ?? []).find((item) => item.id === row?.run_id);
  const canReview = REVIEWERS.has(me.data?.role ?? "");

  const refresh = async () => {
    await Promise.all([
      client.invalidateQueries({ queryKey: ["runs"] }),
      client.invalidateQueries({ queryKey: ["validations"] }),
    ]);
  };

  const launch = async () => {
    setBusy(true);
    setError("");
    try {
      const created = await api<Orchestration>("/api/v1/agents/orchestrations", {
        method: "POST",
        body: JSON.stringify({ project_id: projectId, instruction: prompt.trim(), agents: [department.id] }),
      });
      for (let attempt = 0; attempt < 20; attempt += 1) {
        const state = await api<Orchestration>(`/api/v1/agents/orchestrations/${created.id}`);
        if (state.status !== "queued" && state.status !== "running") {
          break;
        }
        await new Promise((resolve) => setTimeout(resolve, 500));
      }
      await refresh();
      await Promise.all(
        ["artifacts", "proposals", "orchestrations"].map((key) => client.invalidateQueries({ queryKey: [key] })),
      );
    } catch {
      setError("El agente no se ha podido ejecutar.");
    } finally {
      setBusy(false);
    }
  };

  const decide = async (decision: "approved" | "rejected") => {
    setBusy(true);
    setError("");
    try {
      await api(`/api/v1/agents/validations/${projectId}/${department.id}/review`, {
        method: "POST",
        body: JSON.stringify({ decision, comment: comment.trim() }),
      });
      setComment("");
      await refresh();
    } catch {
      setError("La verificación no se ha podido guardar.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card className="p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-raised shadow-glow">
            <Bot className="h-5 w-5 text-ai" />
          </div>
          <div>
            <p className="text-[11px] uppercase tracking-wider text-mist">
              Fase {department.phase} · {PHASES[department.phase]}
            </p>
            <h2 className="font-semibold text-white">{department.agent}</h2>
          </div>
        </div>
        <Badge tone={view.tone}>{view.text}</Badge>
      </div>

      <div className="mt-4">
        <p className="text-[11px] font-semibold uppercase tracking-wider text-mist">Depende de</p>
        {department.requires.length === 0 ? (
          <p className="mt-1 text-sm text-slate-300">Es el primer departamento de la cadena.</p>
        ) : (
          <ul className="mt-2 space-y-1.5">
            {department.requires.map((id) => {
              const item = STATUS_VIEW[statuses[id]];
              return (
                <li key={id} className="flex items-center justify-between text-sm">
                  <span className="text-slate-200">{BY_ID[id].name}</span>
                  <Badge tone={item.tone}>{item.text}</Badge>
                </li>
              );
            })}
          </ul>
        )}
      </div>

      <label className="mt-5 block text-sm text-mist">
        Instrucción al agente
        <textarea
          className="field mt-1.5 h-20 resize-none text-sm"
          maxLength={8000}
          value={prompt}
          onChange={(event) => setPrompt(event.target.value)}
        />
      </label>
      <Button className="mt-3 w-full" type="button" disabled={busy || !projectId || !prompt.trim()} onClick={launch}>
        <Play className="h-4 w-4" /> {row ? "Repetir el trabajo" : "Ejecutar agente"}
      </Button>

      {run ? (
        <div className="mt-5 rounded-lg border border-edge bg-deep p-4">
          <div className="flex items-center justify-between gap-2">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-mist">Último trabajo</p>
            <span className="text-[11px] text-mist">
              {run.created_at ? new Date(`${run.created_at}Z`).toLocaleString("es-ES") : ""}
            </span>
          </div>
          <p className="mt-2 text-sm text-slate-200">{run.output.summary}</p>
          {(run.output.blocking_issues ?? []).slice(0, 3).map((line) => (
            <p key={line} className="mt-1 text-xs text-fault">
              Bloqueo: {line}
            </p>
          ))}
          {(run.output.open_questions ?? []).slice(0, 3).map((line) => (
            <p key={line} className="mt-1 text-xs text-risk">
              Pregunta: {line}
            </p>
          ))}
          {[...run.output.risks, ...run.output.recommended_actions].slice(0, 4).map((line) => (
            <p key={line} className="mt-1 text-xs text-mist">
              · {line}
            </p>
          ))}
          {(run.output.citations ?? []).length > 0 || (run.output.artifacts ?? []).length > 0 ? (
            <p className="mt-2 text-[11px] text-mist">
              {(run.output.citations ?? []).length} citas normativas · {(run.output.artifacts ?? []).length} ficheros
              {run.output.pem_version ? ` · PEM v${run.output.pem_version}` : ""}
            </p>
          ) : null}
          <div className="mt-3 flex items-center gap-3">
            <span className="whitespace-nowrap text-[11px] text-mist">
              Confianza {Math.round(run.output.confidence * 100)} %
            </span>
            <Progress value={run.output.confidence * 100} tone={run.output.confidence >= 0.6 ? "green" : "amber"} />
            <Badge tone="slate">{run.output.provider_mode}</Badge>
          </div>
        </div>
      ) : null}

      {row?.comment && status !== "pending" ? (
        <p className="mt-3 text-xs text-mist">Comentario de la verificación: {row.comment}</p>
      ) : null}

      <div className="mt-5 border-t border-edge pt-4">
        <p className="text-[11px] font-semibold uppercase tracking-wider text-mist">Tu verificación</p>
        {status === "pending" ? (
          <>
            {missing.length > 0 ? (
              <p className="mt-2 flex items-start gap-2 text-xs text-risk">
                <Lock className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                No se puede verificar hasta que estén verificados: {missing.map((id) => BY_ID[id].name).join(", ")}.
              </p>
            ) : null}
            {!canReview ? (
              <p className="mt-2 text-xs text-mist">Solo un administrador o un revisor puede verificar.</p>
            ) : null}
            <textarea
              className="field mt-2 h-16 resize-none text-sm"
              maxLength={500}
              placeholder="Comentario (opcional)"
              value={comment}
              onChange={(event) => setComment(event.target.value)}
            />
            <div className="mt-3 grid grid-cols-2 gap-2">
              <Button
                type="button"
                disabled={busy || !canReview || missing.length > 0}
                onClick={() => decide("approved")}
                className="bg-ok text-night hover:bg-ok/90"
              >
                <CheckCircle2 className="h-4 w-4" /> Verificar
              </Button>
              <Button type="button" variant="outline" disabled={busy || !canReview} onClick={() => decide("rejected")}>
                <XCircle className="h-4 w-4" /> Rechazar
              </Button>
            </div>
          </>
        ) : (
          <p className="mt-2 text-sm text-slate-300">
            {status === "none" && "Ejecuta el agente para que haya un trabajo que revisar."}
            {status === "approved" && "Has dado por bueno este trabajo. Si repites el agente, vuelve a quedar por verificar."}
            {status === "rejected" && "Rechazado. Corrige los datos y repite el trabajo del agente."}
            {status === "outdated" && "Un departamento anterior ha cambiado. Repite el trabajo para volver a verificarlo."}
          </p>
        )}
        {error ? <p className="mt-2 text-sm text-fault">{error}</p> : null}
      </div>
    </Card>
  );
}
