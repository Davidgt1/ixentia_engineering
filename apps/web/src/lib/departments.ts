import {
  BookOpen,
  Calculator,
  ClipboardList,
  Crown,
  FileStack,
  GitCompareArrows,
  Lightbulb,
  Network,
  Package,
  PencilRuler,
  Ruler,
  ShieldCheck,
  Wallet,
} from "lucide-react";
import type { Validation } from "./api";

export type DepartmentId =
  | "requirements-engineer"
  | "regulations"
  | "electrical-design"
  | "electrical-calculation"
  | "cad-unifilar"
  | "equipment"
  | "measurement-engineer"
  | "budget-engineer"
  | "documentation"
  | "technical-qa"
  | "revision-impact"
  | "chief-engineer";

export type Department = {
  id: DepartmentId;
  name: string;
  agent: string;
  phase: number;
  icon: typeof Network;
  requires: DepartmentId[];
  mission: string;
  checks: string[];
  prompt: string;
};

export const PHASES: Record<number, string> = {
  1: "Definición",
  2: "Diseño",
  3: "Cuantificación",
  4: "Entrega",
  5: "Control",
  6: "Dirección",
};

export const DEPARTMENTS: Department[] = [
  {
    id: "requirements-engineer",
    name: "Requisitos",
    agent: "Agente de requisitos",
    phase: 1,
    icon: ClipboardList,
    requires: [],
    mission: "Extrae los requisitos del pliego y del reglamento y comprueba que cada uno tiene dueño y estado.",
    checks: ["Cada requisito tiene código y texto", "No quedan requisitos sin estado", "Las referencias ITC-BT están citadas"],
    prompt: "Revisa la matriz de requisitos del expediente y señala los que no tienen evidencia.",
  },
  {
    id: "regulations",
    name: "Normativa",
    agent: "Agente de normativa",
    phase: 1,
    icon: BookOpen,
    requires: [],
    mission: "Decide qué ITC del REBT aplican según el uso del edificio y las cita con edición, apartado y página.",
    checks: ["Cada ITC aplicable tiene cita", "Se distingue obligación de recomendación", "La edición de la fuente está indicada"],
    prompt: "Lista las ITC aplicables al expediente con su cita.",
  },
  {
    id: "electrical-design",
    name: "Diseño eléctrico",
    agent: "Agente de diseño",
    phase: 2,
    icon: PencilRuler,
    requires: ["requirements-engineer", "regulations"],
    mission: "Define la estructura de cuadros y circuitos y propone la protección de cada circuito a partir de su intensidad de empleo.",
    checks: ["Todo circuito cuelga de un cuadro", "Ib ≤ In en cada circuito", "Diferenciales previstos según ITC-BT-24"],
    prompt: "Propón las protecciones de los circuitos que no la tienen.",
  },
  {
    id: "electrical-calculation",
    name: "Cálculo eléctrico",
    agent: "Agente de cálculo",
    phase: 2,
    icon: Calculator,
    requires: ["electrical-design"],
    mission: "Estima intensidades y caídas de tensión, propone secciones y prepara la entrada y el resultado del conector Caneco (mock).",
    checks: ["Potencia y longitud informadas en todos los circuitos", "ΔU dentro del límite de la ITC-BT-19", "XML de Caneco generado"],
    prompt: "Comprueba la coherencia de potencias e intensidades estimadas por circuito.",
  },
  {
    id: "cad-unifilar",
    name: "CAD unifilar",
    agent: "Agente CAD",
    phase: 2,
    icon: Network,
    requires: ["electrical-calculation"],
    mission: "Compone el esquema unifilar desde la acometida hasta cada circuito y revisa que todo cuadro tenga salida.",
    checks: ["Todos los circuitos cuelgan de un cuadro", "Los cuadros tienen tensión y esquema de tierra", "El unifilar coincide con el cálculo"],
    prompt: "Revisa el unifilar del CGBT y lista circuitos sin cuadro o cuadros sin circuitos.",
  },
  {
    id: "equipment",
    name: "Equipos",
    agent: "Agente de equipos",
    phase: 2,
    icon: Package,
    requires: ["electrical-calculation"],
    mission: "Deriva la aparamenta del cálculo (automáticos, diferenciales, envolventes) y la contrasta con el listado de equipos.",
    checks: ["Cada protección calculada tiene equipo", "Hay diferenciales de 30 mA donde toca", "Fabricante y modelo seleccionados"],
    prompt: "Lista la aparamenta necesaria y la que falta en el listado.",
  },
  {
    id: "measurement-engineer",
    name: "Mediciones",
    agent: "Agente de mediciones",
    phase: 3,
    icon: Ruler,
    requires: ["cad-unifilar", "equipment"],
    mission: "Mide longitudes de línea y cuenta la aparamenta a partir del unifilar validado.",
    checks: ["Cada circuito tiene longitud", "La aparamenta tiene fabricante y modelo", "Las unidades son coherentes"],
    prompt: "Mide las longitudes de línea y la aparamenta del expediente.",
  },
  {
    id: "budget-engineer",
    name: "Presupuesto",
    agent: "Agente de presupuesto",
    phase: 3,
    icon: Wallet,
    requires: ["measurement-engineer"],
    mission: "Valora las partidas con las mediciones verificadas y agrupa el importe por capítulo.",
    checks: ["Cada partida tiene unidad, cantidad y precio", "El total cuadra con la suma de capítulos", "No hay partidas sin medición"],
    prompt: "Revisa las partidas del presupuesto frente a las mediciones verificadas.",
  },
  {
    id: "documentation",
    name: "Documentación",
    agent: "Agente de documentación",
    phase: 4,
    icon: FileStack,
    requires: ["cad-unifilar", "budget-engineer"],
    mission: "Reúne unifilar, memoria y presupuesto en los entregables y revisa su revisión y su estado.",
    checks: ["Existen unifilar, memoria y medición", "Los entregables están en la misma revisión", "Los documentos subidos están procesados"],
    prompt: "Comprueba que los entregables del expediente están completos y en la misma revisión.",
  },
  {
    id: "technical-qa",
    name: "QA técnico",
    agent: "Agente de QA",
    phase: 5,
    icon: ShieldCheck,
    requires: ["documentation"],
    mission: "Cruza el expediente completo y busca incoherencias entre cálculo, planos, presupuesto y requisitos.",
    checks: ["No quedan incidencias altas abiertas", "Los requisitos aprobados tienen evidencia", "El unifilar y la memoria coinciden"],
    prompt: "Revisa la coherencia entre el unifilar del CGBT y la memoria técnica.",
  },
  {
    id: "revision-impact",
    name: "Impacto de revisión",
    agent: "Agente de impacto",
    phase: 5,
    icon: GitCompareArrows,
    requires: ["documentation"],
    mission: "Analiza cada cambio de revisión y dice qué documentos, mediciones y partidas quedan afectados.",
    checks: ["Cada cambio tiene revisión de origen y destino", "El impacto está calculado por el servidor", "Los entregables afectados están señalados"],
    prompt: "Evalúa el impacto del último cambio de revisión sobre entregables y presupuesto.",
  },
  {
    id: "chief-engineer",
    name: "Ingeniero jefe",
    agent: "Agente ingeniero jefe",
    phase: 6,
    icon: Crown,
    requires: ["technical-qa", "revision-impact"],
    mission: "Consolida el trabajo de todos los departamentos y prepara el dictamen final para la persona responsable.",
    checks: ["Todos los departamentos están verificados", "Las incidencias abiertas están asumidas", "El expediente está listo para firma humana"],
    prompt: "Consolida el estado del expediente y resume lo que falta para darlo por válido.",
  },
];

