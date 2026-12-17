import { useMemo, useState, type ReactNode } from "react";
import { Badge } from "../../components/ui/badge";
import { Button } from "../../components/ui/button";
import { useMe } from "../../lib/queries";
import { lineDiff, studioDate, type StudioVersion } from "../../lib/studio";
import { cn } from "../../lib/utils";

export function useIsAdmin(): boolean {
  return useMe().data?.role === "admin";
}

export function Tabs<T extends string>({
  tabs,
  value,
  onChange,
}: {
  tabs: { id: T; label: string }[];
  value: T;
  onChange: (id: T) => void;
}) {
  return (
    <div className="flex flex-wrap gap-1 border-b border-edge px-3" role="tablist">
      {tabs.map((tab) => (
        <button
          key={tab.id}
          type="button"
          role="tab"
          aria-selected={value === tab.id}
          onClick={() => onChange(tab.id)}
          className={cn(
            "border-b-2 px-3 py-2.5 text-sm transition-colors",
            value === tab.id ? "border-electric text-white" : "border-transparent text-mist hover:text-white",
          )}
        >
          {tab.label}
        </button>
      ))}
    </div>
  );
}

export function FieldLabel({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="block space-y-1.5">
      <span className="text-xs font-medium text-slate-200">{label}</span>
      {children}
      {hint ? <span className="block text-[11px] text-mist">{hint}</span> : null}
    </label>
  );
}

export function Notice({ tone = "slate", children }: { tone?: "slate" | "amber" | "red" | "green"; children: ReactNode }) {
  const styles = {
    slate: "border-edge text-mist",
    amber: "border-risk/40 text-risk",
    red: "border-fault/40 text-fault",
    green: "border-ok/40 text-ok",
  };
  return <p className={cn("rounded-lg border bg-deep px-3 py-2 text-xs leading-5", styles[tone])}>{children}</p>;
}

function textOf(config: Record<string, unknown>, field: string): string {
  const { [field]: body, ...rest } = config;
  return `${typeof body === "string" ? body : ""}\n\n--- configuración ---\n${JSON.stringify(rest, null, 2)}`;
}

export function VersionHistory({
  versions,
  current,
  field,
  canRestore,
  onRestore,
  restoring,
}: {
  versions: StudioVersion[];
  current: number;
  field: "instructions" | "content";
  canRestore: boolean;
  onRestore: (version: number) => void;
  restoring: boolean;
}) {
  const [left, setLeft] = useState<number | null>(null);
  const [right, setRight] = useState<number | null>(null);
  const newest = versions[0]?.version ?? current;
  const leftVersion = left ?? versions[1]?.version ?? newest;
  const rightVersion = right ?? newest;
  const diff = useMemo(() => {
    const a = versions.find((item) => item.version === leftVersion);
    const b = versions.find((item) => item.version === rightVersion);
    return a && b ? lineDiff(textOf(a.config, field), textOf(b.config, field)) : [];
  }, [versions, leftVersion, rightVersion, field]);
  return (
    <div className="grid gap-4 p-5 xl:grid-cols-[320px_1fr]">
      <ul className="space-y-2">
        {versions.map((item) => (
          <li key={item.version} className="rounded-lg border border-edge bg-deep p-3">
            <div className="flex items-center justify-between gap-2">
              <span className="font-mono text-sm text-white">v{item.version}</span>
              {item.version === current ? <Badge tone="blue">Actual</Badge> : null}
            </div>
            <p className="mt-1 text-xs text-slate-300">{item.note || "Sin nota"}</p>
            <p className="mt-1 text-[11px] text-mist">
              {studioDate(item.created_at)} · {item.created_by === "system" ? "sistema" : item.created_by.slice(0, 8)}
            </p>
            <div className="mt-2 flex flex-wrap gap-2">
              <button type="button" className="text-[11px] text-electric hover:underline" onClick={() => setLeft(item.version)}>
                Comparar como A
              </button>
              <button type="button" className="text-[11px] text-electric hover:underline" onClick={() => setRight(item.version)}>
                como B
              </button>
              {canRestore && item.version !== current ? (
                <button
                  type="button"
                  disabled={restoring}
                  className="text-[11px] text-risk hover:underline disabled:opacity-50"
                  onClick={() => onRestore(item.version)}
                >
                  Restaurar
                </button>
              ) : null}
            </div>
          </li>
        ))}
      </ul>
      <div className="min-w-0 rounded-lg border border-edge bg-deep">
        <p className="border-b border-edge px-3 py-2 text-xs text-mist">
          Diferencias de <span className="font-mono text-white">v{leftVersion}</span> (A) a{" "}
          <span className="font-mono text-white">v{rightVersion}</span> (B)
        </p>
        <pre className="max-h-[520px] overflow-auto p-3 font-mono text-[12px] leading-5">
          {diff.map((line, index) => (
            <div
              key={index}
              className={cn(
                "whitespace-pre-wrap px-1",
                line.kind === "add" && "bg-ok/10 text-ok",
                line.kind === "del" && "bg-fault/10 text-fault",
                line.kind === "same" && "text-slate-400",
              )}
            >
              {line.kind === "add" ? "+ " : line.kind === "del" ? "- " : "  "}
              {line.text}
            </div>
          ))}
        </pre>
      </div>
    </div>
  );
}

export function SaveBar({
  dirty,
  saving,
  note,
  onNote,
  onSave,
  onReset,
}: {
  dirty: boolean;
  saving: boolean;
  note: string;
  onNote: (value: string) => void;
  onSave: () => void;
  onReset: () => void;
}) {
  if (!dirty) {
    return null;
  }
  return (
    <div className="flex flex-wrap items-center gap-3 border-t border-edge bg-deep px-5 py-3">
      <Badge tone="amber">Cambios sin guardar</Badge>
      <input
        className="field max-w-sm py-1.5"
        maxLength={200}
        placeholder="Nota de la versión (opcional)"
        value={note}
        onChange={(event) => onNote(event.target.value)}
      />
      <Button disabled={saving} onClick={onSave}>
        Guardar nueva versión
      </Button>
      <Button variant="ghost" disabled={saving} onClick={onReset}>
        Descartar
      </Button>
    </div>
  );
}
