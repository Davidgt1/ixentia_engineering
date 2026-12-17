import { useState } from "react";
import { Badge } from "../../components/ui/badge";
import { Button } from "../../components/ui/button";
import { Card, CardHeader } from "../../components/ui/card";
import {
  KNOWLEDGE_TYPES,
  LIBRARY_STATUS,
  knowledgeTypeLabel,
  libraryError,
  useLibraryAction,
  useLibraryChunks,
  useLibraryDocuments,
  useUploadLibrary,
  type LibraryDocument,
} from "../../lib/library";
import { FieldLabel, Notice, useIsAdmin } from "./shared";

const EMPTY = {
  title: "",
  knowledge_type: "technical_procedure",
  source: "",
  edition: "",
  description: "",
  tags: "",
};

function DocumentRow({
  item,
  open,
  onOpen,
  admin,
}: {
  item: LibraryDocument;
  open: boolean;
  onOpen: () => void;
  admin: boolean;
}) {
  const action = useLibraryAction(item.id);
  const chunks = useLibraryChunks(open ? item.id : "");
  const view = LIBRARY_STATUS[item.status] ?? { text: item.status, tone: "slate" as const };
  const busy = action.isPending || item.status === "pending" || item.status === "processing";
  const run = (name: "reprocess" | "archive" | "unarchive" | "delete") => {
    if (name === "delete" && !window.confirm(`¿Eliminar «${item.title}» y sus fragmentos?`)) return;
    action.mutate(name);
  };
  return (
    <li className="rounded-lg border border-edge bg-deep p-3">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <button type="button" className="min-w-0 text-left" onClick={onOpen}>
          <p className="flex flex-wrap items-center gap-2 text-sm font-medium text-white">
            {item.title}
            <Badge tone={view.tone}>{view.text}</Badge>
            <Badge tone="blue">{knowledgeTypeLabel(item.knowledge_type)}</Badge>
          </p>
          <p className="mt-1 text-xs text-mist">
            v{item.version} · {item.extension.toUpperCase()} · {item.report?.chunks ?? 0} fragmentos
            {item.report?.tables ? ` · ${item.report.tables} tablas` : ""}
            {item.metadata.edition ? ` · ${item.metadata.edition}` : ""}
          </p>
        </button>
        {admin ? (
          <div className="flex flex-wrap gap-2">
            {item.status === "archived" ? (
              <Button variant="outline" disabled={busy} onClick={() => run("unarchive")}>
                Desarchivar
              </Button>
            ) : (
              <>
                <Button variant="outline" disabled={busy} onClick={() => run("reprocess")}>
                  Reprocesar
                </Button>
                <Button variant="ghost" disabled={busy} onClick={() => run("archive")}>
                  Archivar
                </Button>
              </>
            )}
            <Button variant="ghost" disabled={busy} onClick={() => run("delete")}>
              Eliminar
            </Button>
          </div>
        ) : null}
      </div>
      {item.error ? <p className="mt-2 text-xs text-fault">{item.error}</p> : null}
      {item.report?.image_only_pages.length ? (
        <p className="mt-2 text-xs text-risk">
          Páginas sin texto (sin OCR): {item.report.image_only_pages.slice(0, 12).join(", ")}
        </p>
      ) : null}
      {action.isError ? <p className="mt-2 text-xs text-fault">{libraryError(action.error)}</p> : null}
      {open ? (
        <ul className="mt-3 max-h-80 space-y-2 overflow-auto">
          {(chunks.data ?? []).map((chunk) => (
            <li key={chunk.ordinal} className="rounded border border-edge/70 p-2">
              <p className="text-[11px] text-electric">
                {chunk.section || "Sin apartado"} · página {chunk.page_start}
                {chunk.page_end !== chunk.page_start ? `–${chunk.page_end}` : ""} · {chunk.kind}
              </p>
              <p className="mt-1 whitespace-pre-wrap text-xs text-slate-300">{chunk.text}</p>
            </li>
          ))}
          {chunks.data?.length === 0 ? <li className="text-xs text-mist">Todavía no hay fragmentos.</li> : null}
        </ul>
      ) : null}
    </li>
  );
}

