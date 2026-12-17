import { ArrowLeft, Sparkles } from "lucide-react";
import { useState } from "react";
import { Button } from "../../components/ui/button";
import { Card } from "../../components/ui/card";
import { errorText, slugify, useCreateAgent, useGenerateAgent, useStudioModels, type AgentConfig } from "../../lib/studio";
import { GeneralEditor, InstructionsEditor, KnowledgeEditor, SkillsEditor, ToolsEditor } from "./AgentEditors";
import { FieldLabel, Notice, Tabs } from "./shared";

type Step = "general" | "instructions" | "skills" | "knowledge" | "tools";

const STEPS: { id: Step; label: string }[] = [
  { id: "general", label: "1. Datos" },
  { id: "instructions", label: "2. Instrucciones" },
  { id: "skills", label: "3. Skills" },
  { id: "knowledge", label: "4. Conocimiento" },
  { id: "tools", label: "5. Herramientas" },
];

const TEMPLATE = `# Objetivo

Qué decide o redacta este agente y para qué fase del proyecto.

## Datos de entrada

- Modelo eléctrico del proyecto (PEM).

## Criterios

- Cita siempre ITC, apartado y página. Si no hay fuente, dilo y no inventes la referencia.
- Las propuestas de cambio las acepta una persona.

## Formato de salida

Resumen, hallazgos, citas y propuestas según el contrato AgentResult.
`;

const EMPTY: AgentConfig = {
  schema_version: 1,
  name: "",
  description: "",
  kind: "llm",
  department: "",
  instructions: TEMPLATE,
  skills: [],
  tools: ["project.read", "knowledge.search"],
  knowledge: ["rebt-boe-codigo-326"],
  model: "",
  output_schema: "AgentResult",
  limits: { max_steps: 6, timeout_s: 60, max_output_tokens: 2000 },
};

export function AgentBuilder({ onBack, onCreated }: { onBack: () => void; onCreated: (id: string) => void }) {
  const create = useCreateAgent();
  const generate = useGenerateAgent();
  const models = useStudioModels();
  const llm = (models.data ?? []).some((item) => item.available);
  const [step, setStep] = useState<Step>("general");
  const [config, setConfig] = useState<AgentConfig>(EMPTY);
  const [slug, setSlug] = useState("");
  const [slugTouched, setSlugTouched] = useState(false);
  const [prompt, setPrompt] = useState("");
  const [generating, setGenerating] = useState(false);
  const [warnings, setWarnings] = useState<string[]>([]);
  const finalSlug = slugTouched ? slug : slugify(config.name);
  const valid = config.name.trim().length >= 2 && /^[a-z0-9][a-z0-9-]{2,62}$/.test(finalSlug);
  const editor = { config, onChange: setConfig, readOnly: false };
  const index = STEPS.findIndex((item) => item.id === step);
  return (
    <div className="space-y-4">
      <button type="button" onClick={onBack} className="flex items-center gap-1.5 text-sm text-mist hover:text-white">
        <ArrowLeft className="h-4 w-4" />
        Directorio de agentes
      </button>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold text-white">Agent Builder</h2>
          <p className="mt-1 text-sm text-mist">El agente nace en borrador. Para activarlo hay que publicarlo.</p>
        </div>
        <Button
          variant="outline"
          disabled={!llm}
          title={llm ? "Pide un borrador. No se guarda hasta que pulses Crear borrador." : "No hay proveedor de modelos configurado."}
          onClick={() => setGenerating((open) => !open)}
        >
          <Sparkles className="h-4 w-4" />
          Generar configuración con IA
        </Button>
      </div>
      {generating ? (
        <Card className="space-y-3 p-5">
          <FieldLabel label="Qué debe hacer el agente" hint="Mínimo 20 caracteres. El borrador usa solo skills, herramientas y fuentes que existen.">
            <textarea className="field min-h-24" maxLength={2000} value={prompt} onChange={(event) => setPrompt(event.target.value)} />
          </FieldLabel>
          <Button
            disabled={prompt.trim().length < 20 || generate.isPending}
            onClick={() =>
              generate.mutate(prompt.trim(), {
                onSuccess: (draft) => {
                  setConfig({ ...EMPTY, ...draft.config });
                  setSlug(draft.slug);
                  setSlugTouched(true);
                  setWarnings(draft.warnings);
                  setGenerating(false);
                },
              })
            }
          >
            {generate.isPending ? "Generando…" : "Crear borrador con IA"}
          </Button>
          {generate.isError ? <Notice tone="red">{errorText(generate.error)}</Notice> : null}
        </Card>
      ) : null}
      {warnings.length ? (
        <Notice tone="amber">{warnings.join(" ")} Revisa el borrador antes de crearlo: no se ha guardado.</Notice>
      ) : null}
      <Card className="overflow-hidden">
        <Tabs tabs={STEPS} value={step} onChange={setStep} />
        <div className="space-y-4 p-5">
          {step === "general" ? (
            <>
              <GeneralEditor {...editor} />
              <FieldLabel
                label="Identificador"
                hint="Minúsculas, números y guiones. Es único en tu organización y no se puede cambiar."
              >
                <input
                  className="field font-mono"
                  maxLength={63}
                  value={finalSlug}
                  onChange={(event) => {
                    setSlugTouched(true);
                    setSlug(event.target.value.toLowerCase());
                  }}
                />
              </FieldLabel>
            </>
          ) : null}
          {step === "instructions" ? <InstructionsEditor {...editor} /> : null}
          {step === "skills" ? <SkillsEditor {...editor} /> : null}
          {step === "knowledge" ? <KnowledgeEditor {...editor} /> : null}
          {step === "tools" ? <ToolsEditor {...editor} /> : null}
          {create.isError ? <Notice tone="red">{errorText(create.error)}</Notice> : null}
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-edge bg-deep px-5 py-3">
          <Button variant="ghost" disabled={index === 0} onClick={() => setStep(STEPS[index - 1].id)}>
            Anterior
          </Button>
          <div className="flex gap-2">
            {index < STEPS.length - 1 ? (
              <Button variant="outline" onClick={() => setStep(STEPS[index + 1].id)}>
                Siguiente
              </Button>
            ) : null}
            <Button
              disabled={!valid || create.isPending}
              onClick={() =>
                create.mutate(
                  { slug: finalSlug, config: { ...config, name: config.name.trim() } },
                  { onSuccess: (created) => onCreated(created.id) },
                )
              }
            >
              Crear borrador
            </Button>
          </div>
        </div>
      </Card>
    </div>
  );
}
