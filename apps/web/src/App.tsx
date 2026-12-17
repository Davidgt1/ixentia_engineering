import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { Layout, type Section } from "./components/Layout";
import { isPart, PARTS, runningAgents, statusMap, workSignal, type PartId, type WorkSignal } from "./lib/departments";
import { api } from "./lib/api";
import { proposalsFor } from "./components/AcceptWork";
import { lightingCircuitTags } from "./lib/projectDocument";
import { useOrchestrations, usePem, useProjects, useProposals, useValidations } from "./lib/queries";
import { AgentsPage } from "./pages/Agents";
import { DashboardPage } from "./pages/Dashboard";
import { DepartmentPage } from "./pages/Department";
import { LoginPage } from "./pages/Login";
import { ProjectDetail } from "./pages/ProjectDetail";
import { ProfilePage } from "./pages/Profile";
import { ProjectsPage } from "./pages/Projects";
import { WorkspacePage } from "./pages/Workspace";

export function App() {
  const [authed, setAuthed] = useState<boolean | null>(null);

  useEffect(() => {
    let cancelled = false;
    const restore = async () => {
      try {
        await api("/api/v1/auth/me");
        if (!cancelled) {
          setAuthed(true);
        }
      } catch {
        if (!cancelled) {
          setAuthed(false);
        }
      }
    };
    void restore();
    return () => {
      cancelled = true;
    };
  }, []);

  if (authed === null) {
    return (
      <div className="grid min-h-screen place-items-center bg-night text-sm text-mist">Comprobando la sesión…</div>
    );
  }
  if (!authed) {
    return <LoginPage onSuccess={() => setAuthed(true)} />;
  }
  return (
    <Workspace
      onLogout={() => {
        void api("/api/v1/auth/logout", { method: "POST" }).finally(() => setAuthed(false));
      }}
    />
  );
}

function Workspace({ onLogout }: { onLogout: () => void }) {
  const client = useQueryClient();
  const projects = useProjects();
  const validations = useValidations();
  const [section, setSection] = useState<Section>("dashboard");
  const [detailId, setDetailId] = useState<string | null>(null);
  const [chosen, setChosen] = useState("");
  const projectId = chosen || projects.data?.[0]?.id || "";
  const orchestrations = useOrchestrations(projectId);
  const pem = usePem(projectId);
  const proposals = useProposals(projectId);
  const project = (projects.data ?? []).find((item) => item.id === projectId);
  const agentStatuses = statusMap(validations.data ?? [], projectId);
  const running = runningAgents(orchestrations.data ?? []);
  const lightTags = lightingCircuitTags(pem.data);
  const statuses = Object.fromEntries(
    PARTS.map((item) => [
      item.id,
      workSignal(agentStatuses, item, running, proposalsFor(item.id, item.agents, proposals.data ?? [], lightTags).length),
    ]),
  ) as Record<PartId, WorkSignal>;

  const openProject = (id: string) => {
    setChosen(id);
    setDetailId(id);
    setSection("projects");
  };
  const openPart = (id: PartId, target?: string) => {
    if (target) {
      setChosen(target);
    }
    setSection(id);
  };
  const openWorkspace = async (id: string) => {
    await api(`/api/v1/auth/workspaces/${id}/open`, { method: "POST" });
    setChosen("");
    setDetailId(null);
    setSection("workspace");
    await client.invalidateQueries();
  };

  return (
    <Layout
      section={section}
      statuses={statuses}
      projectCode={project?.code ?? ""}
      onLogout={onLogout}
      onWorkspace={openWorkspace}
      onSection={(next) => {
        setSection(next);
        setDetailId(null);
      }}
    >
      {section === "dashboard" ? <DashboardPage onOpen={openProject} /> : null}
      {section === "projects" ? (
        detailId ? (
          <ProjectDetail
            projectId={detailId}
            onBack={() => setDetailId(null)}
            onDepartment={(id) => openPart(id, detailId)}
          />
        ) : (
          <ProjectsPage
            onOpen={openProject}
            onSwitched={() => {
              setChosen("");
              setDetailId(null);
              void client.invalidateQueries();
            }}
            onCreated={(id) => {
              setChosen(id);
              setDetailId(null);
              setSection("workspace");
            }}
          />
        )
      ) : null}
      {isPart(section) ? <DepartmentPage id={section} projectId={projectId} onProject={setChosen} /> : null}
      {section === "workspace" ? <WorkspacePage projectId={projectId} onProject={setChosen} /> : null}
      {section === "agents" ? <AgentsPage projectId={projectId} onProject={setChosen} /> : null}
      {section === "profile" ? <ProfilePage onOpened={openWorkspace} /> : null}
    </Layout>
  );
}
