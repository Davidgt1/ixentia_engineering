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
import { StatusDot } from "../components/ValidationChain";
import { Badge } from "../components/ui/badge";
import { Card, CardHeader } from "../components/ui/card";
import { Progress } from "../components/ui/progress";
import {
  BY_ID,
  DEPARTMENTS,
  isDepartment,
  PHASES,
  STATUS_VIEW,
  statusMap,
  verifiedCount,
  type DepartmentId,
  type StatusKey,
} from "../lib/departments";
import { useProjects, useRuns, useValidations } from "../lib/queries";
import { cn } from "../lib/utils";
import { ProjectSelect } from "./Department";

type AgentData = { id: DepartmentId; status: StatusKey };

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
  const department = BY_ID[data.id];
  const Icon = department.icon;
  return (
    <div className={cn("w-48 cursor-pointer rounded-xl border bg-panel px-3 py-2.5", BORDER[data.status])}>
      <Handle type="target" position={Position.Left} className="!bg-ai" />
      <div className="flex items-center gap-2">
        <Icon className="h-4 w-4 text-ai" />
        <p className="text-sm font-medium text-white">{department.name}</p>
      </div>
      <p className="mt-1 flex items-center gap-1.5 text-[11px] text-mist">
        <StatusDot status={data.status} />
        {STATUS_VIEW[data.status].text}
      </p>
      <Handle type="source" position={Position.Right} className="!bg-ai" />
    </div>
  );
}

const nodeTypes = { agent: AgentNode };

export function AgentsPage({
  projectId,
  onProject,
  onDepartment,
}: {
  projectId: string;
  onProject: (id: string) => void;
  onDepartment: (id: DepartmentId, projectId?: string) => void;
}) {
  const projects = useProjects();
  const validations = useValidations();
  const runs = useRuns();
  const rows = useMemo(() => validations.data ?? [], [validations.data]);
  const statuses = useMemo(() => statusMap(rows, projectId), [rows, projectId]);
  const list = projects.data ?? [];
  const validProjects = list.filter((project) => verifiedCount(statusMap(rows, project.id)) === DEPARTMENTS.length);
  const pending = rows.filter((item) => item.status === "pending").length;
  const rejected = rows.filter((item) => item.status === "rejected").length;

  const { nodes, edges } = useMemo(() => {
    const items: Node[] = [];
    const links: Edge[] = [];
    const phases = Object.keys(PHASES).map(Number);
    phases.forEach((phase) => {
      const group = DEPARTMENTS.filter((item) => item.phase === phase);
      group.forEach((item, index) => {
        items.push({
          id: item.id,
          type: "agent",
          position: { x: (phase - 1) * 250, y: 120 + (index - (group.length - 1) / 2) * 110 },
          data: { id: item.id, status: statuses[item.id] },
          draggable: false,
        });
        item.requires.forEach((source) => {
          const color = EDGE[statuses[source]];
          links.push({
            id: `${source}-${item.id}`,
            source,
            target: item.id,
            type: "smoothstep",
            animated: statuses[source] === "approved",
            style: { stroke: color, strokeWidth: 1.6 },
            markerEnd: { type: MarkerType.ArrowClosed, color },
          });
        });
      });
    });
    return { nodes: items, edges: links };
  }, [statuses]);

  const history = (runs.data ?? []).filter((run) => run.project_id === projectId);
  const done = verifiedCount(statuses);

  return (
    <section className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow">Supervisión de agentes</p>
          <h1 className="mt-1 text-3xl font-semibold text-white">AI Agents Workspace</h1>
          <div className="mt-2 flex flex-wrap gap-2">
            <Badge tone="green">
              {validProjects.length}/{list.length} proyectos validados
            </Badge>
            <Badge tone="amber">{pending} por verificar</Badge>
            <Badge tone="red">{rejected} rechazados</Badge>
          </div>
        </div>
        <ProjectSelect projects={list} value={projectId} onChange={onProject} />
      </div>

      <Card className="overflow-hidden">
        <CardHeader
          title="Jerarquía de validación"
          subtitle="Cada departamento necesita los anteriores verificados. Pulsa un agente para abrir su departamento."
          action={
            <Badge tone={done === DEPARTMENTS.length ? "green" : "amber"}>
              {done}/{DEPARTMENTS.length} verificados
            </Badge>
          }
        />
        <div className="mt-3 h-[380px] border-t border-edge bg-night">
          <ReactFlow
            key={projectId}
            style={{ background: "transparent" }}
            nodes={nodes}
            edges={edges}
            nodeTypes={nodeTypes}
            fitView
            fitViewOptions={{ padding: 0.12 }}
            colorMode="dark"
            nodesConnectable={false}
            onNodeClick={(_event, node) => {
              if (isDepartment(node.id)) {
                onDepartment(node.id);
              }
            }}
          >
            <Background variant={BackgroundVariant.Dots} gap={22} color="#1C3756" />
          </ReactFlow>
        </div>
      </Card>

      <Card className="overflow-hidden">
        <CardHeader title="Estado por proyecto y agente" subtitle="Verificación humana del último trabajo de cada agente" />
        <div className="mt-3 overflow-x-auto">
          <table className="data-table">
            <thead>
              <tr>
                <th>Proyecto</th>
                {DEPARTMENTS.map((item) => (
                  <th key={item.id} className="whitespace-nowrap">
                    {item.name}
                  </th>
                ))}
                <th className="text-right">Validación</th>
              </tr>
            </thead>
            <tbody>
              {list.map((project) => {
                const row = statusMap(rows, project.id);
                const count = verifiedCount(row);
                return (
                  <tr key={project.id}>
                    <td className="whitespace-nowrap">
                      <span className="mr-2 font-mono text-electric">{project.code}</span>
                    </td>
                    {DEPARTMENTS.map((item) => (
                      <td key={item.id}>
                        <button
                          type="button"
                          className="flex items-center gap-1.5 whitespace-nowrap text-xs text-slate-200 hover:text-white"
                          onClick={() => onDepartment(item.id, project.id)}
                        >
                          <StatusDot status={row[item.id]} />
                          {STATUS_VIEW[row[item.id]].text}
                        </button>
                      </td>
                    ))}
                    <td className="min-w-40">
                      <div className="flex items-center justify-end gap-2">
                        <Progress value={(count / DEPARTMENTS.length) * 100} tone={count === DEPARTMENTS.length ? "green" : "amber"} />
                        <span className="font-mono text-xs text-white">
                          {count}/{DEPARTMENTS.length}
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
            const name = isDepartment(run.agent_id) ? BY_ID[run.agent_id].name : run.agent_id;
            return (
              <li key={run.id} className="py-3">
                <div className="flex items-center justify-between gap-3">
                  <span className="text-sm font-medium text-white">{name}</span>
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
