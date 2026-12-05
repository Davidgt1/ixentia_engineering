import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Button } from "../components/ui/button";
import { api } from "../lib/api";
import { loginSchema, type LoginValues } from "../lib/schemas";

export function LoginPage({ onSuccess }: { onSuccess: () => void }) {
  const form = useForm<LoginValues>({ resolver: zodResolver(loginSchema) });
  return (
    <main className="min-h-screen grid place-items-center">
      <form
        className="w-full max-w-sm space-y-4 rounded-lg bg-white p-6 shadow"
        onSubmit={form.handleSubmit(async (values) => {
          await api("/api/v1/auth/login", { method: "POST", body: JSON.stringify(values) });
          onSuccess();
        })}
      >
        <h1 className="text-xl font-semibold">Entrar</h1>
        <input className="w-full rounded border px-3 py-2" type="email" placeholder="Correo" {...form.register("email")} />
        <input className="w-full rounded border px-3 py-2" type="password" placeholder="Contrasena" {...form.register("password")} />
        <Button type="submit">Acceder</Button>
      </form>
    </main>
  );
}
