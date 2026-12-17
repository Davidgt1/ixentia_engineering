import { useQueryClient } from "@tanstack/react-query";
import { ChevronDown, CircleStop, Send, Sparkles } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { ApiError, api, type Orchestration, type WorkspaceChat } from "../lib/api";
import { useCodexModels } from "../lib/queries";
import { cn } from "../lib/utils";
import { TASK_VIEW } from "./EngineeringPanels";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { Card } from "./ui/card";

const QUICK = [
  "Prepara el expediente completo",
  "Revisa el cálculo de secciones y caídas de tensión",
  "Genera el presupuesto y la exportación a Menfis",
  "Dibuja el unifilar",
];

const RUNNING = new Set(["queued", "running"]);

export function AssistantPanel({
  projectId,
  scope,
  intake,
  pending = [],
  ready,
  orchestrations,
  current,
  onSelect,
}: {
  projectId: string;
  scope: string;
  intake: boolean;
  pending?: string[];
  ready: boolean;
  orchestrations: Orchestration[];
  current: string;
  onSelect: (id: string) => void;
}) {
  const client = useQueryClient();
  const models = useCodexModels();
  const [instruction, setInstruction] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [model, setModel] = useState(() => sessionStorage.getItem("ixentia.model") ?? "");
  const [thread, setThread] = useState<{ role: "user" | "assistant"; content: string; choices?: string[] }[]>([]);
  const catalog = models.data ?? [];
  const chosen = catalog.find((item) => item.id === model && item.available) ?? catalog.find((item) => item.available);

  useEffect(() => {
    if (chosen && chosen.id !== model) {
      setModel(chosen.id);
    }
  }, [chosen, model]);

  useEffect(() => {
    setThread([]);
    setError("");
    setInstruction("");
  }, [projectId, scope]);

  const ask = async (text: string) => {
    if (!intake && !chosen) {
      setError(chatError(503));
      return;
    }
    const next = [...thread, { role: "user" as const, content: text }];
    setThread(next);
    setInstruction("");
    setBusy(true);
    setError("");
    try {
      const reply = await api<WorkspaceChat>("/api/v1/agents/workspace/chat", {
        method: "POST",
        body: JSON.stringify({
          project_id: projectId,
          model: chosen?.id ?? "premisas",
          messages: next.slice(-12),
        }),
      });
      setThread((items) => [...items, { role: "assistant", content: reply.text, choices: reply.choices ?? [] }]);
      await client.invalidateQueries({ queryKey: ["pem", projectId] });
      if (reply.status === "started") {
        if (reply.orchestration_id) {
          onSelect(reply.orchestration_id);
        }
        await client.invalidateQueries({ queryKey: ["orchestrations", projectId] });
        await client.invalidateQueries({ queryKey: ["proposals", projectId] });
        await client.invalidateQueries({ queryKey: ["artifacts", projectId] });
      }
    } catch (caught) {
      setError(chatError(caught instanceof ApiError ? caught.status : 0));
    } finally {
      setBusy(false);
    }
  };

  const send = async (text: string) => {
    setBusy(true);
    setError("");
    try {
      const created = await api<Orchestration>("/api/v1/agents/orchestrations", {
        method: "POST",
        body: JSON.stringify({ project_id: projectId, instruction: text }),
      });
      await client.invalidateQueries({ queryKey: ["orchestrations", projectId] });
      onSelect(created.id);
    } catch {
      setError("El orquestador no ha aceptado la petición. Puede haber demasiadas en curso o falta de permisos.");
    } finally {
      setBusy(false);
    }
  };

  const cancel = async (id: string) => {
    try {
      await api(`/api/v1/agents/orchestrations/${id}/cancel`, { method: "POST" });
    } finally {
      await client.invalidateQueries({ queryKey: ["orchestrations", projectId] });
      await client.invalidateQueries({ queryKey: ["orchestration", id] });
    }
  };

  return (
    <Card className="flex min-h-0 w-full flex-1 flex-col overflow-hidden p-4">
      <div className="flex items-center gap-3">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-raised shadow-glow">
          <Sparkles className="h-4 w-4 text-ai" />
        </div>
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold text-white">Asistente</p>
          <p className="truncate text-[11px] text-mist">
            {pending.length > 0
              ? "Te pregunto lo que falta. Pulsa un botón o escríbelo."
              : intake
                ? "Pide las premisas y lanza a los agentes."
                : "Escribe el cambio. Una persona acepta el trabajo."}
          </p>
        </div>
      </div>
      <div className="mt-4 min-h-0 flex-1 space-y-3 overflow-y-auto pr-1">
        {thread.map((item, index) => (
          <div
            key={index}
            className={
              item.role === "user"
                ? "ml-8 rounded-lg rounded-tr-sm bg-electric/15 px-3 py-2 text-sm text-white"
                : "mr-6 rounded-lg rounded-tl-sm border border-edge bg-deep px-3 py-2 text-sm text-slate-200"
            }
          >
            <p className="whitespace-pre-wrap">{item.content}</p>
            {item.role === "assistant" && item.choices && item.choices.length > 0 && index === thread.length - 1 ? (
              <span className="mt-2 flex flex-wrap gap-1.5">
                {item.choices.map((choice) => (
                  <button
                    key={choice}
                    type="button"
                    disabled={busy}
                    onClick={() => void ask(choice)}
                    className="rounded-full border border-edge bg-panel px-2.5 py-1 text-[11px] text-slate-200 hover:border-electric hover:text-white disabled:opacity-50"
                  >
                    {choice}
                  </button>
                ))}
              </span>
            ) : null}
          </div>
        ))}
        {thread.length === 0 && pending[0] ? (
          <div className="mr-6 rounded-lg rounded-tl-sm border border-edge bg-deep px-3 py-2 text-sm text-slate-200">
            <p>Siguiente premisa. Pulsa un botón o escríbela.</p>
            <p className="mt-2">{pending[0]}</p>
            {premiseChoices(pending[0]).length > 0 ? (
              <div className="mt-2 flex flex-wrap gap-1.5">
                {premiseChoices(pending[0]).map((choice) => (
                  <button
                    key={choice}
                    type="button"
                    disabled={busy || !ready}
                    onClick={() => void ask(choice)}
                    className="rounded-full border border-edge bg-panel px-2.5 py-1 text-[11px] text-slate-200 hover:border-electric hover:text-white disabled:opacity-50"
                  >
                    {choice}
                  </button>
                ))}
              </div>
            ) : null}
          </div>
        ) : null}
        {orchestrations.slice(0, 4).map((item) => {
          const view = TASK_VIEW[item.status] ?? { text: item.status, tone: "slate" as const };
          return (
            <div
              key={item.id}
              className={cn(
                "rounded-lg border px-3 py-2 text-xs",
                item.id === current ? "border-electric bg-deep" : "border-edge bg-deep",
              )}
            >
              <button type="button" onClick={() => onSelect(item.id)} className="block w-full text-left">
                <span className="flex items-center justify-between gap-2">
                  <span className="text-slate-200">Orquestador · {item.plan.length} agentes</span>
                  <Badge tone={view.tone} pulse={RUNNING.has(item.status)}>
                    {view.text}
                  </Badge>
                </span>
                <span className="mt-1 block text-mist">{item.instruction}</span>
              </button>
              {RUNNING.has(item.status) ? (
                <button type="button" className="mt-1 inline-flex items-center gap-1 text-[11px] text-fault" onClick={() => cancel(item.id)}>
                  <CircleStop className="h-3 w-3" /> Cancelar
                </button>
              ) : null}
            </div>
          );
        })}
        {thread.length === 0 && orchestrations.length === 0 ? (
          <p className="text-sm text-mist">
            {intake
              ? "Describe qué quiere el cliente. Si falta una premisa, te la pido antes de generar el documento."
              : "Pide un cambio de esta parte. El documento se reescribe cuando el expediente cambia."}
          </p>
        ) : null}
      </div>
      {intake || pending.length > 0 ? null : (
        <div className="mt-3 flex flex-wrap gap-1.5">
          {QUICK.map((text) => (
            <button
              key={text}
              type="button"
              disabled={busy}
              onClick={() => send(text)}
              className="rounded-full border border-edge px-2.5 py-1 text-[11px] text-slate-300 hover:border-electric hover:text-white disabled:opacity-50"
            >
              {text}
            </button>
          ))}
        </div>
      )}
      <form
        className="mt-3"
        onSubmit={(event) => {
          event.preventDefault();
          const min = pending.length > 0 ? 1 : 3;
          if (instruction.trim().length >= min) {
            void ask(instruction.trim());
          }
        }}
      >
        <div className="rounded-xl border border-edge bg-deep focus-within:border-electric focus-within:shadow-glow">
          <textarea
            className="block max-h-40 min-h-[4.5rem] w-full resize-none bg-transparent px-3 pt-3 text-sm text-slate-100 outline-none placeholder:text-mist/60"
            maxLength={4000}
            placeholder={
              pending.length > 0
                ? "Escribe la premisa que te estoy pidiendo"
                : intake
                  ? "Describe el encargo, el local y los equipos"
                  : "Escribe el cambio que quieres en el proyecto"
            }
            value={instruction}
            onChange={(event) => setInstruction(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                const min = pending.length > 0 ? 1 : 3;
                if (!busy && ready && (intake || chosen) && instruction.trim().length >= min) {
                  event.currentTarget.form?.requestSubmit();
                }
              }
            }}
          />
          <div className="flex items-center justify-between gap-2 px-1.5 pb-1.5">
            <ModelMenu
              catalog={catalog}
              chosenId={chosen?.id ?? ""}
              onChoose={(id) => {
                setModel(id);
                sessionStorage.setItem("ixentia.model", id);
              }}
            />
            <Button
              className="h-7 w-7 shrink-0 rounded-full p-0"
              type="submit"
              aria-label="Enviar"
              disabled={busy || !ready || (!intake && !chosen) || instruction.trim().length < (pending.length > 0 ? 1 : 3)}
            >
              <Send className="h-3.5 w-3.5" />
            </Button>
          </div>
        </div>
      </form>
      {error ? <p className="mt-2 text-sm text-fault">{error}</p> : null}
      <p className="mt-3 text-[11px] leading-4 text-mist">El modelo lee el proyecto y no lo modifica. Aceptar el trabajo lo hace una persona.</p>
    </Card>
  );
}

