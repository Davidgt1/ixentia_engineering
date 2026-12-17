import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ApiError, type Citation, type Finding } from "./api";

const BASE = "/api/v1/agents/studio";

export type AgentKind = "deterministic" | "llm" | "hybrid";
export type SkillRef = { skill_id: string; version: number | null };

export type AgentConfig = {
  schema_version: 1;
  name: string;
  description: string;
  kind: AgentKind;
  department: string;
  instructions: string;
  skills: SkillRef[];
  tools: string[];
  knowledge: string[];
  model: string;
  output_schema: "AgentResult";
  limits: { max_steps: number; timeout_s: number; max_output_tokens: number };
};

export type StudioAgent = {
  id: string;
  slug: string;
  name: string;
  description: string;
  kind: AgentKind;
  department: string;
  status: string;
  is_system: boolean;
  system_agent_id: string | null;
  current_version: number;
  published_version: number | null;
  skills: number;
  tools: number;
  knowledge: number;
  updated_by: string;
  updated_at: string;
};

export type StudioAgentDetail = StudioAgent & { config: AgentConfig; executable: boolean };

export type StudioVersion = {
  version: number;
  note: string;
  created_by: string;
  created_at: string;
  config: Record<string, unknown>;
};

export type SkillConfig = {
  schema_version: 1;
  name: string;
  description: string;
  content: string;
  tags: string[];
};

export type StudioSkill = {
  id: string;
  slug: string;
  name: string;
  description: string;
  status: string;
  is_system: boolean;
  current_version: number;
  tags: string[];
  used_by: string[];
  updated_by: string;
  updated_at: string;
};

export type StudioSkillDetail = StudioSkill & { config: SkillConfig };

export type StudioTool = {
  id: string;
  name: string;
  description: string;
  access: "read" | "propose" | "write_internal" | "connector";
  mode: "real" | "mock" | "needs_configuration";
};

export type StudioKnowledge = {
  id: string;
  name: string;
  knowledge_type: string;
  available: boolean;
  chunks: number;
  detail: string;
};

export type StudioModel = { id: string; provider: string; available: boolean };

export type StudioEvent = {
  entity: string;
  entity_id: string;
  entity_name: string;
  action: string;
  detail: string;
  actor_id: string;
  created_at: string;
};

export type StudioOverview = {
  agents_total: number;
  agents_system: number;
  agents_by_status: Record<string, number>;
  agents_by_kind: Record<string, number>;
  skills_total: number;
  skills_system: number;
  tools_real: number;
  tools_mock: number;
  knowledge: StudioKnowledge[];
  documents_available: boolean;
  llm_available: boolean;
  events_total: number;
  recent: StudioEvent[];
};

export type ProposedChange = {
  operation: string;
  target_label: string;
  field: string;
  before: number | null;
  after: number;
  reason: string;
  risk: "low" | "medium" | "high";
};

export type KnowledgeEvidence = {
  id: string;
  origin: "rebt" | "library";
  source_id: string;
  title: string;
  section: string;
  page_start: number;
  page_end: number;
  kind: string;
  excerpt: string;
  citation: string;
  score: number;
};

export type KnowledgeSearch = { query: string; evidence: KnowledgeEvidence[]; warnings: string[] };

export type GeneratedAgent = { slug: string; config: AgentConfig; warnings: string[]; persisted: boolean };

export type AgentTestResult = {
  agent_id: string;
  persisted: boolean;
  duration_ms: number;
  mode?: string;
  model?: string | null;
  input_tokens?: number;
  output_tokens?: number;
  evidence?: KnowledgeEvidence[];
  result: {
    status: string;
    summary: string;
    findings: Finding[];
    citations: Citation[];
    proposed_changes: ProposedChange[];
    warnings: string[];
    open_questions: string[];
    blocking_issues: string[];
    assumptions: string[];
    confidence: number;
    provider_mode: string;
  };
  files: { name: string; kind: string; connector_mode: string; size: number }[];
};

export const AGENT_STATUS: Record<string, { text: string; tone: "green" | "amber" | "red" | "slate" | "blue" | "cyan" }> = {
  active: { text: "Activo", tone: "green" },
  draft: { text: "Borrador", tone: "amber" },
  processing: { text: "Procesando", tone: "blue" },
  disabled: { text: "Desactivado", tone: "slate" },
  archived: { text: "Archivado", tone: "slate" },
  error: { text: "Error", tone: "red" },
};

