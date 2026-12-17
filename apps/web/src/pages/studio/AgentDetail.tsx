import { ArrowLeft, Copy, Lock, Play, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Badge } from "../../components/ui/badge";
import { Button } from "../../components/ui/button";
import { Card } from "../../components/ui/card";
import { useMe, useProjects } from "../../lib/queries";
import {
  AGENT_STATUS,
  errorText,
  KIND_LABEL,
  slugify,
  studioDate,
  useAgentStatus,
  useAgentVersions,
  useDeleteAgent,
  useDuplicateAgent,
  useRestoreAgent,
  useStudioAgent,
  useTestAgent,
  useUpdateAgent,
  type AgentConfig,
  type StudioAgentDetail,
} from "../../lib/studio";
import { ProjectSelect } from "../Department";
import { GeneralEditor, InstructionsEditor, KnowledgeEditor, SkillsEditor, ToolsEditor } from "./AgentEditors";
import { Notice, SaveBar, Tabs, useIsAdmin, VersionHistory } from "./shared";

type Tab = "overview" | "instructions" | "skills" | "knowledge" | "tools" | "testing" | "history";

const TABS: { id: Tab; label: string }[] = [
  { id: "overview", label: "Resumen" },
  { id: "instructions", label: "Instrucciones" },
  { id: "skills", label: "Skills" },
  { id: "knowledge", label: "Conocimiento" },
  { id: "tools", label: "Herramientas" },
  { id: "testing", label: "Pruebas" },
  { id: "history", label: "Historial" },
];

const SEVERITY_TONE = { info: "slate", warning: "amber", error: "red", blocking: "red" } as const;

function Actions({ agent, onOpen, onDeleted }: { agent: StudioAgentDetail; onOpen: (id: string) => void; onDeleted: () => void }) {
  const status = useAgentStatus(agent.id);
  const duplicate = useDuplicateAgent(agent.id);
  const remove = useDeleteAgent(agent.id);
  const [error, setError] = useState("");
  const run = (action: string) => status.mutate(action, { onError: (exc) => setError(errorText(exc)), onSuccess: () => setError("") });
  const copy = () => {
    const name = `${agent.name} (copia)`.slice(0, 80);
    duplicate.mutate(
      { slug: slugify(`${agent.slug}-copia-${Date.now().toString(36)}`), name },
      { onSuccess: (created) => onOpen(created.id), onError: (exc) => setError(errorText(exc)) },
    );
  };
  const busy = status.isPending || duplicate.isPending || remove.isPending;
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap gap-2">
        {!agent.is_system && agent.status !== "archived" ? (
          <Button
            disabled={busy || (agent.status === "active" && agent.published_version === agent.current_version)}
            onClick={() => run("publish")}
          >
            Publicar v{agent.current_version}
          </Button>
        ) : null}
        {!agent.is_system && agent.status === "active" ? (
          <Button variant="outline" disabled={busy} onClick={() => run("disable")}>
            Desactivar
          </Button>
        ) : null}
        {!agent.is_system && agent.status === "disabled" ? (
          <Button variant="outline" disabled={busy} onClick={() => run("enable")}>
            Activar
          </Button>
        ) : null}
        {!agent.is_system ? (
          <Button
            variant="outline"
            disabled={busy}
            onClick={() => run(agent.status === "archived" ? "unarchive" : "archive")}
          >
            {agent.status === "archived" ? "Desarchivar" : "Archivar"}
          </Button>
        ) : null}
        <Button variant="outline" disabled={busy} onClick={copy}>
          <Copy className="h-4 w-4" />
          Duplicar
        </Button>
        {!agent.is_system && agent.published_version === null ? (
          <Button
            variant="ghost"
            disabled={busy}
            onClick={() => {
              if (window.confirm(`¿Eliminar «${agent.name}» y sus versiones? No se puede deshacer.`)) {
                remove.mutate(undefined, { onSuccess: onDeleted, onError: (exc) => setError(errorText(exc)) });
              }
            }}
          >
            <Trash2 className="h-4 w-4" />
            Eliminar
          </Button>
        ) : null}
      </div>
      {error ? <Notice tone="red">{error}</Notice> : null}
    </div>
  );
}

