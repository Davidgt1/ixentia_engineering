import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { Activity, Bot, Network, Zap } from "lucide-react";
import { useForm } from "react-hook-form";
import { ElectricBackdrop } from "../components/ElectricBackdrop";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { api } from "../lib/api";
import { loginSchema, type LoginValues } from "../lib/schemas";

const FEATURES = [
  { icon: Network, title: "Unifilares vivos", text: "Cuadros, circuitos y equipos conectados al expediente." },
  { icon: Bot, title: "Agentes de ingeniería", text: "Un agente por departamento. Cada trabajo lo verifica una persona." },
  { icon: Activity, title: "Riesgo y trazabilidad", text: "Incidencias, cambios de revisión y presupuesto en un panel." },
];

export function LoginPage({ onSuccess }: { onSuccess: () => void }) {
  const [error, setError] = useState("");
  const form = useForm<LoginValues>({ resolver: zodResolver(loginSchema) });
  return (
    <main className="grid-backdrop relative min-h-screen overflow-hidden text-slate-100 lg:grid lg:grid-cols-[1.15fr_0.85fr]">
      <ElectricBackdrop />
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_55%,rgba(7,17,31,0.75)_100%)]" />
      <div className="pointer-events-none absolute bottom-[calc(18%-3.5rem)] right-8 hidden items-center gap-3 font-mono text-[10px] uppercase tracking-[0.2em] text-mist/70 lg:flex">
        <span className="text-electric">L1</span>
        <span className="text-ai">L2</span>
        <span className="text-ok">L3</span>
        <span>400 V · 50 Hz</span>
      </div>
      <section className="relative z-10 hidden flex-col justify-between p-12 lg:flex">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-gradient-to-br from-electric to-[#0057B8] shadow-glow">
            <Zap className="h-5 w-5 text-white" />
          </div>
          <div>
            <p className="font-bold tracking-wide">IXENTIA</p>
            <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-electric">
              Engineering intelligence
            </p>
          </div>
        </div>
        <div className="max-w-xl">
          <Badge tone="cyan" pulse>
            Plataforma de ingeniería eléctrica
          </Badge>
          <h1 className="mt-5 text-5xl font-semibold leading-[1.08] text-white">
            El centro de control de tus proyectos de baja tensión.
          </h1>
          <div className="mt-10 grid gap-3">
            {FEATURES.map((item) => {
              const Icon = item.icon;
              return (
                <div key={item.title} className="flex items-start gap-4 rounded-xl border border-edge bg-panel/70 p-4 backdrop-blur">
                  <Icon className="mt-0.5 h-5 w-5 text-ai" />
                  <div>
                    <p className="font-medium text-white">{item.title}</p>
                    <p className="text-sm text-mist">{item.text}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
        <p className="text-xs text-mist">Los cálculos de fabricante en esta versión son simulados.</p>
      </section>
      <section className="relative z-10 grid min-h-screen place-items-center px-6 py-16 lg:min-h-0">
        <form
          className="w-full max-w-sm rounded-2xl border border-edge bg-panel/90 p-8 shadow-panel backdrop-blur"
          onSubmit={form.handleSubmit(async (values) => {
            setError("");
            try {
              await api("/api/v1/auth/login", { method: "POST", body: JSON.stringify(values) });
              onSuccess();
            } catch {
              setError("Credenciales no válidas");
            }
          })}
        >
          <p className="eyebrow">Acceso seguro</p>
          <h2 className="mt-2 text-2xl font-semibold text-white">Entrar al Command Center</h2>
          <label className="mt-8 block text-sm text-mist">
            Correo
            <input className="field mt-1.5" type="email" autoComplete="username" {...form.register("email")} />
          </label>
          <label className="mt-4 block text-sm text-mist">
            Contraseña
            <input
              className="field mt-1.5"
              type="password"
              autoComplete="current-password"
              {...form.register("password")}
            />
          </label>
          {error ? <p className="mt-3 text-sm text-fault">{error}</p> : null}
          <Button className="mt-6 w-full py-2.5" type="submit">
            Acceder
          </Button>
        </form>
      </section>
    </main>
  );
}