export const KIND_LABEL: Record<AgentKind, string> = {
  deterministic: "Determinista",
  llm: "LLM",
  hybrid: "Híbrido",
};

export const TOOL_ACCESS: Record<StudioTool["access"], string> = {
  read: "Lectura",
  propose: "Propone (requiere aceptación)",
  write_internal: "Genera ficheros",
  connector: "Conector",
};

export const ACTION_LABEL: Record<string, string> = {
  created: "creado",
  updated: "nueva versión",
  publish: "publicado",
  disable: "desactivado",
  enable: "activado",
  archive: "archivado",
  unarchive: "desarchivado",
  deleted: "eliminado",
  tested: "probado",
};

export function errorText(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 403) return "No tienes permiso para esta acción.";
    if (error.status === 404) return "No existe o no pertenece a tu organización.";
    if (error.status === 409) return "Conflicto: el identificador ya existe, el estado no lo permite o alguien guardó antes.";
    if (error.status === 422) return "Datos no válidos: revisa campos, skills publicadas e instrucciones (mínimo 20 caracteres).";
    if (error.status === 502) return "El modelo no ha devuelto una configuración válida.";
    if (error.status === 503) return "Un servicio necesario no está disponible.";
    if (error.status === 504) return "Ha tardado demasiado. Prueba con una instrucción más corta.";
  }
  return "No se ha podido completar la acción.";
}

export function slugify(value: string): string {
  return value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 63);
}

export function studioDate(value: string): string {
  return new Date(`${value}Z`).toLocaleString("es-ES", { dateStyle: "short", timeStyle: "short" });
}

const json = (body: unknown): RequestInit => ({ body: JSON.stringify(body) });

export const useStudioOverview = () =>
  useQuery({ queryKey: ["studio", "overview"], queryFn: () => api<StudioOverview>(`${BASE}/overview`) });

export const useStudioAgents = () =>
  useQuery({ queryKey: ["studio", "agents"], queryFn: () => api<StudioAgent[]>(`${BASE}/agents`) });

export const useStudioAgent = (id: string) =>
  useQuery({
    queryKey: ["studio", "agent", id],
    queryFn: () => api<StudioAgentDetail>(`${BASE}/agents/${id}`),
    enabled: Boolean(id),
  });

export const useAgentVersions = (id: string) =>
  useQuery({
    queryKey: ["studio", "agent-versions", id],
    queryFn: () => api<StudioVersion[]>(`${BASE}/agents/${id}/versions`),
    enabled: Boolean(id),
  });

export const useStudioSkills = () =>
  useQuery({ queryKey: ["studio", "skills"], queryFn: () => api<StudioSkill[]>(`${BASE}/skills`) });

export const useStudioSkill = (id: string) =>
  useQuery({
    queryKey: ["studio", "skill", id],
    queryFn: () => api<StudioSkillDetail>(`${BASE}/skills/${id}`),
    enabled: Boolean(id),
  });

export const useSkillVersions = (id: string) =>
  useQuery({
    queryKey: ["studio", "skill-versions", id],
    queryFn: () => api<StudioVersion[]>(`${BASE}/skills/${id}/versions`),
    enabled: Boolean(id),
  });

export const useStudioTools = () =>
  useQuery({ queryKey: ["studio", "tools"], queryFn: () => api<StudioTool[]>(`${BASE}/tools`) });

export const useStudioKnowledge = () =>
  useQuery({ queryKey: ["studio", "knowledge"], queryFn: () => api<StudioKnowledge[]>(`${BASE}/knowledge`) });

export const useKnowledgeSearch = (query: string) =>
  useQuery({
    queryKey: ["studio", "knowledge-search", query],
    queryFn: () => api<KnowledgeSearch>(`${BASE}/knowledge/search?q=${encodeURIComponent(query)}`),
    enabled: query.trim().length >= 2,
  });

export const useGenerateAgent = () =>
  useMutation({
    mutationFn: (description: string) =>
      api<GeneratedAgent>(`${BASE}/agents/generate`, { method: "POST", ...json({ description }) }),
  });

export const useStudioModels = () =>
  useQuery({ queryKey: ["studio", "models"], queryFn: () => api<StudioModel[]>(`${BASE}/models`) });