function TestPanel({ agent }: { agent: StudioAgentDetail }) {
  const projects = useProjects();
  const me = useMe();
  const test = useTestAgent(agent.id);
  const [projectId, setProjectId] = useState("");
  const [instruction, setInstruction] = useState("");
  const chosen = projectId || projects.data?.[0]?.id || "";
  if (me.data?.role === "viewer") {
    return <Notice>El rol de lectura no puede probar agentes.</Notice>;
  }
  if (!agent.executable) {
    return (
      <Notice tone="amber">
        Este agente se puede configurar, pero no se puede ejecutar: no hay proveedor de modelos configurado en el
        servidor. No se simula ninguna respuesta.
      </Notice>
    );
  }
  const result = test.data?.result;
  const needsProject = agent.is_system;
  return (
    <div className="space-y-4">
      <Notice>
        {agent.is_system
          ? "La prueba ejecuta el agente sobre una copia del modelo del proyecto. No guarda resultados, no crea propuestas y no modifica el expediente."
          : "La prueba llama al modelo con las fuentes asignadas. Las propuestas vuelven como sugerencia: no se guardan ni modifican el expediente."}
      </Notice>
      <div className="flex flex-wrap items-end gap-3">
        <ProjectSelect projects={projects.data ?? []} value={chosen} onChange={setProjectId} />
        <input
          className="field min-w-64 flex-1"
          maxLength={2000}
          placeholder="Instrucción opcional para la prueba"
          value={instruction}
          onChange={(event) => setInstruction(event.target.value)}
        />
        <Button
          disabled={(needsProject && !chosen) || test.isPending}
          onClick={() => test.mutate({ project_id: chosen || undefined, instruction })}
        >
          <Play className="h-4 w-4" />
          {test.isPending ? "Ejecutando…" : "Probar"}
        </Button>
      </div>
      {test.isError ? <Notice tone="red">{errorText(test.error)}</Notice> : null}
      {result ? (
        <div className="space-y-4 rounded-lg border border-edge bg-deep p-4">
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone={result.status === "completed" ? "green" : result.status === "blocked" ? "red" : "amber"}>
              {result.status}
            </Badge>
            <Badge tone="blue">{result.provider_mode}</Badge>
            <Badge>No guardado</Badge>
            <span className="text-xs text-mist">
              {test.data?.duration_ms} ms · confianza {Math.round(result.confidence * 100)} %
              {test.data?.model ? ` · ${test.data.model}` : ""}
              {test.data?.input_tokens ? ` · ${test.data.input_tokens + (test.data.output_tokens ?? 0)} tokens` : ""}
            </span>
          </div>
          <p className="text-sm text-white">{result.summary}</p>
          {result.findings.length ? (
            <div>
              <p className="mb-1 text-xs font-semibold uppercase tracking-wider text-mist">Hallazgos</p>
              <ul className="space-y-1">
                {result.findings.map((item, index) => (
                  <li key={index} className="flex items-start gap-2 text-sm text-slate-200">
                    <Badge tone={SEVERITY_TONE[item.severity]}>{item.severity}</Badge>
                    {item.message}
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
          {result.proposed_changes.length ? (
            <div>
              <p className="mb-1 text-xs font-semibold uppercase tracking-wider text-mist">
                Cambios que propondría (no aplicados)
              </p>
              <ul className="space-y-1 text-sm text-slate-200">
                {result.proposed_changes.map((item, index) => (
                  <li key={index}>
                    <span className="font-mono text-electric">{item.target_label}</span> {item.field}: {String(item.before ?? "—")}
                    {" → "}
                    {item.after} · {item.reason}
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
          {result.citations.length ? (
            <div>
              <p className="mb-1 text-xs font-semibold uppercase tracking-wider text-mist">Citas</p>
              <ul className="space-y-1 text-xs text-slate-300">
                {result.citations.map((item, index) => (
                  <li key={index}>
                    {item.itc
                      ? `Fuente: REBT — ${item.itc} — Apartado ${item.section.split(" ")[0] || "sin apartado"} — Página ${item.page_start}`
                      : `Fuente: ${item.document} — ${item.section || "Sin apartado"} — Página ${item.page_start}`}
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
          {[...result.warnings, ...result.open_questions, ...result.blocking_issues].length ? (
            <ul className="list-disc space-y-1 pl-5 text-xs text-risk">
              {[...result.blocking_issues, ...result.open_questions, ...result.warnings].map((item, index) => (
                <li key={index}>{item}</li>
              ))}
            </ul>
          ) : null}
          {test.data?.files.length ? (
            <p className="text-xs text-mist">
              Ficheros que generaría:{" "}
              {test.data.files.map((item) => `${item.name} (${item.connector_mode})`).join(", ")}
            </p>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

export function AgentDetail({
  id,
  onBack,
  onOpen,
}: {
  id: string;
  onBack: () => void;
  onOpen: (id: string) => void;
}) {
  const agent = useStudioAgent(id);
  const versions = useAgentVersions(id);
  const update = useUpdateAgent(id);
  const restore = useRestoreAgent(id);
  const admin = useIsAdmin();
  const [tab, setTab] = useState<Tab>("overview");
  const [draft, setDraft] = useState<AgentConfig | null>(null);
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    setDraft(null);
    setTab("overview");
  }, [id]);
  const data = agent.data;
  if (!data) {
    return <p className="text-sm text-mist">{agent.isError ? errorText(agent.error) : "Cargando…"}</p>;
  }
  const readOnly = !admin || data.is_system || data.status === "archived";
  const config = draft ?? data.config;
  const dirty = draft !== null && JSON.stringify(draft) !== JSON.stringify(data.config);
  const view = AGENT_STATUS[data.status] ?? { text: data.status, tone: "slate" as const };
  const editor = { config, onChange: setDraft, readOnly };
  const save = () =>
    update.mutate(
      { base_version: data.current_version, config, note },
      {
        onSuccess: () => {
          setDraft(null);
          setNote("");
          setError("");
        },
        onError: (exc) => setError(errorText(exc)),
      },
    );
  return (
    <div className="space-y-4">
      <button type="button" onClick={onBack} className="flex items-center gap-1.5 text-sm text-mist hover:text-white">
        <ArrowLeft className="h-4 w-4" />
        Directorio de agentes
      </button>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="flex items-center gap-2 text-2xl font-semibold text-white">
            {data.is_system ? <Lock className="h-5 w-5 text-mist" /> : null}
            {data.name}
          </h2>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <Badge tone={view.tone}>{view.text}</Badge>
            <Badge tone={data.kind === "deterministic" ? "blue" : "cyan"}>{KIND_LABEL[data.kind]}</Badge>
            <span className="font-mono text-xs text-mist">{data.slug}</span>
            <span className="font-mono text-xs text-mist">
              v{data.current_version}
              {data.published_version ? ` · publicada v${data.published_version}` : " · sin publicar"}
            </span>
          </div>
        </div>
        {admin ? <Actions agent={data} onOpen={onOpen} onDeleted={onBack} /> : null}
      </div>
      {data.is_system ? (
        <Notice>
          Agente del sistema. Su lógica es determinista y está en el código; aquí se muestra su configuración real en solo
          lectura. Para variarlo, duplícalo: la copia nace en borrador.
        </Notice>
      ) : null}
      <Card className="overflow-hidden">
        <Tabs tabs={TABS} value={tab} onChange={setTab} />
        {tab === "history" ? (
          <VersionHistory
            versions={versions.data ?? []}
            current={data.current_version}
            field="instructions"
            canRestore={!readOnly}
            restoring={restore.isPending}
            onRestore={(version) =>
              restore.mutate(version, { onSuccess: () => setDraft(null), onError: (exc) => setError(errorText(exc)) })
            }
          />
        ) : (
          <div className="p-5">
            {tab === "overview" ? (
              <div className="space-y-4">
                <GeneralEditor {...editor} />
                <p className="text-xs text-mist">
                  Salida: contrato <span className="font-mono">{config.output_schema}</span> · Actualizado{" "}
                  {studioDate(data.updated_at)}
                </p>
              </div>
            ) : null}
            {tab === "instructions" ? <InstructionsEditor {...editor} /> : null}
            {tab === "skills" ? <SkillsEditor {...editor} /> : null}
            {tab === "knowledge" ? <KnowledgeEditor {...editor} /> : null}
            {tab === "tools" ? <ToolsEditor {...editor} /> : null}
            {tab === "testing" ? <TestPanel agent={data} /> : null}
          </div>
        )}
        {error ? (
          <div className="px-5 pb-4">
            <Notice tone="red">{error}</Notice>
          </div>
        ) : null}
        <SaveBar
          dirty={dirty && !readOnly}
          saving={update.isPending}
          note={note}
          onNote={setNote}
          onSave={save}
          onReset={() => setDraft(null)}
        />
      </Card>
    </div>
  );
}