export function LibraryPanel() {
  const admin = useIsAdmin();
  const documents = useLibraryDocuments();
  const upload = useUploadLibrary();
  const [form, setForm] = useState(EMPTY);
  const [file, setFile] = useState<File | null>(null);
  const [fileKey, setFileKey] = useState(0);
  const [openId, setOpenId] = useState("");
  const set = (patch: Partial<typeof EMPTY>) => setForm((current) => ({ ...current, ...patch }));
  const ready = admin && file !== null && form.title.trim().length >= 3 && !upload.isPending;
  return (
    <Card>
      <CardHeader
        title="Biblioteca de documentos"
        subtitle="PDF, Markdown, TXT y JSON de tu organización. El texto se extrae; no hay OCR."
      />
      <div className="space-y-4 p-5">
        {admin ? (
          <form
            className="grid gap-3 md:grid-cols-2"
            onSubmit={(event) => {
              event.preventDefault();
              if (!file) return;
              upload.mutate(
                { ...form, file },
                {
                  onSuccess: () => {
                    setForm(EMPTY);
                    setFile(null);
                    setFileKey((value) => value + 1);
                  },
                },
              );
            }}
          >
            <FieldLabel label="Fichero" hint="Máximo 25 MB. Un PDF solo de imágenes queda parcial.">
              <input
                className="field"
                type="file"
                accept=".pdf,.md,.txt,.json,application/pdf,text/plain,text/markdown,application/json"
                key={fileKey}
                onChange={(event) => setFile(event.target.files?.[0] ?? null)}
              />
            </FieldLabel>
            <FieldLabel label="Título">
              <input className="field" maxLength={160} value={form.title} onChange={(event) => set({ title: event.target.value })} />
            </FieldLabel>
            <FieldLabel label="Tipo de conocimiento">
              <select className="field" value={form.knowledge_type} onChange={(event) => set({ knowledge_type: event.target.value })}>
                {KNOWLEDGE_TYPES.map(([id, label]) => (
                  <option key={id} value={id}>
                    {label}
                  </option>
                ))}
              </select>
            </FieldLabel>
            <FieldLabel label="Edición">
              <input className="field" maxLength={80} value={form.edition} onChange={(event) => set({ edition: event.target.value })} />
            </FieldLabel>
            <FieldLabel label="Origen">
              <input className="field" maxLength={160} value={form.source} onChange={(event) => set({ source: event.target.value })} />
            </FieldLabel>
            <FieldLabel label="Etiquetas" hint="Separadas por comas, hasta 10.">
              <input className="field" maxLength={330} value={form.tags} onChange={(event) => set({ tags: event.target.value })} />
            </FieldLabel>
            <div className="md:col-span-2">
              <FieldLabel label="Descripción">
                <input
                  className="field"
                  maxLength={500}
                  value={form.description}
                  onChange={(event) => set({ description: event.target.value })}
                />
              </FieldLabel>
            </div>
            <div className="md:col-span-2 flex items-center gap-3">
              <Button type="submit" disabled={!ready}>
                {upload.isPending ? "Subiendo…" : "Subir y procesar"}
              </Button>
              {upload.isError ? <span className="text-xs text-fault">{libraryError(upload.error)}</span> : null}
            </div>
          </form>
        ) : (
          <Notice>La subida y el archivo los hace un administrador. Aquí puedes consultar lo ya procesado.</Notice>
        )}
        {documents.isError ? <Notice tone="red">No se ha podido cargar la biblioteca.</Notice> : null}
        <ul className="space-y-2">
          {(documents.data ?? []).map((item) => (
            <DocumentRow
              key={item.id}
              item={item}
              admin={admin}
              open={openId === item.id}
              onOpen={() => setOpenId(openId === item.id ? "" : item.id)}
            />
          ))}
          {documents.data?.length === 0 ? <li className="text-sm text-mist">Todavía no hay documentos.</li> : null}
        </ul>
      </div>
    </Card>
  );
}
