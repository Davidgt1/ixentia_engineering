import "@xyflow/react/dist/style.css";
import {
  Background,
  BackgroundVariant,
  Handle,
  MarkerType,
  Position,
  ReactFlow,
  type Edge,
  type Node,
  type NodeProps,
} from "@xyflow/react";
import { useMemo } from "react";
import { proposalsFor } from "../components/AcceptWork";
import { StatusDot } from "../components/ValidationChain";
import { Badge } from "../components/ui/badge";
import { Card, CardHeader } from "../components/ui/card";
import { Progress } from "../components/ui/progress";
import {
  BY_ID,
  PARTS,
  PART_BY_ID,
  STATUS_VIEW,
  WORK_VIEW,
  isDepartment,
  partOf,
  runningAgents,
  signalKey,
  statusMap,
  workSignal,
  type PartId,
  type StatusKey,
  type WorkSignal,
} from "../lib/departments";
import { lightingCircuitTags } from "../lib/projectDocument";
import { useOrchestrations, usePem, useProjects, useProposals, useRuns, useValidations } from "../lib/queries";
import { cn } from "../lib/utils";
import { ProjectSelect } from "./Department";

type AgentData = { id: PartId; status: StatusKey; signal: WorkSignal };

const BORDER: Record<StatusKey, string> = {
  none: "border-edge",
  pending: "border-risk shadow-[0_0_18px_rgba(255,181,71,0.18)]",
  approved: "border-ok shadow-[0_0_18px_rgba(32,214,160,0.2)]",
  rejected: "border-fault shadow-[0_0_18px_rgba(255,92,112,0.2)]",
  outdated: "border-electric/70",
};

const EDGE: Record<StatusKey, string> = {
  none: "#1C3756",
  pending: "#FFB547",
  approved: "#20D6A0",
  rejected: "#FF5C70",
  outdated: "#00A8FF",
};

function AgentNode({ data }: NodeProps<Node<AgentData>>) {
  const part = PART_BY_ID[data.id];
  const Icon = part.icon;
  return (
    <div className={cn("w-44 rounded-xl border bg-panel px-3 py-2.5", BORDER[data.status])}>
      <Handle type="target" position={Position.Left} className="!bg-ai" />
      <div className="flex items-center gap-2">
        <Icon className="h-4 w-4 text-ai" />
        <p className="text-sm font-medium text-white">{part.name}</p>
      </div>
      <p className="mt-1 flex items-center gap-1.5 text-[11px] text-mist">
        <StatusDot status={signalKey(data.signal)} pulse={data.signal === "working"} />
        {WORK_VIEW[data.signal].text}
      </p>
      <Handle type="source" position={Position.Right} className="!bg-ai" />
    </div>
  );
}

const nodeTypes = { agent: AgentNode };

