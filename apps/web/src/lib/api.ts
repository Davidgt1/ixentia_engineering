function csrfToken(): string {
  const part = document.cookie.split("; ").find((item) => item.startsWith("csrf_token="));
  return part ? decodeURIComponent(part.split("=")[1] ?? "") : "";
}

export class ApiError extends Error {
  constructor(public readonly status: number) {
    super("Solicitud rechazada");
  }
}

let refreshing: Promise<boolean> | null = null;

function refreshSession(): Promise<boolean> {
  if (!refreshing) {
    refreshing = fetch("/api/v1/auth/refresh", {
      method: "POST",
      credentials: "include",
      headers: { "X-CSRF-Token": csrfToken() },
    })
      .then((response) => response.ok)
      .finally(() => {
        refreshing = null;
      });
  }
  return refreshing;
}

export async function api<T>(path: string, options: RequestInit = {}, retry = true): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const method = (options.method ?? "GET").toUpperCase();
  if (method !== "GET" && method !== "HEAD") {
    headers.set("X-CSRF-Token", csrfToken());
  }
  const response = await fetch(path, { ...options, headers, credentials: "include" });
  const renewable = path !== "/api/v1/auth/login" && path !== "/api/v1/auth/refresh";
  if (response.status === 401 && retry && renewable && (await refreshSession())) {
    return api(path, options, false);
  }
  if (!response.ok) {
    throw new ApiError(response.status);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export type Project = {
  id: string;
  code: string;
  name: string;
  project_type: string;
  country: string;
  region: string;
  status: string;
  revision: string;
  building_use?: string;
  pem_version?: number;
};

export type Board = {
  id: string;
  project_id: string;
  tag: string;
  name: string;
  voltage_v: number;
  phases: number;
  earthing_system: string;
};

export type Circuit = {
  id: string;
  project_id: string;
  board_id: string;
  tag: string;
  description: string;
  voltage_v: number;
  phases: number;
  power_w: number;
  length_m: number;
  section_mm2?: number | null;
  protection_a?: number | null;
};

export type Equipment = {
  id: string;
  tag: string;
  asset_type: string;
  manufacturer: string;
  model: string;
};

export type Deliverable = {
  id: string;
  code: string;
  name: string;
  discipline: string;
  revision: string;
  status: string;
};

export type Requirement = {
  id: string;
  project_id: string;
  code: string;
  description: string;
  status: string;
};

export type Issue = {
  id: string;
  project_id: string;
  description: string;
  severity: string;
  status: string;
};

export type Change = {
  id: string;
  project_id: string;
  description: string;
  old_revision: string;
  new_revision: string;
  impact_level: string;
};

export type Finding = {
  code: string;
  severity: "info" | "warning" | "error" | "blocking";
  message: string;
  target_id: string | null;
};

export type Citation = {
  source_id: string;
  document: string;
  edition: string;
  itc: string;
  itc_title: string;
  section: string;
  page_start: number;
  page_end: number;
  excerpt: string;
  kind: "obligation" | "recommendation" | "informative";
  score: number;
};

export type ArtifactRef = {
  id: string;
  name: string;
  kind: string;
  media_type: string;
  connector: string;
  connector_mode: string;
  size: number;
};

export type AgentOutput = {
  summary: string;
  findings: (string | Finding)[];
  risks: string[];
  recommended_actions: string[];
  missing_information?: string[];
  approval_required: boolean;
  confidence: number;
  provider_mode: string;
  status?: string;
  citations?: Citation[];
  artifacts?: ArtifactRef[];
  open_questions?: string[];
  warnings?: string[];
  blocking_issues?: string[];
  assumptions?: string[];
  pem_version?: number;
};

export type AgentTask = {
  id: string;
  orchestration_id: string;
  parent_task_id: string | null;
  project_id: string;
  agent_id: string;
  status: string;
  input_refs: string[];
  acceptance_criteria: string[];
  attempts: number;
  max_attempts: number;
  timeout_s: number;
  run_id: string | null;
  summary: string | null;
  error: string | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
};

export type Orchestration = {
  id: string;
  project_id: string;
  actor_id: string;
  instruction: string;
  intent: string;
  plan: string[];
  status: string;
  pem_version: number;
  created_at: string;
  updated_at: string;
  tasks: AgentTask[];
};

export type Proposal = {
  id: string;
  project_id: string;
  orchestration_id: string;
  agent_id: string;
  requested_by: string;
  operation: string;
  target_id: string;
  target_label: string;
  field: string;
  before: Record<string, number | null>;
  after: Record<string, number>;
  reason: string;
  risk: "low" | "medium" | "high";
  affected: string[];
  base_version: number;
  status: string;
  decided_by: string | null;
  decided_at: string | null;
  comment: string | null;
  applied_version: number | null;
  created_at: string;
};

export type Artifact = ArtifactRef & {
  project_id: string;
  agent_id: string;
  pem_version: number;
  created_at: string;
};

export type ArtifactContent = Artifact & { content: string };

export type PremisesLoad = {
  name: string;
  power_w: number;
  length_m: number;
  phases: number;
};

export type Premises = {
  intent: string;
  procedure: string;
  building_use: string;
  use_note: string;
  holder: string;
  author: string;
  cadastral_ref: string;
  place: string;
  voltage_v: number | null;
  phases: number | null;
  earthing: string;
  simultaneity: number | null;
  area_m2: number | null;
  public_area_m2: number | null;
  lighting: string;
  emergency: string;
  plans: string;
  loads: PremisesLoad[];
  pending: string[];
};

export type Pem = {
  project: Project;
  boards: Board[];
  circuits: Circuit[];
  equipment: Equipment[];
  deliverables: Deliverable[];
  premises?: Premises;
};

export type Connector = {
  id: string;
  name: string;
  agent_id: string | null;
  mode: string;
  exchange: string;
  detail: string;
};

export type AgentRun = {
  id: string;
  agent_id: string;
  output: AgentOutput;
  project_id: string | null;
  created_at: string | null;
};

export type Validation = {
  project_id: string;
  agent_id: string;
  run_id: string;
  status: string;
  reviewer_id: string | null;
  comment: string | null;
  updated_at: string;
};

export type Me = {
  email: string;
  display_name: string;
  role: string;
  tenant_id: string;
};

export type Workspace = {
  id: string;
  name: string;
  role: string;
  current: boolean;
};

export type CodexModel = {
  id: string;
  label: string;
  provider: string;
  available: boolean;
};

export type WorkspaceChat = {
  model: string;
  text: string;
  pem_version: number;
  status?: "asking" | "started" | "answer";
  orchestration_id?: string | null;
  choices?: string[];
};

export type BudgetItem = {
  id: string;
  chapter: string;
  code: string;
  description: string;
  unit: string;
  quantity: number;
  unit_price: number;
  amount: number;
};
