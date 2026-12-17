import { useState } from "react";
import { Markdown } from "../../components/Markdown";
import { Badge } from "../../components/ui/badge";
import { knowledgeTypeLabel } from "../../lib/library";
import {
  AGENT_STATUS,
  KIND_LABEL,
  TOOL_ACCESS,
  useStudioKnowledge,
  useStudioModels,
  useStudioSkills,
  useStudioTools,
  type AgentConfig,
  type SkillRef,
} from "../../lib/studio";
import { cn } from "../../lib/utils";
import { FieldLabel, Notice } from "./shared";

type Editor = { config: AgentConfig; onChange: (config: AgentConfig) => void; readOnly: boolean };

export function GeneralEditor({ config, onChange, readOnly }: Editor) {
  const models = useStudioModels();
  const set = (patch: Partial<AgentConfig>) => onChange({ ...config, ...patch });
  const limits = (patch: Partial<AgentConfig["limits"]>) => set({ limits: { ...config.limits, ...patch } });
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <FieldLabel label="Nombre">
        <input
          className="field"
          disabled={readOnly}
          maxLength={80}
          value={config.name}
          onChange={(event) => set({ name: event.target.value })}
        />
      </FieldLabel>
      <FieldLabel label="Departamento" hint="Etiqueta para agrupar; no cambia la jerarquía de validación.">
        <input
          className="field"
          disabled={readOnly}
          maxLength={40}
          value={config.department}
          onChange={(event) => set({ department: event.target.value })}
        />
      </FieldLabel>
      <FieldLabel label="Descripción">
        <textarea
          className="field h-20 resize-none"
          disabled={readOnly}
          maxLength={500}
          value={config.description}
          onChange={(event) => set({ description: event.target.value })}
        />
      </FieldLabel>
      <div className="space-y-4">
        <FieldLabel label="Tipo">
          <select
            className="field"
            disabled={readOnly || config.kind === "deterministic"}
            value={config.kind}
            onChange={(event) => set({ kind: event.target.value as AgentConfig["kind"] })}
          >
            {config.kind === "deterministic" ? <option value="deterministic">{KIND_LABEL.deterministic}</option> : null}
            <option value="llm">{KIND_LABEL.llm}</option>
            <option value="hybrid">{KIND_LABEL.hybrid}</option>
          </select>
        </FieldLabel>
        <FieldLabel
          label="Modelo"
          hint="Solo aparecen modelos configurados en el servidor. Sin modelo se usará el predeterminado."
        >
          <select
            className="field"
            disabled={readOnly || config.kind === "deterministic"}
            value={config.model}
            onChange={(event) => set({ model: event.target.value })}
          >
            <option value="">{config.kind === "deterministic" ? "No usa modelo" : "Predeterminado del servidor"}</option>
            {(models.data ?? [])
              .filter((item) => item.available || item.id === config.model)
              .map((item) => (
                <option key={item.id} value={item.id}>
                  {item.id} ({item.provider})
                </option>
              ))}
          </select>
        </FieldLabel>
      </div>
      <FieldLabel label="Pasos máximos" hint="Entre 1 y 20.">
        <input
          type="number"
          className="field"
          min={1}
          max={20}
          disabled={readOnly}
          value={config.limits.max_steps}
          onChange={(event) => limits({ max_steps: Number(event.target.value) })}
        />
      </FieldLabel>
      <FieldLabel label="Tiempo máximo (s)" hint="Entre 5 y 300.">
        <input
          type="number"
          className="field"
          min={5}
          max={300}
          disabled={readOnly}
          value={config.limits.timeout_s}
          onChange={(event) => limits({ timeout_s: Number(event.target.value) })}
        />
      </FieldLabel>
    </div>
  );
}

