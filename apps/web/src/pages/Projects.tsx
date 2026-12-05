import { useQuery } from "@tanstack/react-query";
import { api, type Project } from "../lib/api";

export function ProjectsPage({ onOpen }: { onOpen: (id: string) => void }) {
  const query = useQuery({
    queryKey: ["projects"],
    queryFn: () => api<Project[]>("/api/v1/projects"),
  });
  return (
    <section>
      <h1 className="mb-4 text-2xl font-semibold">Proyectos</h1>
      <ul className="space-y-2">
        {(query.data ?? []).map((project) => (
          <li key={project.id}>
            <button className="w-full rounded bg-white px-4 py-3 text-left shadow" type="button" onClick={() => onOpen(project.id)}>
              {project.code} · {project.name}
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
