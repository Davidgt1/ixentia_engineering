import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";

type DashboardData = { requirements: number; open_issues: number };

export function DashboardPage() {
  const query = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => api<DashboardData>("/api/v1/quality/dashboard"),
  });
  const data = query.data;
  return (
    <section>
      <h1 className="text-2xl font-semibold">Panel</h1>
      <p>Requisitos: {data ? data.requirements : "-"}</p>
      <p>Incidencias abiertas: {data ? data.open_issues : "-"}</p>
    </section>
  );
}