export function InstructionsEditor({ config, onChange, readOnly }: Editor) {
  const [mode, setMode] = useState<"split" | "preview">(readOnly ? "preview" : "split");
  return (
    <div className="space-y-3">
      {!readOnly ? (
        <div className="flex items-center justify-between gap-3">
          <p className="text-xs text-mist">
            Markdown. Las instrucciones se guardan como datos; los documentos recuperados nunca se mezclan con ellas.
          </p>
          <div className="flex gap-1">
            {(["split", "preview"] as const).map((item) => (
              <button
                key={item}
                type="button"
                onClick={() => setMode(item)}
                className={cn(
                  "rounded-md px-2.5 py-1 text-xs",
                  mode === item ? "bg-electric/15 text-electric" : "text-mist hover:text-white",
                )}
              >
                {item === "split" ? "Editor y vista" : "Solo vista"}
              </button>
            ))}
          </div>
        </div>
      ) : null}
      <div className={cn("grid gap-4", mode === "split" && !readOnly && "lg:grid-cols-2")}>
        {mode === "split" && !readOnly ? (
          <div>
            <textarea
              className="field h-[420px] resize-y font-mono text-xs leading-5"
              maxLength={20000}
              value={config.instructions}
              onChange={(event) => onChange({ ...config, instructions: event.target.value })}
            />
            <p className="mt-1 text-right text-[11px] text-mist">{config.instructions.length} / 20000</p>
          </div>
        ) : null}
        <div className="max-h-[460px] overflow-y-auto rounded-lg border border-edge bg-deep p-4">
          {config.instructions.trim() ? <Markdown source={config.instructions} /> : <p className="text-sm text-mist">Sin instrucciones.</p>}
        </div>
      </div>
    </div>
  );
}

export function SkillsEditor({ config, onChange, readOnly }: Editor) {
  const skills = useStudioSkills();
  const chosen = new Map(config.skills.map((item) => [item.skill_id, item]));
  const toggle = (slug: string) => {
    const next: SkillRef[] = chosen.has(slug)
      ? config.skills.filter((item) => item.skill_id !== slug)
      : [...config.skills, { skill_id: slug, version: null }];
    onChange({ ...config, skills: next });
  };
  const pin = (slug: string, version: number | null) =>
    onChange({ ...config, skills: config.skills.map((item) => (item.skill_id === slug ? { ...item, version } : item)) });
  const list = (skills.data ?? []).filter((item) => item.status !== "archived" || chosen.has(item.slug));
  return (
    <div className="space-y-3">
      <Notice>
        Una skill puede usarse en varios agentes. Sin versión fijada, el agente usa la última. Para publicar el agente,
        todas sus skills deben estar publicadas.
      </Notice>
      <ul className="grid gap-2 md:grid-cols-2">
        {list
          .filter((item) => !readOnly || chosen.has(item.slug))
          .map((item) => {
            const ref = chosen.get(item.slug);
            const view = AGENT_STATUS[item.status] ?? { text: item.status, tone: "slate" as const };
            return (
              <li
                key={item.id}
                className={cn("rounded-lg border bg-deep p-3", ref ? "border-electric/60" : "border-edge")}
              >
                <div className="flex items-start gap-3">
                  {!readOnly ? (
                    <input
                      type="checkbox"
                      className="mt-1 accent-[#00A8FF]"
                      checked={Boolean(ref)}
                      onChange={() => toggle(item.slug)}
                      aria-label={`Asignar ${item.name}`}
                    />
                  ) : null}
                  <div className="min-w-0 flex-1">
                    <p className="flex flex-wrap items-center gap-2 text-sm font-medium text-white">
                      {item.name}
                      <span className="font-mono text-[11px] text-mist">{item.slug}</span>
                      <Badge tone={view.tone}>{view.text}</Badge>
                      {item.is_system ? <Badge tone="blue">Sistema</Badge> : null}
                    </p>
                    <p className="mt-1 line-clamp-2 text-xs text-mist">{item.description}</p>
                    {ref ? (
                      <div className="mt-2 flex items-center gap-2 text-xs text-slate-300">
                        Versión
                        <select
                          className="field w-auto py-1 text-xs"
                          disabled={readOnly}
                          value={ref.version ?? ""}
                          onChange={(event) => pin(item.slug, event.target.value ? Number(event.target.value) : null)}
                        >
                          <option value="">Última (v{item.current_version})</option>
                          {Array.from({ length: item.current_version }, (_, index) => item.current_version - index).map(
                            (version) => (
                              <option key={version} value={version}>
                                v{version}
                              </option>
                            ),
                          )}
                        </select>
                      </div>
                    ) : null}
                  </div>
                </div>
              </li>
            );
          })}
      </ul>
      {readOnly && config.skills.length === 0 ? <p className="text-sm text-mist">Sin skills asignadas.</p> : null}
    </div>
  );
}

