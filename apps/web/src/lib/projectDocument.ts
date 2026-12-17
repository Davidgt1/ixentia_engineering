import type { Artifact, Pem, Premises, Proposal } from "./api";
import type { PartId } from "./departments";

const PART_TITLE: Record<PartId, string> = {
  memoria: "Memoria",
  normativa: "Normativa",
  calculos: "Cálculos",
  alumbrado: "Alumbrado",
  planos: "Planos",
  presupuesto: "Presupuesto",
  revision: "Revisión",
};

const PART_ORDER: PartId[] = ["memoria", "normativa", "calculos", "alumbrado", "planos", "presupuesto", "revision"];

export function lightingText(value: string): boolean {
  return /alumbrado|iluminaci|luminaria|emergencia/i.test(value);
}

export function lightingCircuitTags(pem: { circuits: { tag: string; description: string }[] } | undefined): Set<string> {
  if (!pem) {
    return new Set();
  }
  return new Set(pem.circuits.filter((item) => lightingText(item.description)).map((item) => item.tag));
}

function cell(value: unknown, limit = 160): string {
  return String(value ?? "")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, limit);
}

function measure(value: number | null | undefined, unit: string): string {
  return value == null ? "pendiente" : `${value} ${unit}`;
}

export function projectDocument(pem: Pem, proposals: Proposal[], artifacts: Artifact[]): string {
  const project = pem.project;
  const lines = [
    `# ${cell(project.name, 200) || "Proyecto"}`,
    "",
    "Documento vivo del expediente. Cada parte enseña solo lo suyo.",
    "",
    `- Código: ${cell(project.code, 40) || "sin código"}`,
    `- Uso del edificio: ${cell(project.building_use, 80) || "sin definir"}`,
    `- Tipo: ${cell(project.project_type, 80) || "sin definir"}`,
    `- Revisión: ${cell(project.revision, 20) || "sin revisión"}`,
    `- Versión del modelo: ${project.pem_version ?? 1}`,
    "",
    ...PART_ORDER.flatMap((part) => partLines(part, pem, proposals, artifacts)),
  ];
  return lines.join("\n");
}

export function partDocument(part: PartId, pem: Pem, proposals: Proposal[], artifacts: Artifact[]): string {
  const project = pem.project;
  return [
    `# ${cell(project.name, 200) || "Proyecto"} · ${PART_TITLE[part]}`,
    "",
    `Parte de ${PART_TITLE[part]}. El resto del expediente no se muestra aquí.`,
    "",
    ...partLines(part, pem, proposals, artifacts),
  ].join("\n");
}

function partLines(part: PartId, pem: Pem, proposals: Proposal[], artifacts: Artifact[]): string[] {
  if (part === "memoria") {
    return premisesLines(pem.premises);
  }
  if (part === "normativa") {
    return normativaLines(pem);
  }
  if (part === "calculos") {
    return circuitLines(pem, (description) => !lightingText(description), "Cálculos");
  }
  if (part === "alumbrado") {
    return lightingLines(pem);
  }
  if (part === "planos") {
    return drawingLines(pem, artifacts);
  }
  if (part === "presupuesto") {
    return budgetLines(pem, artifacts);
  }
  return reviewLines(proposals);
}

function normativaLines(pem: Pem): string[] {
  const use = pem.premises?.building_use || pem.project.building_use || "";
  const known = ["bar", "restaurante", "cafeteria", "hosteleria", "comercio", "oficinas", "publica concurrencia"].includes(use);
  const lines = [
    "## Normativa",
    "",
    "ITC a evaluar en pública concurrencia. Citarlas no declara que la instalación cumpla el REBT.",
    "",
    `- Uso declarado: ${cell(use, 80) || "sin definir"}`,
  ];
  if (known) {
    lines.push("- ITC citadas por los expedientes de esta familia: ITC-BT-10, 15, 17, 18, 19, 21, 24 y 28.");
    if (use === "bar" || use === "restaurante" || use === "cafeteria" || use === "hosteleria") {
      lines.push("- En restauración hay que evaluar además, según el local, ITC-BT-22 y 23. No se dan por aplicadas.");
    }
  } else {
    lines.push("- Sin uso de pública concurrencia, esta parte no copia citas de otra familia.");
  }
  return [...lines, ""];
}

function circuitLines(pem: Pem, keep: (description: string) => boolean, title: string): string[] {
  const lines = [`## ${title}`, ""];
  if (pem.boards.length === 0) {
    lines.push("Sin cuadros.", "");
    return lines;
  }
  for (const board of pem.boards) {
    const circuits = pem.circuits.filter((item) => item.board_id === board.id && keep(item.description));
    if (circuits.length === 0) {
      continue;
    }
    lines.push(`### ${cell(board.tag, 20)} · ${cell(board.name, 120)}`);
    lines.push(`- ${board.voltage_v} V · ${board.phases} fases · tierra ${cell(board.earthing_system, 8) || "sin definir"}`);
    for (const circuit of circuits) {
      lines.push(
        `- \`${cell(circuit.tag, 20)}\` ${cell(circuit.description, 160)}: ${circuit.power_w} W, ${circuit.length_m} m, sección ${measure(circuit.section_mm2, "mm²")}, protección ${measure(circuit.protection_a, "A")}`,
      );
    }
    lines.push("");
  }
  if (lines.length === 2) {
    lines.push("Sin circuitos de esta parte.", "");
  }
  return lines;
}

