import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ApiError } from "./api";

const BASE = "/api/v1/documents/library";

export const KNOWLEDGE_TYPES = [
  ["regulatory_requirement", "Requisito normativo"],
  ["technical_procedure", "Procedimiento técnico"],
  ["engineering_calculation", "Cálculo"],
  ["technical_table", "Tabla técnica"],
  ["manufacturer_specification", "Especificación de fabricante"],
  ["project_example", "Ejemplo de proyecto"],
  ["internal_standard", "Criterio interno"],
  ["technical_recommendation", "Recomendación técnica"],
] as const;

export const LIBRARY_STATUS: Record<string, { text: string; tone: "green" | "amber" | "red" | "slate" | "blue" }> = {
  uploaded: { text: "Subido", tone: "slate" },
  pending: { text: "Pendiente", tone: "blue" },
  processing: { text: "Procesando", tone: "blue" },
  processed: { text: "Procesado", tone: "green" },
  partial: { text: "Parcial", tone: "amber" },
  failed: { text: "Error", tone: "red" },
  archived: { text: "Archivado", tone: "slate" },
};

export function knowledgeTypeLabel(value: string): string {
  return KNOWLEDGE_TYPES.find(([id]) => id === value)?.[1] ?? value;
}

export type LibraryDocument = {
  id: string;
  title: string;
  knowledge_type: string;
  original_name: string;
  extension: string;
  size_bytes: number;
  sha256: string;
  status: string;
  version: number;
  replaces_id: string | null;
  metadata: { source: string; edition: string; description: string; tags: string[] };
  report: {
    pages: number;
    image_only_pages: number[];
    tables: number;
    chunks: number;
    warnings: string[];
  } | null;
  error: string;
  created_at: string;
  processed_at: string | null;
};

export type LibraryChunk = {
  ordinal: number;
  kind: string;
  section: string;
  page_start: number;
  page_end: number;
  text: string;
};

export type LibraryUpload = {
  file: File;
  title: string;
  knowledge_type: string;
  source: string;
  edition: string;
  description: string;
  tags: string;
};

const ACTIVE = new Set(["pending", "processing"]);

export function libraryError(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 403) return "Solo un administrador puede cambiar la biblioteca.";
    if (error.status === 409) return "Ese fichero ya está en la biblioteca, o el documento se está procesando.";
    if (error.status === 413) return "El fichero supera el tamaño permitido (25 MB).";
    if (error.status === 422) return "Fichero o datos no aceptados. Solo PDF, Markdown, TXT y JSON con texto.";
  }
  return "No se ha podido completar la acción.";
}

export const useLibraryDocuments = () =>
  useQuery({
    queryKey: ["library", "documents"],
    queryFn: () => api<LibraryDocument[]>(BASE),
    refetchInterval: (query) => (query.state.data?.some((item) => ACTIVE.has(item.status)) ? 3000 : false),
  });

export const useLibraryChunks = (id: string) =>
  useQuery({
    queryKey: ["library", "chunks", id],
    queryFn: () => api<LibraryChunk[]>(`${BASE}/${id}/chunks?limit=80`),
    enabled: Boolean(id),
  });

function useLibraryMutation<TBody>(request: (body: TBody) => Promise<unknown>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: request,
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ["library"] });
      client.invalidateQueries({ queryKey: ["studio", "knowledge"] });
      client.invalidateQueries({ queryKey: ["studio", "overview"] });
    },
  });
}

export const useUploadLibrary = () =>
  useLibraryMutation((body: LibraryUpload) => {
    const form = new FormData();
    form.set("file", body.file);
    form.set("title", body.title.trim());
    form.set("knowledge_type", body.knowledge_type);
    form.set("source", body.source.trim());
    form.set("edition", body.edition.trim());
    form.set("description", body.description.trim());
    form.set("tags", body.tags.trim());
    return api<LibraryDocument>(BASE, { method: "POST", body: form });
  });

export const useLibraryAction = (id: string) =>
  useLibraryMutation((action: "reprocess" | "archive" | "unarchive" | "delete") =>
    action === "delete"
      ? api<void>(`${BASE}/${id}`, { method: "DELETE" })
      : api<LibraryDocument>(`${BASE}/${id}/${action}`, { method: "POST" }),
  );
