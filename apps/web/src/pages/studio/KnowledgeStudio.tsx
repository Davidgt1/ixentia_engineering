import { useState } from "react";
import { AgentBuilder } from "./AgentBuilder";
import { AgentDetail } from "./AgentDetail";
import { AgentDirectory } from "./AgentDirectory";
import { KnowledgePage } from "./KnowledgePage";
import { SkillsPage } from "./SkillsPage";
import { StudioDashboard } from "./StudioDashboard";

export type StudioView = "studio" | "studio-agents" | "studio-skills" | "studio-knowledge";

const HEADINGS: Record<StudioView, { title: string; subtitle: string }> = {
  studio: { title: "Knowledge Studio", subtitle: "Agentes, skills y conocimiento técnico de tu organización." },
  "studio-agents": { title: "Agentes", subtitle: "Los 12 del sistema y los que configura tu organización." },
  "studio-skills": { title: "Skills", subtitle: "Procedimientos versionados que se comparten entre agentes." },
  "studio-knowledge": { title: "Conocimiento", subtitle: "Fuentes que los agentes consultan y citan." },
};

export function KnowledgeStudio({ view, onView }: { view: StudioView; onView: (view: StudioView) => void }) {
  const [agentId, setAgentId] = useState("");
  const [building, setBuilding] = useState(false);
  const openAgent = (id: string) => {
    setBuilding(false);
    setAgentId(id);
    onView("studio-agents");
  };
  const heading = HEADINGS[view];
  const agentsView = view === "studio-agents";
  return (
    <section className="space-y-5">
      {!(agentsView && (agentId || building)) ? (
        <div>
          <p className="eyebrow">Knowledge Studio</p>
          <h1 className="mt-1 text-3xl font-semibold text-white">{heading.title}</h1>
          <p className="mt-1 text-sm text-mist">{heading.subtitle}</p>
        </div>
      ) : null}
      {view === "studio" ? <StudioDashboard onAgent={openAgent} /> : null}
      {agentsView && building ? (
        <AgentBuilder onBack={() => setBuilding(false)} onCreated={openAgent} />
      ) : null}
      {agentsView && !building && agentId ? (
        <AgentDetail id={agentId} onBack={() => setAgentId("")} onOpen={openAgent} />
      ) : null}
      {agentsView && !building && !agentId ? (
        <AgentDirectory onOpen={openAgent} onCreate={() => setBuilding(true)} />
      ) : null}
      {view === "studio-skills" ? <SkillsPage /> : null}
      {view === "studio-knowledge" ? <KnowledgePage /> : null}
    </section>
  );
}