function lightingLines(pem: Pem): string[] {
  const lines = circuitLines(pem, lightingText, "Alumbrado y emergencias");
  lines.push(
    `- Iluminación aportada por arquitectura: ${flag(pem.premises?.lighting)}. Emergencias definidas: ${flag(pem.premises?.emergency)}.`,
  );
  lines.push("No hay estudio lumínico ni VEEI. No se inventan luminarias.", "");
  return lines;
}

function drawingLines(pem: Pem, artifacts: Artifact[]): string[] {
  const files = artifacts.filter((item) => /\.(dxf|dwg)$/i.test(item.name));
  const lines = ["## Planos", "", "Unifilar del cuadro y los circuitos. Los planos de planta no se generan.", ""];
  if (files.length === 0) {
    lines.push("Todavía no hay unifilar generado.", "");
  } else {
    for (const item of files) {
      lines.push(`- \`${cell(item.name, 80)}\` · ${cell(item.connector_mode, 20)}`);
    }
    lines.push("");
  }
  for (const circuit of pem.circuits) {
    const board = pem.boards.find((item) => item.id === circuit.board_id);
    lines.push(`- \`${cell(circuit.tag, 20)}\` ${cell(circuit.description, 80)} ← ${cell(board?.tag, 20) || "sin cuadro"}`);
  }
  lines.push("");
  return lines;
}

function budgetLines(pem: Pem, artifacts: Artifact[]): string[] {
  const files = artifacts.filter((item) => /\.(bc3|csv|xml)$/i.test(item.name));
  const lines = ["## Presupuesto", "", "Mediciones y partidas generadas. Los ficheros de fabricante siguen en mock.", ""];
  if (files.length === 0) {
    lines.push("Todavía no hay mediciones ni presupuesto.", "");
  } else {
    for (const item of files) {
      lines.push(`- \`${cell(item.name, 80)}\` · ${cell(item.connector_mode, 20)}`);
    }
    lines.push("");
  }
  if (pem.equipment.length > 0) {
    lines.push("### Aparamenta", "");
    for (const item of pem.equipment) {
      lines.push(`- \`${cell(item.tag, 20)}\` ${cell(item.asset_type, 40)} · ${cell(item.manufacturer, 60)} ${cell(item.model, 60)}`.trim());
    }
    lines.push("");
  }
  return lines;
}

function reviewLines(proposals: Proposal[]): string[] {
  const open = proposals.filter((item) => item.status === "proposed");
  const lines = [
    "## Revisión",
    "",
    "Cambios que esperan a una persona. El dictamen no declara el expediente válido.",
    "",
  ];
  if (open.length === 0) {
    lines.push("No hay propuestas abiertas.", "");
    return lines;
  }
  for (const item of open) {
    const before = Object.values(item.before)[0];
    const after = Object.values(item.after)[0];
    lines.push(
      `- \`${cell(item.target_label, 40)}\` ${cell(item.field, 40)}: ${before ?? "pendiente"} → ${after} (${cell(item.reason, 180)})`,
    );
  }
  lines.push("");
  return lines;
}

function flag(value: string | undefined): string {
  if (value === "si") {
    return "sí";
  }
  if (value === "no") {
    return "no";
  }
  return "sin definir";
}

function premisesLines(premises: Premises | undefined): string[] {
  const data = premises;
  const procedure = data?.procedure === "legalizacion" ? "legalización" : data?.procedure === "ejecucion" ? "ejecución" : "sin definir";
  const use = data?.use_note ? `${data.building_use} · ${data.use_note}` : data?.building_use || "sin definir";
  const supply =
    data?.voltage_v && data.phases && data.earthing
      ? `${data.voltage_v} V ${data.phases === 1 ? "monofásico" : "trifásico"}, tierra ${data.earthing}`
      : "sin definir";
  const lines = [
    "## Premisas",
    "",
    "Datos del encargo. No declaran que la instalación cumpla el REBT.",
    "",
    `- Objeto: ${cell(data?.intent, 400) || "sin definir"}`,
    `- Trámite: ${procedure}`,
    `- Uso: ${cell(use, 80)}`,
    `- Titular: ${cell(data?.holder, 200) || "sin definir"}`,
    `- Ingeniero que firma: ${cell(data?.author, 200) || "sin definir"}`,
    `- Referencia catastral: ${cell(data?.cadastral_ref, 30) || "sin definir"}`,
    `- Emplazamiento: ${cell(data?.place, 120) || "sin definir"}`,
    `- Suministro: ${supply}`,
    `- Superficie útil: ${data?.area_m2 ? `${data.area_m2} m²` : "sin definir"}`,
    `- Coeficiente de simultaneidad indicado: ${data?.simultaneity ?? "sin definir"}`,
    `- Iluminación aportada: ${flag(data?.lighting)}`,
    `- Alumbrado de emergencia definido: ${flag(data?.emergency)}`,
    `- Planos de planta: ${flag(data?.plans)}`,
  ];
  if (data?.building_use === "comercio" || data?.building_use === "oficinas") {
    lines.push(`- Atención al público: ${data.public_area_m2 ? `${data.public_area_m2} m²` : "sin definir"}`);
  }
  if (data?.loads?.length) {
    const installed = data.loads.reduce((sum, item) => sum + item.power_w, 0);
    lines.push(`- Potencia instalada: ${(installed / 1000).toFixed(2)} kW, suma de los receptores indicados`);
    lines.push("- Receptores:");
    for (const item of data.loads) {
      lines.push(`  - ${cell(item.name, 80)}: ${item.power_w} W, ${item.length_m} m, ${item.phases} fases`);
    }
  }
  if (data?.pending?.length) {
    lines.push("", "Pendiente de contestar:", "");
    for (const item of data.pending) {
      lines.push(`- ${cell(item, 200)}`);
    }
  }
  return lines;
}
