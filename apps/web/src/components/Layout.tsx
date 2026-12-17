import { ReactNode, useState } from "react";
import { Bot, FolderKanban, LayoutDashboard, LogOut, Menu, Sparkles, UserRound, Zap } from "lucide-react";
import { isPart, PART_BY_ID, PARTS, signalKey, WORK_VIEW, type PartId, type WorkSignal } from "../lib/departments";
import { useMe, useWorkspaces } from "../lib/queries";
import { cn } from "../lib/utils";
import { StatusDot } from "./ValidationChain";
import { Badge } from "./ui/badge";

export type Section = "dashboard" | "projects" | "workspace" | "agents" | "profile" | PartId;

const GENERAL: { id: Section; label: string; icon: typeof LayoutDashboard }[] = [
  { id: "dashboard", label: "Command Center", icon: LayoutDashboard },
  { id: "projects", label: "Proyectos", icon: FolderKanban },
  { id: "workspace", label: "Workspace IA", icon: Sparkles },
];

const TITLES: Record<"dashboard" | "projects" | "workspace" | "agents" | "profile", string> = {
  dashboard: "Engineering overview",
  projects: "Cartera de proyectos",
  workspace: "Workspace de ingeniería",
  agents: "Supervisión de agentes",
  profile: "Perfil",
};

function NavButton({
  active,
  compact,
  label,
  onClick,
  icon: Icon,
  children,
  trailing,
}: {
  active: boolean;
  compact: boolean;
  label: string;
  onClick: () => void;
  icon: typeof LayoutDashboard;
  children: ReactNode;
  trailing?: ReactNode;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      title={label}
      aria-label={compact ? label : undefined}
      className={cn(
        "flex w-full items-center rounded-lg py-2 text-left text-sm transition-colors",
        compact ? "justify-center px-2" : "gap-3 px-3",
        active ? "bg-electric/15 text-white shadow-[inset_2px_0_0_#00A8FF]" : "text-mist hover:bg-panel hover:text-white",
      )}
    >
      <span className="relative">
        <Icon className={cn("h-4 w-4 shrink-0", active ? "text-electric" : "text-mist")} />
        {compact && trailing ? <span className="absolute -right-1.5 -top-1">{trailing}</span> : null}
      </span>
      {compact ? null : <span className="min-w-0 flex-1 truncate">{children}</span>}
      {compact ? null : trailing}
    </button>
  );
}

const NAV_KEY = "ixentia.nav-open";

function readNavOpen(): boolean {
  const saved = sessionStorage.getItem(NAV_KEY);
  return saved === null ? true : saved === "1";
}

