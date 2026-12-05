import { useState } from "react";
import { Button } from "../components/ui/button";
import { api } from "../lib/api";

export function BudgetPage({ projectId }: { projectId: string }) {
  const [total, setTotal] = useState("");
  return (
    <section>
      <h2 className="text-lg font-semibold">Presupuesto</h2>
      <Button
        type="button"
        onClick={async () => {
          const body = await api<{ total: number }>("/api/v1/budgets/import/bc3", {
            method: "POST",
            body: JSON.stringify({
              project_id: projectId,
              content: "~V|Ixentia|FIEBDC-3/2020|demo|\n~D|CAP01\\PART01|ud|Punto de luz ficticio|10|12.50|2026|0|\n",
            }),
          });
          setTotal(String(body.total));
        }}
      >
        Importar BC3 mock
      </Button>
      <p>{total}</p>
    </section>
  );
}
