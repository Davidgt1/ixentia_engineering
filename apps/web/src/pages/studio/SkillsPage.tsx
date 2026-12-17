import { Lock, Plus } from "lucide-react";
import { useEffect, useState } from "react";
import { Markdown } from "../../components/Markdown";
import { Badge } from "../../components/ui/badge";
import { Button } from "../../components/ui/button";
import { Card, CardHeader } from "../../components/ui/card";
import {
  AGENT_STATUS,
  errorText,
  slugify,
  useCreateSkill,
  useDeleteSkill,
  useRestoreSkill,
  useSkillStatus,
  useSkillVersions,
  useStudioSkill,
  useStudioSkills,
  useUpdateSkill,
  type SkillConfig,
} from "../../lib/studio";
import { cn } from "../../lib/utils";
import { FieldLabel, Notice, SaveBar, Tabs, useIsAdmin, VersionHistory } from "./shared";

function SkillForm({ config, onChange, readOnly }: { config: SkillConfig; onChange: (value: SkillConfig) => void; readOnly: boolean }) {
  return (
    <div className="space-y-4">
      <div className="grid gap-4 md:grid-cols-2">
        <FieldLabel label="Nombre">
          <input
            className="field"
            maxLength={80}
            disabled={readOnly}
            value={config.name}
            onChange={(event) => onChange({ ...config, name: event.target.value })}
          />
        </FieldLabel>
        <FieldLabel label="Etiquetas" hint="Separadas por comas; máximo 10.">
          <input
            className="field"
            disabled={readOnly}
            value={config.tags.join(", ")}
            onChange={(event) =>
              onChange({
                ...config,
                tags: event.target.value
                  .split(",")
                  .map((item) => item.trim().slice(0, 30))
                  .filter(Boolean)
                  .slice(0, 10),
              })
            }
          />
        </FieldLabel>
      </div>
      <FieldLabel label="Descripción">
        <input
          className="field"
          maxLength={500}
          disabled={readOnly}
          value={config.description}
          onChange={(event) => onChange({ ...config, description: event.target.value })}
        />
      </FieldLabel>
      <div className={cn("grid gap-4", !readOnly && "lg:grid-cols-2")}>
        {!readOnly ? (
          <textarea
            className="field h-[380px] resize-y font-mono text-xs leading-5"
            maxLength={20000}
            value={config.content}
            onChange={(event) => onChange({ ...config, content: event.target.value })}
          />
        ) : null}
        <div className="max-h-[420px] overflow-y-auto rounded-lg border border-edge bg-deep p-4">
          <Markdown source={config.content} />
        </div>
      </div>
    </div>
  );
}

function SkillDetail({ id, onDeleted }: { id: string; onDeleted: () => void }) {
  const skill = useStudioSkill(id);
  const versions = useSkillVersions(id);
  const update = useUpdateSkill(id);
  const status = useSkillStatus(id);
  const remove = useDeleteSkill(id);
  const restore = useRestoreSkill(id);
  const admin = useIsAdmin();
  const [tab, setTab] = useState<"content" | "history">("content");
  const [draft, setDraft] = useState<SkillConfig | null>(null);
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    setDraft(null);
    setTab("content");
    setError("");
  }, [id]);
  const data = skill.data;
  if (!data) {
    return <p className="p-5 text-sm text-mist">Cargando…</p>;
  }
  const readOnly = !admin || data.is_system || data.status === "archived";
  const config = draft ?? data.config;
  const dirty = draft !== null && JSON.stringify(draft) !== JSON.stringify(data.config);
  const fail = (exc: unknown) => setError(errorText(exc));
  const view = AGENT_STATUS[data.status] ?? { text: data.status, tone: "slate" as const };
  return (
    <Card className="overflow-hidden">
      <div className="flex flex-wrap items-start justify-between gap-3 px-5 pt-4">
        <div>
          <h2 className="flex items-center gap-2 text-lg font-semibold text-white">
            {data.is_system ? <Lock className="h-4 w-4 text-mist" /> : null}
            {data.name}
          </h2>
          <div className="mt-1 flex flex-wrap items-center gap-2">
            <Badge tone={view.tone}>{view.text}</Badge>
            <span className="font-mono text-xs text-mist">
              {data.slug} · v{data.current_version}
            </span>
          </div>
          <p className="mt-2 text-xs text-mist">
            Usada por: {data.used_by.length ? data.used_by.join(", ") : "ningún agente"}
          </p>
        </div>
        {admin && !data.is_system ? (
          <div className="flex flex-wrap gap-2">
            {data.status === "draft" ? (
              <Button disabled={status.isPending} onClick={() => status.mutate("publish", { onError: fail })}>
                Publicar
              </Button>
            ) : null}
            <Button
              variant="outline"
              disabled={status.isPending}
              onClick={() => status.mutate(data.status === "archived" ? "unarchive" : "archive", { onError: fail })}
            >
              {data.status === "archived" ? "Desarchivar" : "Archivar"}
            </Button>
            {data.status === "draft" ? (
              <Button
                variant="ghost"
                disabled={remove.isPending}
                onClick={() => {
                  if (window.confirm(`¿Eliminar la skill «${data.name}»?`)) {
                    remove.mutate(undefined, { onSuccess: onDeleted, onError: fail });
                  }
                }}
              >
                Eliminar
              </Button>
            ) : null}
          </div>
        ) : null}
      </div>
      {data.is_system ? (
        <div className="px-5 pt-3">
          <Notice>Skill del sistema, leída de skills/{data.slug}/SKILL.md. Solo lectura.</Notice>
        </div>
      ) : null}
      {error ? (
        <div className="px-5 pt-3">
          <Notice tone="red">{error}</Notice>
        </div>
      ) : null}
      <div className="mt-3">
        <Tabs
          tabs={[
            { id: "content", label: "Contenido" },
            { id: "history", label: "Historial" },
          ]}
          value={tab}
          onChange={setTab}
        />
      </div>
      {tab === "content" ? (
        <div className="p-5">
          <SkillForm config={config} onChange={setDraft} readOnly={readOnly} />
        </div>
      ) : (
        <VersionHistory
          versions={versions.data ?? []}
          current={data.current_version}
          field="content"
          canRestore={!readOnly}
          restoring={restore.isPending}
          onRestore={(version) => restore.mutate(version, { onSuccess: () => setDraft(null), onError: fail })}
        />
      )}
      <SaveBar
        dirty={dirty && !readOnly}
        saving={update.isPending}
        note={note}
        onNote={setNote}
        onSave={() =>
          update.mutate(
            { base_version: data.current_version, config, note },
            {
              onSuccess: () => {
                setDraft(null);
                setNote("");
                setError("");
              },
              onError: fail,
            },
          )
        }
        onReset={() => setDraft(null)}
      />
    </Card>
  );
}

