import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Button } from "../components/ui/button";
import { BudgetPage } from "./Budget";
import { api, type Project } from "../lib/api";

type Doc = { id: string; original_name: string; revision: number; status: string };

export function ProjectDetail({ projectId, onBack }: { projectId: string; onBack: () => void }) {
  const query = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => api<Project>(`/api/v1/projects/${projectId}`),
  });
  const project = query.data;
  const client = useQueryClient();
  const documents = useQuery({
    queryKey: ["documents", projectId],
    queryFn: () => api<Doc[]>(`/api/v1/documents?project_id=${projectId}`),
  });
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
      <form
        className="mt-6 space-y-3"
        onSubmit={async (event) => {
          event.preventDefault();
          const form = new FormData(event.currentTarget);
          form.set("project_id", projectId);
          await api("/api/v1/documents", { method: "POST", body: form });
          await client.invalidateQueries({ queryKey: ["documents", projectId] });
        }}
      >
        <BudgetPage projectId={projectId} />
        <h2 className="text-lg font-semibold">Documentos</h2>
        <input name="upload" type="file" />
        <Button type="submit">Subir</Button>
        <ul>
          {(documents.data ?? []).map((item) => (
            <li key={item.id}>
              {item.original_name} · r{item.revision} · {item.status}
            </li>
          ))}
        </ul>
      </form>
    </section>
  );
}
