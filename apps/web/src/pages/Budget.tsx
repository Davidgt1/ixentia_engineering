import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { HorizontalBars } from "../components/charts";
import { Button } from "../components/ui/button";
import { Card, CardHeader } from "../components/ui/card";
import { api } from "../lib/api";
import { money } from "../lib/format";
import { useBudget } from "../lib/queries";

export function BudgetPage({ projectId }: { projectId: string }) {
  const client = useQueryClient();
  const [note, setNote] = useState("");
  const items = useBudget(projectId);
  const rows = items.data ?? [];
  const total = rows.reduce((sum, item) => sum + item.amount, 0);
  const chapters = Object.entries(
    rows.reduce<Record<string, number>>((acc, item) => {
      acc[`Cap. ${item.chapter}`] = (acc[`Cap. ${item.chapter}`] ?? 0) + item.amount;
      return acc;
    }, {}),
  ).map(([name, value]) => ({ name, value: Math.round(value * 100) / 100 }));
  return (
    <div className="grid gap-4 min-[1900px]:grid-cols-[1.5fr_1fr]">
      <Card className="overflow-hidden">
        <CardHeader
          title="Medición y presupuesto"
          subtitle={`${rows.length} partidas`}
          action={<p className="font-mono text-xl text-white">{money(total)}</p>}
        />
        <div className="mt-3 overflow-x-auto">
          <table className="data-table">
            <thead>
              <tr>
                <th>Cap.</th>
                <th>Código</th>
                <th>Descripción</th>
                <th>Ud.</th>
                <th className="text-right">Cant.</th>
                <th className="text-right">Precio</th>
                <th className="text-right">Importe</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((item) => (
                <tr key={item.id}>
                  <td className="font-mono text-xs text-mist">{item.chapter}</td>
                  <td className="font-mono text-xs text-electric">{item.code}</td>
                  <td>{item.description}</td>
                  <td className="text-mist">{item.unit}</td>
                  <td className="text-right font-mono">{item.quantity}</td>
                  <td className="text-right font-mono">{money(item.unit_price)}</td>
                  <td className="text-right font-mono text-white">{money(item.amount)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
      <div className="space-y-4">
        <Card>
          <CardHeader title="Importe por capítulo" />
          <div className="px-2 pb-3">
            <HorizontalBars data={chapters} unit="€" />
          </div>
        </Card>
        <Card className="p-5">
          <p className="text-sm text-mist">
            Importa un BC3 de ejemplo. La lectura es estructural y no certifica FIEBDC.
          </p>
          <Button
            type="button"
            variant="outline"
            className="mt-4"
            onClick={async () => {
              const body = await api<{ total: number }>("/api/v1/budgets/import/bc3", {
                method: "POST",
                body: JSON.stringify({
                  project_id: projectId,
                  content: "~V|Ixentia|FIEBDC-3/2020|demo|\n~D|CAP01\\PART01|ud|Punto de luz ficticio|10|12.50|2026|0|\n",
                }),
              });
              setNote(`Total leído: ${money(body.total)}`);
              await client.invalidateQueries({ queryKey: ["budget", projectId] });
            }}
          >
            Importar BC3 de ejemplo
          </Button>
          {note ? <p className="mt-3 text-sm text-ai">{note}</p> : null}
        </Card>
      </div>
    </div>
  );
}