export function AgentsPage({ projectId, onProject }: { projectId: string; onProject: (id: string) => void }) {
  const projects = useProjects();
  const validations = useValidations();
  const runs = useRuns();
  const orchestrations = useOrchestrations(projectId);
  const pem = usePem(projectId);
  const proposals = useProposals(projectId);
  const rows = useMemo(() => validations.data ?? [], [validations.data]);
  const list = projects.data ?? [];
  const running = runningAgents(orchestrations.data ?? []);
  const selected = useMemo(() => {
    const statuses = statusMap(rows, projectId);
    const tags = lightingCircuitTags(pem.data);
    return Object.fromEntries(
      PARTS.map((part) => [
        part.id,
        workSignal(statuses, part, running, proposalsFor(part.id, part.agents, proposals.data ?? [], tags).length),
      ]),
    ) as Record<PartId, WorkSignal>;
  }, [rows, projectId, running, proposals.data, pem.data]);
  const readyProjects = list.filter((project) => readyCount(partSignals(rows, project.id, project.id === projectId ? selected : null)) === PARTS.length);
  const waiting = list.reduce((sum, project) => sum + countSignal(partSignals(rows, project.id, project.id === projectId ? selected : null), "waiting"), 0);
  const faults = list.reduce((sum, project) => sum + countSignal(partSignals(rows, project.id, project.id === projectId ? selected : null), "fault"), 0);

  const { nodes, edges } = useMemo(() => {
    const items: Node[] = [];
    const links: Edge[] = [];
    PARTS.forEach((part, index) => {
      const signal = selected[part.id];
      items.push({
        id: part.id,
        type: "agent",
        position: { x: index * 210, y: 70 },
        data: { id: part.id, status: signalKey(signal), signal },
        draggable: false,
      });
      if (index > 0) {
        const source = PARTS[index - 1].id;
        const color = EDGE[signalKey(selected[source])];
        links.push({
          id: `${source}-${part.id}`,
          source,
          target: part.id,
          type: "smoothstep",
          animated: selected[source] === "ready",
          style: { stroke: color, strokeWidth: 1.6 },
          markerEnd: { type: MarkerType.ArrowClosed, color },
        });
      }
    });
    return { nodes: items, edges: links };
  }, [selected]);

  const history = (runs.data ?? []).filter((run) => run.project_id === projectId);
  const done = countSignal(selected, "ready");

  return (
    <section className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow">Supervisión de agentes</p>
          <h1 className="mt-1 text-3xl font-semibold text-white">AI Agents Workspace</h1>
          <div className="mt-2 flex flex-wrap gap-2">
            <Badge tone="green">
              {readyProjects.length}/{list.length} proyectos validados
            </Badge>
            <Badge tone="amber">{waiting} por verificar</Badge>
            <Badge tone="red">{faults} con fallos</Badge>
          </div>
        </div>
        <ProjectSelect projects={list} value={projectId} onChange={onProject} />
      </div>

      <Card className="overflow-hidden">
        <CardHeader
          title="Partes del expediente"
          subtitle="Vista global de los siete agentes. Desde aquí no se lanza ni se acepta nada."
          action={<Badge tone={done === PARTS.length ? "green" : "amber"}>{done}/{PARTS.length} en orden</Badge>}
        />
        <div className="mt-3 h-[280px] border-t border-edge bg-night">
          <ReactFlow
            key={projectId}
            style={{ background: "transparent" }}
            nodes={nodes}
            edges={edges}
            nodeTypes={nodeTypes}
            fitView
            fitViewOptions={{ padding: 0.16 }}
            colorMode="dark"
            nodesConnectable={false}
            nodesDraggable={false}
            elementsSelectable={false}
            panOnDrag
            zoomOnScroll
          >
            <Background variant={BackgroundVariant.Dots} gap={22} color="#1C3756" />
          </ReactFlow>
        </div>
      </Card>

      <Card className="overflow-hidden">
        <CardHeader title="Estado por proyecto y agente" subtitle="Cada columna es una parte del expediente" />
        <div className="mt-3 overflow-x-auto">
          <table className="data-table">
            <thead>
              <tr>
                <th>Proyecto</th>
                {PARTS.map((item) => (
                  <th key={item.id} className="whitespace-nowrap">
                    {item.name}
                  </th>
                ))}
                <th className="text-right">Validación</th>
              </tr>
            </thead>
            <tbody>
              {list.map((project) => {
                const signals = partSignals(rows, project.id, project.id === projectId ? selected : null);
                const count = readyCount(signals);
                return (
                  <tr key={project.id}>
                    <td className="whitespace-nowrap">
                      <span className="mr-2 font-mono text-electric">{project.code}</span>
                    </td>
                    {PARTS.map((item) => {
                      const signal = signals[item.id];
                      return (
                        <td key={item.id}>
                          <span className="flex items-center gap-1.5 whitespace-nowrap text-xs text-slate-200">
                            <StatusDot status={signalKey(signal)} pulse={signal === "working"} />
                            {WORK_VIEW[signal].text}
                          </span>
                        </td>
                      );
                    })}
                    <td className="min-w-40">
                      <div className="flex items-center justify-end gap-2">
                        <Progress value={(count / PARTS.length) * 100} tone={count === PARTS.length ? "green" : "amber"} />
                        <span className="font-mono text-xs text-white">
                          {count}/{PARTS.length}
                        </span>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Card>

      <Card>
        <CardHeader title="Historial del proyecto" subtitle={`${history.length} trabajos de agentes`} />
        <ul className="max-h-[420px] divide-y divide-edge/70 overflow-y-auto px-5 py-2">
          {history.map((run) => {
            const validation = rows.find((item) => item.run_id === run.id);
            const status: StatusKey = validation ? (validation.status as StatusKey) : "outdated";
            const part = isDepartment(run.agent_id) ? PART_BY_ID[partOf(run.agent_id)].name : run.agent_id;
            const specialist = isDepartment(run.agent_id) ? BY_ID[run.agent_id].name : "";
            return (
              <li key={run.id} className="py-3">
                <div className="flex items-center justify-between gap-3">
                  <span className="text-sm font-medium text-white">{specialist && specialist !== part ? `${part} · ${specialist}` : part}</span>
                  <span className="flex items-center gap-2">
                    <Badge tone={validation ? STATUS_VIEW[status].tone : "slate"}>
                      {validation ? STATUS_VIEW[status].text : "Sustituido"}
                    </Badge>
                    <span className="text-[11px] text-mist">
                      {run.created_at ? new Date(`${run.created_at}Z`).toLocaleString("es-ES") : ""}
                    </span>
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-300">{run.output.summary}</p>
                {validation?.comment ? <p className="mt-1 text-xs text-mist">Revisión: {validation.comment}</p> : null}
              </li>
            );
          })}
          {history.length === 0 ? (
            <li className="py-6 text-sm text-mist">Ningún agente ha trabajado todavía en este proyecto.</li>
          ) : null}
        </ul>
      </Card>
    </section>
  );
}

function partSignals(
  rows: Parameters<typeof statusMap>[0],
  projectId: string,
  selected: Record<PartId, WorkSignal> | null,
): Record<PartId, WorkSignal> {
  if (selected && projectId) {
    return selected;
  }
  const statuses = statusMap(rows, projectId);
  return Object.fromEntries(PARTS.map((part) => [part.id, workSignal(statuses, part, new Set())])) as Record<PartId, WorkSignal>;
}

function readyCount(signals: Record<PartId, WorkSignal>): number {
  return countSignal(signals, "ready");
}

function countSignal(signals: Record<PartId, WorkSignal>, signal: WorkSignal): number {
  return PARTS.filter((part) => signals[part.id] === signal).length;
}