export const BY_ID = Object.fromEntries(DEPARTMENTS.map((item) => [item.id, item])) as Record<DepartmentId, Department>;

export function isDepartment(value: string): value is DepartmentId {
  return value in BY_ID;
}

export type PartId = "memoria" | "normativa" | "calculos" | "alumbrado" | "planos" | "presupuesto" | "revision";

export type Part = {
  id: PartId;
  name: string;
  icon: typeof Network;
  agents: DepartmentId[];
  about: string;
};

export const PARTS: Part[] = [
  {
    id: "memoria",
    name: "Memoria",
    icon: FileStack,
    agents: ["requirements-engineer", "documentation"],
    about: "Titular, objeto, emplazamiento y descripción del local. El estudio de seguridad y salud y el pliego figuran en los expedientes de referencia y aquí no se redactan.",
  },
  {
    id: "normativa",
    name: "Normativa",
    icon: BookOpen,
    agents: ["regulations"],
    about: "ITC que el agente ha citado para pública concurrencia. Citar una ITC no declara que la instalación cumpla el REBT.",
  },
  {
    id: "calculos",
    name: "Cálculos",
    icon: Calculator,
    agents: ["electrical-design", "electrical-calculation", "equipment"],
    about: "Cuadro, circuitos, secciones y protecciones. La sección sigue siendo una propuesta hasta que una persona la acepta. El informe de Caneco es mock.",
  },
  {
    id: "alumbrado",
    name: "Alumbrado",
    icon: Lightbulb,
    agents: ["electrical-calculation"],
    about: "Circuitos de alumbrado y de emergencia, y si el encargo dijo que ya estaban definidos. No hay estudio lumínico ni VEEI: no se inventan luminarias.",
  },
  {
    id: "planos",
    name: "Planos",
    icon: Network,
    agents: ["cad-unifilar"],
    about: "Unifilar generado desde el cuadro y los circuitos. Los planos de planta de los expedientes de referencia no se dibujan.",
  },
  {
    id: "presupuesto",
    name: "Presupuesto",
    icon: Wallet,
    agents: ["measurement-engineer", "budget-engineer"],
    about: "Mediciones y partidas salidas del unifilar y de la aparamenta. El BC3 y la exportación a Menfis son mock.",
  },
  {
    id: "revision",
    name: "Revisión",
    icon: ShieldCheck,
    agents: ["technical-qa", "revision-impact", "chief-engineer"],
    about: "Lo que no cuadra, lo que ha cambiado y el dictamen. El proyecto queda válido cuando una persona ha verificado a los especialistas, no cuando el agente lo dice.",
  },
];

