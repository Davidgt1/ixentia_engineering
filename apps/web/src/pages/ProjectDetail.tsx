import { useQuery } from "@tanstack/react-query";
import { Button } from "../components/ui/button";
import { api, type Project } from "../lib/api";

export function ProjectDetail({ projectId, onBack }: { projectId: string; onBack: () => void }) {
  const query = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => api<Project>(`/api/v1/projects/${projectId}`),
  });
  const project = query.data;
  return (
    <section>
      <Button variant="ghost" type="button" onClick={onBack}>
        Volver
      </Button>
      <h1 className="mt-4 text-2xl font-semibold">{project ? project.name : "Proyecto"}</h1>
      {project ? (
        <p className="mt-2 text-slate-600">
          {project.code} · revision {project.revision} · {project.status}
        </p>
      ) : null}
    </section>
  );
}
