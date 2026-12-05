import { useState } from "react";
import { Layout } from "./components/Layout";
import { DashboardPage } from "./pages/Dashboard";
import { EngineeringPage } from "./pages/Engineering";
import { LoginPage } from "./pages/Login";
import { ProjectDetail } from "./pages/ProjectDetail";
import { ProjectsPage } from "./pages/Projects";

export function App() {
  const [authed, setAuthed] = useState(false);
  const [projectId, setProjectId] = useState<string | null>(null);
  const [section, setSection] = useState<"projects" | "engineering" | "dashboard">("dashboard");
  if (!authed) {
    return <LoginPage onSuccess={() => setAuthed(true)} />;
  }
  return (
    <Layout onLogout={() => setAuthed(false)} onSection={setSection}>
      {section === "dashboard" ? (
        <DashboardPage />
      ) : section === "engineering" ? (
        <EngineeringPage />
      ) : projectId ? (
        <ProjectDetail projectId={projectId} onBack={() => setProjectId(null)} />
      ) : (
        <ProjectsPage onOpen={setProjectId} />
      )}
    </Layout>
  );
}
