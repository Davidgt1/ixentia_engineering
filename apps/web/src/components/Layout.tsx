import { ReactNode } from "react";
import { Button } from "./ui/button";

export function Layout({ children, onLogout }: { children: ReactNode; onLogout: () => void }) {
  return (
    <div className="min-h-screen grid grid-cols-[220px_1fr]">
      <aside className="bg-slate-900 text-slate-100 p-4">
        <p className="font-semibold mb-6">Ixentia Engineering</p>
        <p className="text-sm text-slate-300">Proyectos</p>
      </aside>
      <div>
        <header className="flex justify-end border-b bg-white px-6 py-3">
          <Button variant="ghost" onClick={onLogout} type="button">
            Salir
          </Button>
        </header>
        <main className="p-6">{children}</main>
      </div>
    </div>
  );
}
