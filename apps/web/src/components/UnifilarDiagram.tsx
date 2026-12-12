import "@xyflow/react/dist/style.css";
import {
  Background,
  BackgroundVariant,
  Controls,
  Handle,
  MarkerType,
  Position,
  ReactFlow,
  type Edge,
  type Node,
  type NodeProps,
} from "@xyflow/react";
import { useMemo } from "react";
import type { Board, Circuit } from "../lib/api";
import { kilowatts } from "../lib/format";

type SupplyData = { label: string; detail: string };
type BoardData = { board: Board; load: number };
type CircuitData = { circuit: Circuit };

function SupplyNode({ data }: NodeProps<Node<SupplyData>>) {
  return (
    <div className="w-52 rounded-lg border border-risk/60 bg-[#1F1A0F] px-3 py-2 text-center">
      <p className="text-[10px] font-semibold uppercase tracking-wider text-risk">{data.label}</p>
      <p className="mt-0.5 font-mono text-xs text-slate-200">{data.detail}</p>
      <Handle type="source" position={Position.Bottom} className="!bg-risk" />
    </div>
  );
}

function BoardNode({ data }: NodeProps<Node<BoardData>>) {
  return (
    <div className="w-60 rounded-lg border border-electric bg-panel px-3 py-2.5 shadow-glow">
      <Handle type="target" position={Position.Top} className="!bg-electric" />
      <div className="flex items-center justify-between">
        <span className="font-mono text-sm font-semibold text-electric">{data.board.tag}</span>
        <span className="font-mono text-[10px] text-mist">
          {data.board.voltage_v} V · {data.board.phases}F · {data.board.earthing_system}
        </span>
      </div>
      <p className="mt-1 truncate text-xs text-slate-200">{data.board.name}</p>
      <div className="mt-2 h-1 rounded-full bg-gradient-to-r from-electric via-ai to-electric" />
      <p className="mt-1.5 text-right font-mono text-[10px] text-ai">{kilowatts(data.load)}</p>
      <Handle type="source" position={Position.Bottom} className="!bg-electric" />
    </div>
  );
}

function CircuitNode({ data }: NodeProps<Node<CircuitData>>) {
  const three = data.circuit.phases === 3;
  return (
    <div className={`w-40 rounded-md border bg-deep px-2.5 py-2 ${three ? "border-ok/70" : "border-ai/60"}`}>
      <Handle type="target" position={Position.Top} className={three ? "!bg-ok" : "!bg-ai"} />
      <div className="flex items-center justify-between">
        <span className={`font-mono text-xs font-semibold ${three ? "text-ok" : "text-ai"}`}>{data.circuit.tag}</span>
        <span className="font-mono text-[10px] text-mist">{data.circuit.phases}F</span>
      </div>
      <p className="mt-1 line-clamp-2 text-[11px] leading-4 text-slate-200">{data.circuit.description}</p>
      <p className="mt-1.5 font-mono text-[10px] text-mist">
        {kilowatts(data.circuit.power_w)} · {data.circuit.length_m} m
      </p>
    </div>
  );
}

const nodeTypes = { supply: SupplyNode, board: BoardNode, circuit: CircuitNode };

const CIRCUIT_W = 180;

export function UnifilarDiagram({
  boards,
  circuits,
  height = 520,
  onSelect,
}: {
  boards: Board[];
  circuits: Circuit[];
  height?: number;
  onSelect?: (circuit: Circuit | null) => void;
}) {
  const { nodes, edges } = useMemo(() => {
    const nodeList: Node[] = [];
    const edgeList: Edge[] = [];
    const widths = boards.map((board) => Math.max(1, circuits.filter((c) => c.board_id === board.id).length) * CIRCUIT_W);
    const total = widths.reduce((sum, w) => sum + w, 0) + Math.max(0, boards.length - 1) * 60;
    nodeList.push({
      id: "supply",
      type: "supply",
      position: { x: total / 2 - 104, y: 0 },
      data: { label: "Acometida · CGP", detail: "400 V · 3F+N · TT" },
      draggable: false,
    });
    let cursor = 0;
    boards.forEach((board, index) => {
      const own = circuits.filter((c) => c.board_id === board.id);
      const width = widths[index] ?? CIRCUIT_W;
      const load = own.reduce((sum, c) => sum + c.power_w, 0);
      nodeList.push({
        id: board.id,
        type: "board",
        position: { x: cursor + width / 2 - 120, y: 130 },
        data: { board, load },
      });
      edgeList.push({
        id: `supply-${board.id}`,
        source: "supply",
        target: board.id,
        type: "smoothstep",
        animated: true,
        style: { stroke: "#FFB547", strokeWidth: 2 },
      });
      own.forEach((circuit, position) => {
        nodeList.push({
          id: circuit.id,
          type: "circuit",
          position: { x: cursor + position * CIRCUIT_W + 10, y: 320 },
          data: { circuit },
        });
        edgeList.push({
          id: `${board.id}-${circuit.id}`,
          source: board.id,
          target: circuit.id,
          type: "smoothstep",
          style: { stroke: circuit.phases === 3 ? "#20D6A0" : "#32D5F5", strokeWidth: 1.5 },
          markerEnd: { type: MarkerType.ArrowClosed, color: circuit.phases === 3 ? "#20D6A0" : "#32D5F5" },
        });
      });
      cursor += width + 60;
    });
    return { nodes: nodeList, edges: edgeList };
  }, [boards, circuits]);

  return (
    <div className="overflow-hidden rounded-xl border border-edge bg-night" style={{ height }}>
      <ReactFlow
        key={nodes.length}
        style={{ background: "transparent" }}
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        fitView
        fitViewOptions={{ padding: 0.15 }}
        minZoom={0.3}
        colorMode="dark"
        nodesConnectable={false}
        onNodeClick={(_event, node) => {
          if (onSelect) {
            onSelect(node.type === "circuit" ? (node.data as CircuitData).circuit : null);
          }
        }}
      >
        <Background variant={BackgroundVariant.Lines} gap={32} color="#0F2238" />
        <Controls showInteractive={false} />
      </ReactFlow>
    </div>
  );
}
