import { useState } from "react";
import { Layout, type Section } from "./components/Layout";
import { isDepartment, statusMap, type DepartmentId } from "./lib/departments";
import { useProjects, useValidations } from "./lib/queries";
import { AgentsPage } from "./pages/Agents";
import { DashboardPage } from "./pages/Dashboard";
import { DepartmentPage } from "./pages/Department";
import { LoginPage } from "./pages/Login";
import { ProjectDetail } from "./pages/ProjectDetail";
import { ProjectsPage } from "./pages/Projects";
import { WorkspacePage } from "./pages/Workspace";

export function App() {
  const [authed, setAuthed] = useState(false);
  if (!authed) {
    return <LoginPage onSuccess={() => setAuthed(true)} />;
  }
  return <Workspace onLogout={() => setAuthed(false)} />;
}

function Workspace({ onLogout }: { onLogout: () => void }) {
  const projects = useProjects();
  const validations = useValidations();
  const [section, setSection] = useState<Section>("dashboard");
  const [detailId, setDetailId] = useState<string | null>(null);
  const [chosen, setChosen] = useState("");
  const projectId = chosen || projects.data?.[0]?.id || "";
  const project = (projects.data ?? []).find((item) => item.id === projectId);
  const statuses = statusMap(validations.data ?? [], projectId);

  const openProject = (id: string) => {
    setChosen(id);
    setDetailId(id);
    setSection("projects");
  };
  const openDepartment = (id: DepartmentId, target?: string) => {
    if (target) {
      setChosen(target);
    }
    setSection(id);
  };

  return (
    <Layout
      section={section}
      statuses={statuses}
      projectCode={project?.code ?? ""}
      onLogout={onLogout}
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
            onDepartment={(id) => openDepartment(id, detailId)}
          />
        ) : (
          <ProjectsPage onOpen={openProject} />
        )
      ) : null}
      {isDepartment(section) ? (
        <DepartmentPage
          id={section}
          projectId={projectId}
          onProject={setChosen}
          onDepartment={(id) => openDepartment(id)}
        />
      ) : null}
      {section === "workspace" ? <WorkspacePage projectId={projectId} onProject={setChosen} /> : null}
      {section === "agents" ? (
        <AgentsPage projectId={projectId} onProject={setChosen} onDepartment={openDepartment} />
      ) : null}
    </Layout>
  );
}