export function ToolsEditor({ config, onChange, readOnly }: Editor) {
  const tools = useStudioTools();
  const toggle = (id: string) =>
    onChange({
      ...config,
      tools: config.tools.includes(id) ? config.tools.filter((item) => item !== id) : [...config.tools, id],
    });
  return (
    <div className="space-y-3">
      <Notice>
        Solo se listan herramientas que existen. Ninguna modifica un expediente directamente: los cambios salen como
        propuestas que acepta una persona.
      </Notice>
      <ul className="grid gap-2 md:grid-cols-2">
        {(tools.data ?? [])
          .filter((item) => !readOnly || config.tools.includes(item.id))
          .map((item) => (
            <li key={item.id} className="flex items-start gap-3 rounded-lg border border-edge bg-deep p-3">
              {!readOnly ? (
                <input
                  type="checkbox"
                  className="mt-1 accent-[#00A8FF]"
                  checked={config.tools.includes(item.id)}
                  onChange={() => toggle(item.id)}
                  aria-label={`Asignar ${item.name}`}
                />
              ) : null}
              <div>
                <p className="flex flex-wrap items-center gap-2 text-sm font-medium text-white">
                  {item.name}
                  <Badge tone={item.mode === "real" ? "green" : "amber"}>{item.mode === "real" ? "Real" : "Mock"}</Badge>
                  <span className="text-[11px] text-mist">{TOOL_ACCESS[item.access]}</span>
                </p>
                <p className="mt-1 text-xs text-mist">{item.description}</p>
              </div>
            </li>
          ))}
      </ul>
    </div>
  );
}

export function KnowledgeEditor({ config, onChange, readOnly }: Editor) {
  const sources = useStudioKnowledge();
  const toggle = (id: string) =>
    onChange({
      ...config,
      knowledge: config.knowledge.includes(id) ? config.knowledge.filter((item) => item !== id) : [...config.knowledge, id],
    });
  return (
    <div className="space-y-3">
      <Notice>
        El agente solo busca en las fuentes marcadas y solo puede citar fragmentos recuperados en esa ejecución. Un
        documento archivado no aparece aquí.
      </Notice>
      <ul className="space-y-2">
        {(sources.data ?? []).map((item) => (
          <li key={item.id} className="flex items-start gap-3 rounded-lg border border-edge bg-deep p-3">
            {!readOnly ? (
              <input
                type="checkbox"
                className="mt-1 accent-[#00A8FF]"
                checked={config.knowledge.includes(item.id)}
                onChange={() => toggle(item.id)}
                aria-label={`Asignar ${item.name}`}
              />
            ) : null}
            <div>
              <p className="flex flex-wrap items-center gap-2 text-sm font-medium text-white">
                {item.name}
                <Badge tone={item.available ? "green" : "red"}>{item.available ? "Indexado" : "No disponible"}</Badge>
                {readOnly && !config.knowledge.includes(item.id) ? <Badge>No asignado</Badge> : null}
              </p>
              <p className="mt-1 text-xs text-mist">
                {knowledgeTypeLabel(item.knowledge_type)} · {item.chunks} fragmentos · {item.detail}
              </p>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
