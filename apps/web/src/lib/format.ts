export function money(value: number): string {
  return new Intl.NumberFormat("es-ES", { style: "currency", currency: "EUR" }).format(value);
}

export function kilowatts(watts: number): string {
  return `${(watts / 1000).toLocaleString("es-ES", { minimumFractionDigits: 1, maximumFractionDigits: 1 })} kW`;
}

const STATUS: Record<string, string> = {
  draft: "Borrador",
  open: "Abierto",
  approved: "Aprobado",
  rejected: "Rechazado",
  OPEN: "Abierta",
  processed: "Procesado",
  failed: "Fallido",
  high: "Alta",
  medium: "Media",
  low: "Baja",
  bt: "Baja tensión",
};

export function label(value: string): string {
  return STATUS[value] ?? value;
}

const AGENTS: Record<string, string> = {
  "chief-engineer": "Ingeniero jefe",
  "requirements-engineer": "Requisitos",
  regulations: "Normativa",
  "electrical-design": "Diseño eléctrico",
  equipment: "Equipos",
  "technical-qa": "QA técnico",
  documentation: "Documentación",
  "measurement-engineer": "Mediciones",
  "budget-engineer": "Presupuesto",
  "cad-unifilar": "CAD unifilar",
  "electrical-calculation": "Cálculo eléctrico",
  "revision-impact": "Impacto de revisión",
};

export function agentName(id: string): string {
  return AGENTS[id] ?? id;
}

const SEVERITY_WEIGHT: Record<string, number> = { high: 45, medium: 25, low: 10 };

export function riskScore(severities: string[]): number {
  return Math.min(100, severities.reduce((sum, item) => sum + (SEVERITY_WEIGHT[item] ?? 0), 0));
}

export function riskLevel(score: number): { text: string; tone: "green" | "amber" | "red" } {
  if (score >= 60) {
    return { text: "Riesgo alto", tone: "red" };
  }
  if (score >= 25) {
    return { text: "Riesgo medio", tone: "amber" };
  }
  return { text: "Riesgo bajo", tone: "green" };
}