function ModelMenu({
  catalog,
  chosenId,
  onChoose,
}: {
  catalog: { id: string; label: string; available: boolean }[];
  chosenId: string;
  onChoose: (id: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const chosen = catalog.find((item) => item.id === chosenId);

  useEffect(() => {
    if (!open) {
      return;
    }
    const close = (event: MouseEvent) => {
      if (!root.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, [open]);

  return (
    <div ref={root} className="relative min-w-0">
      <button
        type="button"
        className="flex max-w-[16rem] items-center gap-1 rounded-full px-2 py-1 text-xs text-slate-300 hover:bg-raised hover:text-white"
        aria-haspopup="listbox"
        aria-expanded={open}
        onClick={() => setOpen((value) => !value)}
      >
        <span className="truncate">{chosen?.label ?? (catalog.length === 0 ? "Cargando modelos…" : "Sin modelo")}</span>
        <ChevronDown className="h-3.5 w-3.5 shrink-0 text-mist" />
      </button>
      {open ? (
        <ul role="listbox" className="absolute bottom-full left-0 z-30 mb-1 max-h-64 w-60 overflow-auto rounded-lg border border-edge bg-panel py-1 shadow-panel">
          {catalog.map((item) => (
            <li key={item.id}>
              <button
                type="button"
                role="option"
                aria-selected={item.id === chosenId}
                disabled={!item.available}
                className={cn(
                  "flex w-full items-center justify-between gap-3 px-3 py-1.5 text-left text-xs",
                  item.id === chosenId ? "bg-deep text-white" : "text-slate-300",
                  item.available ? "hover:bg-deep hover:text-white" : "cursor-not-allowed opacity-45",
                )}
                onClick={() => {
                  if (!item.available) {
                    return;
                  }
                  onChoose(item.id);
                  setOpen(false);
                }}
              >
                <span className="truncate">{item.label}</span>
                {item.available ? null : <span className="shrink-0 text-[10px] text-mist">no disponible</span>}
              </button>
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}

function premiseChoices(line: string): string[] {
  if (line.startsWith("Trámite:")) {
    return ["Legalización", "Ejecución"];
  }
  if (line.startsWith("Uso:")) {
    return ["Bar", "Restaurante", "Cafetería", "Hotel", "Comercio", "Oficina", "Óptica"];
  }
  if (line.startsWith("Suministro:")) {
    return [
      "230 V monofásico, tierra TT",
      "400 V trifásico, tierra TT",
      "400 V trifásico, tierra TN",
      "400 V trifásico, tierra IT",
    ];
  }
  if (line.startsWith("Simultaneidad:")) {
    return ["0,6", "0,8", "1"];
  }
  if (line.startsWith("Iluminación:") || line.startsWith("Emergencias:") || line.startsWith("Planos:")) {
    return ["Sí", "No"];
  }
  return [];
}

function chatError(status: number): string {
  if (status === 403) {
    return "No tienes permiso para guardar el expediente.";
  }
  if (status === 503) {
    return "OpenAI no está configurado. Añade la clave en el servicio y vuelve a crear agent-service.";
  }
  if (status === 422) {
    return "Ese modelo no está disponible en esta cuenta.";
  }
  if (status === 429) {
    return "Hay demasiadas peticiones. Espera un momento.";
  }
  if (status === 504) {
    return "El modelo ha tardado demasiado.";
  }
  return "El modelo no ha respondido.";
}