export function Layout({
  children,
  section,
  statuses,
  projectCode,
  onLogout,
  onSection,
  onWorkspace,
}: {
  children: ReactNode;
  section: Section;
  statuses: Record<PartId, WorkSignal>;
  projectCode: string;
  onLogout: () => void;
  onSection: (section: Section) => void;
  onWorkspace: (id: string) => Promise<void>;
}) {
  const me = useMe();
  const workspaces = useWorkspaces();
  const initials = (me.data?.display_name ?? "IX").slice(0, 2).toUpperCase();
  const title = isPart(section) ? `Expediente · ${PART_BY_ID[section].name}` : TITLES[section];
  const [open, setOpen] = useState(readNavOpen);
  const [workspaceError, setWorkspaceError] = useState("");
  const currentWorkspace = (workspaces.data ?? []).find((item) => item.current);
  const toggleNav = () => {
    setOpen((value) => {
      const next = !value;
      sessionStorage.setItem(NAV_KEY, next ? "1" : "0");
      return next;
    });
  };
  return (
    <div className="flex h-screen overflow-hidden bg-night text-slate-100">
      <aside
        id="app-nav"
        className={cn(
          "flex h-full shrink-0 flex-col overflow-hidden border-r border-edge bg-deep transition-[width] duration-200",
          open ? "w-64" : "w-14",
        )}
      >
        <div className={cn("flex items-center gap-2 py-4", open ? "px-3" : "justify-center px-2")}>
          <button
            type="button"
            onClick={toggleNav}
            aria-expanded={open}
            aria-controls="app-nav"
            aria-label={open ? "Plegar menú" : "Abrir menú"}
            className="rounded-lg p-2 text-mist hover:bg-panel hover:text-white"
          >
            <Menu className="h-5 w-5" />
          </button>
          {open ? (
            <>
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-electric to-[#0057B8] shadow-glow">
                <Zap className="h-5 w-5 text-white" />
              </div>
              <div className="min-w-0">
                <p className="text-sm font-bold tracking-wide text-white">IXENTIA</p>
                <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-electric">
                  Engineering intelligence
                </p>
              </div>
            </>
          ) : null}
        </div>
        {open ? (
          <div className="px-3 pb-2">
            <label className="text-[10px] font-semibold uppercase tracking-[0.14em] text-mist">
              Workspace
              <select
                className="field mt-1.5"
                value={currentWorkspace?.id ?? ""}
                onChange={(event) => {
                  const next = event.target.value;
                  if (!next || next === currentWorkspace?.id) {
                    return;
                  }
                  setWorkspaceError("");
                  void onWorkspace(next).catch(() => setWorkspaceError("No se ha podido abrir el workspace."));
                }}
              >
                {(workspaces.data ?? []).map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name}
                  </option>
                ))}
              </select>
            </label>
            {workspaceError ? <p className="mt-1 text-xs text-fault">{workspaceError}</p> : null}
          </div>
        ) : null}
        <nav className="flex min-h-0 flex-1 flex-col">
          <div className={cn("flex-1 space-y-3 overflow-y-auto py-2", open ? "px-3" : "px-1")}>
            <div className="space-y-1">
              {GENERAL.map((item) => (
                <NavButton
                  key={item.id}
                  compact={!open}
                  label={item.label}
                  active={section === item.id}
                  onClick={() => onSection(item.id)}
                  icon={item.icon}
                >
                  {item.label}
                </NavButton>
              ))}
            </div>
            <div>
              {open ? (
                <div className="mb-2 flex items-center justify-between px-3">
                  <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-mist">Expediente</p>
                  {projectCode ? <span className="font-mono text-[10px] text-electric">{projectCode}</span> : null}
                </div>
              ) : (
                <div className="mx-2 mb-2 border-t border-edge" />
              )}
              <div className="space-y-0.5">
                {PARTS.map((item, index) => (
                  <NavButton
                    key={item.id}
                    compact={!open}
                    label={`${item.name}: ${WORK_VIEW[statuses[item.id]].text}`}
                    active={section === item.id}
                    onClick={() => onSection(item.id)}
                    icon={item.icon}
                    trailing={<StatusDot status={signalKey(statuses[item.id])} pulse={statuses[item.id] === "working"} />}
                  >
                    <span className="mr-1.5 font-mono text-[10px] text-mist">{index + 1}</span>
                    {item.name}
                  </NavButton>
                ))}
              </div>
            </div>
            <div>
              {open ? (
                <p className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-[0.14em] text-mist">Supervisión</p>
              ) : (
                <div className="mx-2 mb-2 border-t border-edge" />
              )}
              <NavButton
                compact={!open}
                label="Agentes IA"
                active={section === "agents"}
                onClick={() => onSection("agents")}
                icon={Bot}
              >
                Agentes IA
              </NavButton>
            </div>
            <div>
              {open ? (
                <p className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-[0.14em] text-mist">Cuenta</p>
              ) : (
                <div className="mx-2 mb-2 border-t border-edge" />
              )}
              <NavButton
                compact={!open}
                label="Perfil"
                active={section === "profile"}
                onClick={() => onSection("profile")}
                icon={UserRound}
              >
                Perfil
              </NavButton>
            </div>
          </div>
          {open ? (
            <div className="m-3 rounded-lg border border-edge bg-panel p-3">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-risk">Aviso técnico</p>
              <p className="mt-1 text-xs leading-5 text-mist">
                Los agentes calculan de forma determinista y los conectores de fabricante son mock. La validación la decide
                una persona.
              </p>
            </div>
          ) : null}
        </nav>
      </aside>
      <div className="flex h-full min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
        <header className="flex shrink-0 items-center justify-between gap-4 border-b border-edge bg-night/80 px-6 py-3 backdrop-blur">
          <p className="eyebrow truncate">{title} / 2026</p>
          <div className="flex items-center gap-4">
            <Badge tone="green" pulse>
              Sistema en línea
            </Badge>
            <button
              type="button"
              onClick={() => onSection("profile")}
              className="flex items-center gap-2 rounded-lg px-1 py-1 hover:bg-panel"
              aria-label="Abrir perfil"
            >
              <div className="flex h-8 w-8 items-center justify-center rounded-full bg-raised text-xs font-semibold text-ai">
                {initials}
              </div>
              <div className="hidden text-right sm:block">
                <p className="text-sm leading-4 text-white">{me.data?.display_name ?? "Sesión"}</p>
                <p className="text-[11px] uppercase tracking-wide text-mist">{me.data?.role ?? ""}</p>
              </div>
            </button>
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
        <main
          className={
            section === "workspace" || isPart(section)
              ? "flex min-h-0 flex-1 flex-col overflow-hidden px-3 py-3"
              : section === "profile"
                ? "min-h-0 flex-1 overflow-y-auto px-4 py-3"
                : "min-h-0 flex-1 overflow-y-auto px-6 py-6"
          }
        >
          {children}
        </main>
      </div>
    </div>
  );
}
