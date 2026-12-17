import { useQueries, useQuery } from "@tanstack/react-query";
import {
  api,
  type AgentRun,
  type AgentTask,
  type Artifact,
  type ArtifactContent,
  type Board,
  type BudgetItem,
  type Change,
  type Circuit,
  type CodexModel,
  type Citation,
  type Connector,
  type Deliverable,
  type Equipment,
  type Issue,
  type Me,
  type Orchestration,
  type Pem,
  type Project,
  type Proposal,
  type Requirement,
  type Validation,
  type Workspace,
} from "./api";

export const useProjects = () =>
  useQuery({ queryKey: ["projects"], queryFn: () => api<Project[]>("/api/v1/projects") });

export const useRequirements = () =>
  useQuery({ queryKey: ["requirements"], queryFn: () => api<Requirement[]>("/api/v1/requirements") });

export const useIssues = () => useQuery({ queryKey: ["issues"], queryFn: () => api<Issue[]>("/api/v1/issues") });

export const useChanges = () => useQuery({ queryKey: ["changes"], queryFn: () => api<Change[]>("/api/v1/changes") });

export const useNotices = () =>
  useQuery({
    queryKey: ["notices"],
    queryFn: () => api<{ items: { id: string; message: string }[] }>("/api/v1/notifications"),
  });

export const useRuns = () => useQuery({ queryKey: ["runs"], queryFn: () => api<AgentRun[]>("/api/v1/agents/runs") });

export const useValidations = () =>
  useQuery({ queryKey: ["validations"], queryFn: () => api<Validation[]>("/api/v1/agents/validations") });

export const useMe = () => useQuery({ queryKey: ["me"], queryFn: () => api<Me>("/api/v1/auth/me") });

export const useWorkspaces = () =>
  useQuery({ queryKey: ["workspaces"], queryFn: () => api<Workspace[]>("/api/v1/auth/workspaces") });

export const useSkills = () =>
  useQuery({ queryKey: ["skills"], queryFn: () => api<{ skills: string[] }>("/api/v1/skills") });

export const useBoards = (projectId: string) =>
  useQuery({
    queryKey: ["boards", projectId],
    queryFn: () => api<Board[]>(`/api/v1/projects/${projectId}/boards`),
    enabled: Boolean(projectId),
  });

export const useCircuits = (projectId: string) =>
  useQuery({
    queryKey: ["circuits", projectId],
    queryFn: () => api<Circuit[]>(`/api/v1/projects/${projectId}/circuits`),
    enabled: Boolean(projectId),
  });

export const useEquipment = (projectId: string) =>
  useQuery({
    queryKey: ["equipment", projectId],
    queryFn: () => api<Equipment[]>(`/api/v1/projects/${projectId}/equipment`),
    enabled: Boolean(projectId),
  });

export const useDeliverables = (projectId: string) =>
  useQuery({
    queryKey: ["deliverables", projectId],
    queryFn: () => api<Deliverable[]>(`/api/v1/projects/${projectId}/deliverables`),
    enabled: Boolean(projectId),
  });

export const useBudget = (projectId: string) =>
  useQuery({
    queryKey: ["budget", projectId],
    queryFn: () => api<BudgetItem[]>(`/api/v1/budgets/items?project_id=${projectId}`),
    enabled: Boolean(projectId),
  });

const RUNNING = new Set(["queued", "running"]);

export const useOrchestrations = (projectId: string) =>
  useQuery({
    queryKey: ["orchestrations", projectId],
    queryFn: () => api<Orchestration[]>(`/api/v1/agents/orchestrations?project_id=${projectId}`),
    enabled: Boolean(projectId),
    refetchInterval: (query) => (query.state.data?.some((item) => RUNNING.has(item.status)) ? 1500 : false),
  });

export const useOrchestration = (id: string) =>
  useQuery({
    queryKey: ["orchestration", id],
    queryFn: () => api<Orchestration>(`/api/v1/agents/orchestrations/${id}`),
    enabled: Boolean(id),
    refetchInterval: (query) => (query.state.data && RUNNING.has(query.state.data.status) ? 1000 : false),
  });

export const useTasks = () =>
  useQuery({ queryKey: ["tasks"], queryFn: () => api<AgentTask[]>("/api/v1/agents/tasks"), refetchInterval: 5000 });

export const useProposals = (projectId?: string, refetchInterval?: number) =>
  useQuery({
    queryKey: ["proposals", projectId ?? "all"],
    queryFn: () => api<Proposal[]>(`/api/v1/agents/proposals${projectId ? `?project_id=${projectId}` : ""}`),
    refetchInterval,
  });

export const useArtifacts = (projectId: string, refetchInterval?: number) =>
  useQuery({
    queryKey: ["artifacts", projectId],
    queryFn: () => api<Artifact[]>(`/api/v1/agents/artifacts?project_id=${projectId}`),
    enabled: Boolean(projectId),
    refetchInterval,
  });

export const useArtifact = (id: string) =>
  useQuery({
    queryKey: ["artifact", id],
    queryFn: () => api<ArtifactContent>(`/api/v1/agents/artifacts/${id}`),
    enabled: Boolean(id),
  });

export const usePem = (projectId: string, refetchInterval?: number) =>
  useQuery({
    queryKey: ["pem", projectId],
    queryFn: () => api<Pem>(`/api/v1/projects/${projectId}/pem`),
    enabled: Boolean(projectId),
    refetchInterval,
  });

export const useCodexModels = () =>
  useQuery({
    queryKey: ["codex-models"],
    queryFn: () => api<CodexModel[]>("/api/v1/agents/models"),
    refetchInterval: 60_000,
  });

export const useConnectors = () =>
  useQuery({ queryKey: ["connectors"], queryFn: () => api<Connector[]>("/api/v1/integrations/connectors") });

export const useCitations = (query: string, itc: string) =>
  useQuery({
    queryKey: ["citations", query, itc],
    queryFn: () =>
      api<Citation[]>(
        `/api/v1/agents/knowledge/search?${new URLSearchParams({ q: query, ...(itc ? { itc } : {}) }).toString()}`,
      ),
    enabled: query.trim().length >= 3,
  });

export function usePortfolio(projects: Project[]) {
  const circuits = useQueries({
    queries: projects.map((project) => ({
      queryKey: ["circuits", project.id],
      queryFn: () => api<Circuit[]>(`/api/v1/projects/${project.id}/circuits`),
    })),
  });
  const budgets = useQueries({
    queries: projects.map((project) => ({
      queryKey: ["budget", project.id],
      queryFn: () => api<BudgetItem[]>(`/api/v1/budgets/items?project_id=${project.id}`),
    })),
  });
  return projects.map((project, index) => ({
    project,
    circuits: circuits[index]?.data ?? [],
    budget: budgets[index]?.data ?? [],
  }));
}
