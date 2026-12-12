import { ReactNode } from "react";
import { Bot, FolderKanban, LayoutDashboard, LogOut, Sparkles, Zap } from "lucide-react";
import { BY_ID, DEPARTMENTS, isDepartment, type DepartmentId, type StatusKey } from "../lib/departments";
import { useMe } from "../lib/queries";
import { cn } from "../lib/utils";
import { StatusDot } from "./ValidationChain";
import { Badge } from "./ui/badge";

export type Section = "dashboard" | "projects" | "workspace" | "agents" | DepartmentId;

const GENERAL: { id: Section; label: string; icon: typeof LayoutDashboard }[] = [
  { id: "dashboard", label: "Command Center", icon: LayoutDashboard },
  { id: "projects", label: "Proyectos", icon: FolderKanban },
  { id: "workspace", label: "Workspace IA", icon: Sparkles },
];

const TITLES: Record<"dashboard" | "projects" | "workspace" | "agents", string> = {
  dashboard: "Engineering overview",
  projects: "Cartera de proyectos",
  workspace: "Workspace de ingeniería",
  agents: "Supervisión de agentes",
};

function NavButton({
  active,
  onClick,
  icon: Icon,
  children,
  trailing,
}: {
  active: boolean;
  onClick: () => void;
  icon: typeof LayoutDashboard;
  children: ReactNode;
  trailing?: ReactNode;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={cn(
        "flex w-full items-center gap-3 rounded-lg px-3 py-2 text-left text-sm transition-colors",
        active ? "bg-electric/15 text-white shadow-[inset_2px_0_0_#00A8FF]" : "text-mist hover:bg-panel hover:text-white",
      )}
    >
      <Icon className={cn("h-4 w-4 shrink-0", active ? "text-electric" : "text-mist")} />
      <span className="min-w-0 flex-1 truncate">{children}</span>
      {trailing}
    </button>
  );
}

export function Layout({
  children,
  section,
  statuses,
  projectCode,
  onLogout,
  onSection,
}: {
  children: ReactNode;
  section: Section;
  statuses: Record<DepartmentId, StatusKey>;
  projectCode: string;
  onLogout: () => void;
  onSection: (section: Section) => void;
}) {
  const me = useMe();
  const initials = (me.data?.display_name ?? "IX").slice(0, 2).toUpperCase();
  const title = isDepartment(section) ? `Departamento · ${BY_ID[section].name}` : TITLES[section];
  return (
    <div className="min-h-screen bg-night text-slate-100 lg:grid lg:grid-cols-[264px_1fr]">
      <aside className="flex flex-col border-r border-edge bg-deep lg:sticky lg:top-0 lg:h-screen">
        <div className="flex items-center gap-3 px-5 py-5">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-gradient-to-br from-electric to-[#0057B8] shadow-glow">
            <Zap className="h-5 w-5 text-white" />
          </div>
          <div>
            <p className="text-sm font-bold tracking-wide text-white">IXENTIA</p>
            <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-electric">
              Engineering intelligence
            </p>
          </div>
        </div>
        <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-2">
          <div className="space-y-1">
            {GENERAL.map((item) => (
              <NavButton key={item.id} active={section === item.id} onClick={() => onSection(item.id)} icon={item.icon}>
                {item.label}
              </NavButton>
            ))}
          </div>
          <div>
            <div className="mb-2 flex items-center justify-between px-3">
              <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-mist">Departamentos</p>
              {projectCode ? <span className="font-mono text-[10px] text-electric">{projectCode}</span> : null}
            </div>
            <div className="space-y-0.5">
              {DEPARTMENTS.map((item) => (
                <NavButton
                  key={item.id}
                  active={section === item.id}
                  onClick={() => onSection(item.id)}
                  icon={item.icon}
                  trailing={<StatusDot status={statuses[item.id]} />}
                >
                  <span className="mr-1.5 font-mono text-[10px] text-mist">{item.phase}</span>
                  {item.name}
                </NavButton>
              ))}
            </div>
          </div>
          <div>
            <p className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-[0.14em] text-mist">Supervisión</p>
            <NavButton active={section === "agents"} onClick={() => onSection("agents")} icon={Bot}>
              Agentes IA
            </NavButton>
          </div>
        </nav>
        <div className="m-3 rounded-lg border border-edge bg-panel p-3">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-risk">Aviso técnico</p>
          <p className="mt-1 text-xs leading-5 text-mist">
            Los agentes calculan de forma determinista y los conectores de fabricante son mock. La validación la decide
            una persona.
          </p>
        </div>
      </aside>
      <div className="min-w-0">
        <header className="flex items-center justify-between gap-4 border-b border-edge bg-night/80 px-6 py-3 backdrop-blur">
          <div>
            <p className="eyebrow">{title} / 2026</p>
          </div>
          <div className="flex items-center gap-4">
            <Badge tone="green" pulse>
              Sistema en línea
            </Badge>
            <div className="flex items-center gap-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-full bg-raised text-xs font-semibold text-ai">
                {initials}
              </div>
              <div className="hidden text-right sm:block">
                <p className="text-sm leading-4 text-white">{me.data?.display_name ?? "Sesión"}</p>
                <p className="text-[11px] uppercase tracking-wide text-mist">{me.data?.role ?? ""}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={onLogout}
              className="rounded-lg p-2 text-mist hover:bg-panel hover:text-white"
              aria-label="Salir"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </header>
        <main className="px-6 py-6">{children}</main>
      </div>
    </div>
  );
}
