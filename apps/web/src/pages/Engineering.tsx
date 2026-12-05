import { useState } from "react";
import { Button } from "../components/ui/button";
import { api } from "../lib/api";

export function EngineeringPage() {
  const [message, setMessage] = useState("Sin calculo");
  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-semibold">Ingenieria</h1>
      <p>Los resultados mock y el DXF unifilar no estan validados electricamente.</p>
      <Button
        type="button"
        onClick={async () => {
          const body = await api<{ provider_mode: string }>("/api/v1/integrations/caneco/jobs", {
            method: "POST",
            body: JSON.stringify({ project_code: "BT-DEMO" }),
          });
          setMessage(body.provider_mode);
        }}
      >
        Lanzar Caneco mock
      </Button>
      <p>{message}</p>
    </section>
  );
}