function NewSkill({ onCreated, onCancel }: { onCreated: (id: string) => void; onCancel: () => void }) {
  const create = useCreateSkill();
  const [config, setConfig] = useState<SkillConfig>({
    schema_version: 1,
    name: "",
    description: "",
    content: "# Nueva skill\n\n## Cuándo se usa\n\n## Procedimiento\n\n1. \n\n## Fuentes\n",
    tags: [],
  });
  const slug = slugify(config.name);
  return (
    <Card className="overflow-hidden">
      <CardHeader title="Nueva skill" subtitle={`Identificador: ${slug || "—"} · nace en borrador`} />
      <div className="p-5">
        <SkillForm config={config} onChange={setConfig} readOnly={false} />
        {create.isError ? (
          <div className="mt-3">
            <Notice tone="red">{errorText(create.error)}</Notice>
          </div>
        ) : null}
      </div>
      <div className="flex justify-end gap-2 border-t border-edge bg-deep px-5 py-3">
        <Button variant="ghost" onClick={onCancel}>
          Cancelar
        </Button>
        <Button
          disabled={config.name.trim().length < 2 || slug.length < 3 || create.isPending}
          onClick={() => create.mutate({ slug, config }, { onSuccess: (created) => onCreated(created.id) })}
        >
          Crear borrador
        </Button>
      </div>
    </Card>
  );
}

export function SkillsPage() {
  const skills = useStudioSkills();
  const admin = useIsAdmin();
  const [selected, setSelected] = useState("");
  const [creating, setCreating] = useState(false);
  const list = skills.data ?? [];
  const current = selected || list[0]?.id || "";
  return (
    <div className="grid gap-4 xl:grid-cols-[340px_1fr]">
      <Card className="h-fit overflow-hidden">
        <CardHeader
          title="Skills"
          subtitle={`${list.length} en total`}
          action={
            admin ? (
              <Button variant="outline" className="px-2.5 py-1.5" onClick={() => setCreating(true)}>
                <Plus className="h-4 w-4" />
                Nueva
              </Button>
            ) : null
          }
        />
        <ul className="mt-3 max-h-[640px] divide-y divide-edge/60 overflow-y-auto">
          {list.map((item) => {
            const view = AGENT_STATUS[item.status] ?? { text: item.status, tone: "slate" as const };
            return (
              <li key={item.id}>
                <button
                  type="button"
                  onClick={() => {
                    setSelected(item.id);
                    setCreating(false);
                  }}
                  className={cn(
                    "w-full px-5 py-3 text-left hover:bg-raised/40",
                    current === item.id && !creating && "bg-electric/10",
                  )}
                >
                  <p className="flex items-center gap-1.5 text-sm font-medium text-white">
                    {item.is_system ? <Lock className="h-3 w-3 text-mist" /> : null}
                    {item.name}
                  </p>
                  <p className="mt-1 flex items-center gap-2 text-[11px] text-mist">
                    <Badge tone={view.tone}>{view.text}</Badge>v{item.current_version} · {item.used_by.length} agentes
                  </p>
                </button>
              </li>
            );
          })}
        </ul>
      </Card>
      {creating ? (
        <NewSkill
          onCancel={() => setCreating(false)}
          onCreated={(id) => {
            setCreating(false);
            setSelected(id);
          }}
        />
      ) : current ? (
        <SkillDetail id={current} onDeleted={() => setSelected("")} />
      ) : null}
    </div>
  );
}