function useStudioMutation<TBody, TResult>(request: (body: TBody) => Promise<TResult>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: request,
    onSuccess: () => client.invalidateQueries({ queryKey: ["studio"] }),
  });
}

export const useCreateAgent = () =>
  useStudioMutation((body: { slug: string; config: AgentConfig }) =>
    api<StudioAgentDetail>(`${BASE}/agents`, { method: "POST", ...json(body) }),
  );

export const useUpdateAgent = (id: string) =>
  useStudioMutation((body: { base_version: number; config: AgentConfig; note: string }) =>
    api<StudioAgentDetail>(`${BASE}/agents/${id}`, { method: "PUT", ...json(body) }),
  );

export const useAgentStatus = (id: string) =>
  useStudioMutation((action: string) =>
    api<StudioAgentDetail>(`${BASE}/agents/${id}/status`, { method: "POST", ...json({ action }) }),
  );

export const useDuplicateAgent = (id: string) =>
  useStudioMutation((body: { slug: string; name: string }) =>
    api<StudioAgentDetail>(`${BASE}/agents/${id}/duplicate`, { method: "POST", ...json(body) }),
  );

export const useDeleteAgent = (id: string) =>
  useStudioMutation(() => api<void>(`${BASE}/agents/${id}`, { method: "DELETE" }));

export const useRestoreAgent = (id: string) =>
  useStudioMutation((version: number) =>
    api<StudioAgentDetail>(`${BASE}/agents/${id}/restore`, { method: "POST", ...json({ version }) }),
  );

export const useTestAgent = (id: string) =>
  useStudioMutation((body: { project_id?: string; instruction: string }) =>
    api<AgentTestResult>(`${BASE}/agents/${id}/test`, {
      method: "POST",
      ...json({ instruction: body.instruction, ...(body.project_id ? { project_id: body.project_id } : {}) }),
    }),
  );

export const useCreateSkill = () =>
  useStudioMutation((body: { slug: string; config: SkillConfig }) =>
    api<StudioSkillDetail>(`${BASE}/skills`, { method: "POST", ...json(body) }),
  );

export const useUpdateSkill = (id: string) =>
  useStudioMutation((body: { base_version: number; config: SkillConfig; note: string }) =>
    api<StudioSkillDetail>(`${BASE}/skills/${id}`, { method: "PUT", ...json(body) }),
  );

export const useSkillStatus = (id: string) =>
  useStudioMutation((action: string) =>
    api<StudioSkillDetail>(`${BASE}/skills/${id}/status`, { method: "POST", ...json({ action }) }),
  );

export const useDeleteSkill = (id: string) =>
  useStudioMutation(() => api<void>(`${BASE}/skills/${id}`, { method: "DELETE" }));

export const useRestoreSkill = (id: string) =>
  useStudioMutation((version: number) =>
    api<StudioSkillDetail>(`${BASE}/skills/${id}/restore`, { method: "POST", ...json({ version }) }),
  );

export type DiffLine = { kind: "same" | "add" | "del"; text: string };

export function lineDiff(before: string, after: string): DiffLine[] {
  const a = before.split("\n");
  const b = after.split("\n");
  if (a.length * b.length > 400_000) {
    return [...a.map((text) => ({ kind: "del" as const, text })), ...b.map((text) => ({ kind: "add" as const, text }))];
  }
  const table = Array.from({ length: a.length + 1 }, () => new Array<number>(b.length + 1).fill(0));
  for (let i = a.length - 1; i >= 0; i -= 1) {
    for (let j = b.length - 1; j >= 0; j -= 1) {
      table[i][j] = a[i] === b[j] ? table[i + 1][j + 1] + 1 : Math.max(table[i + 1][j], table[i][j + 1]);
    }
  }
  const out: DiffLine[] = [];
  let i = 0;
  let j = 0;
  while (i < a.length && j < b.length) {
    if (a[i] === b[j]) {
      out.push({ kind: "same", text: a[i] });
      i += 1;
      j += 1;
    } else if (table[i + 1][j] >= table[i][j + 1]) {
      out.push({ kind: "del", text: a[i] });
      i += 1;
    } else {
      out.push({ kind: "add", text: b[j] });
      j += 1;
    }
  }
  a.slice(i).forEach((text) => out.push({ kind: "del", text }));
  b.slice(j).forEach((text) => out.push({ kind: "add", text }));
  return out;
}