export const PART_BY_ID = Object.fromEntries(PARTS.map((item) => [item.id, item])) as Record<PartId, Part>;

export function isPart(value: string): value is PartId {
  return value in PART_BY_ID;
}

export function partOf(agentId: DepartmentId): PartId {
  return PARTS.find((item) => item.agents.includes(agentId))?.id ?? "revision";
}

export type WorkSignal = "idle" | "working" | "waiting" | "ready" | "fault";

export const WORK_VIEW: Record<WorkSignal, { text: string; tone: "slate" | "amber" | "green" | "red" | "blue" }> = {
  idle: { text: "Sin empezar", tone: "slate" },
  working: { text: "Trabajando", tone: "blue" },
  waiting: { text: "Pendiente de aprobación", tone: "amber" },
  ready: { text: "En orden", tone: "green" },
  fault: { text: "Con fallos", tone: "red" },
};

export function workSignal(
  statuses: Record<DepartmentId, StatusKey>,
  part: Part,
  running: ReadonlySet<string>,
  openCount = 0,
): WorkSignal {
  if (part.agents.some((id) => running.has(id))) {
    return "working";
  }
  const values = part.agents.map((id) => statuses[id]);
  if (values.some((item) => item === "rejected")) {
    return "fault";
  }
  if (openCount > 0) {
    return "waiting";
  }
  if (values.every((item) => item === "approved")) {
    return "ready";
  }
  if (values.every((item) => item === "none")) {
    return "idle";
  }
  return "waiting";
}

export function runningAgents(rows: { status: string; plan: string[]; tasks: { status: string; agent_id: string }[] }[]): Set<string> {
  const ids = new Set<string>();
  for (const item of rows) {
    if (item.status !== "queued" && item.status !== "running") {
      continue;
    }
    const active = item.tasks.filter((task) => task.status === "queued" || task.status === "running");
    const source = active.length > 0 ? active.map((task) => task.agent_id) : item.plan;
    for (const id of source) {
      ids.add(id);
    }
  }
  return ids;
}

export function signalKey(signal: WorkSignal): StatusKey {
  if (signal === "working") {
    return "outdated";
  }
  if (signal === "waiting") {
    return "pending";
  }
  if (signal === "ready") {
    return "approved";
  }
  if (signal === "fault") {
    return "rejected";
  }
  return "none";
}

export function partStatus(statuses: Record<DepartmentId, StatusKey>, part: Part): StatusKey {
  const values = part.agents.map((id) => statuses[id]);
  if (values.every((item) => item === "approved")) {
    return "approved";
  }
  if (values.some((item) => item === "rejected")) {
    return "rejected";
  }
  if (values.some((item) => item === "outdated")) {
    return "outdated";
  }
  if (values.some((item) => item === "pending") || values.some((item) => item === "approved")) {
    return "pending";
  }
  return "none";
}

export type StatusKey = "none" | "pending" | "approved" | "rejected" | "outdated";

export const STATUS_VIEW: Record<StatusKey, { text: string; tone: "slate" | "amber" | "green" | "red" | "blue" }> = {
  none: { text: "Sin ejecutar", tone: "slate" },
  pending: { text: "Por verificar", tone: "amber" },
  approved: { text: "Verificado", tone: "green" },
  rejected: { text: "Rechazado", tone: "red" },
  outdated: { text: "Repetir", tone: "blue" },
};

export function statusMap(rows: Validation[], projectId: string): Record<DepartmentId, StatusKey> {
  const map = Object.fromEntries(DEPARTMENTS.map((item) => [item.id, "none"])) as Record<DepartmentId, StatusKey>;
  for (const row of rows) {
    if (row.project_id === projectId && isDepartment(row.agent_id)) {
      map[row.agent_id] = row.status as StatusKey;
    }
  }
  return map;
}

export function blockers(id: DepartmentId, statuses: Record<DepartmentId, StatusKey>): DepartmentId[] {
  return BY_ID[id].requires.filter((item) => statuses[item] !== "approved");
}

export function verifiedCount(statuses: Record<DepartmentId, StatusKey>): number {
  return DEPARTMENTS.filter((item) => statuses[item.id] === "approved").length;
}