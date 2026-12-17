import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { ApiError, api, type Proposal } from "../lib/api";
import { BY_ID, DEPARTMENTS, type DepartmentId } from "../lib/departments";
import { lightingText } from "../lib/projectDocument";
import { useMe, useValidations } from "../lib/queries";
import { Button } from "./ui/button";

const REVIEWERS = new Set(["admin", "reviewer"]);

const LIGHT_AGENTS = new Set(["electrical-calculation", "electrical-design"]);

export function isLightingProposal(item: Proposal, lightTags: ReadonlySet<string>): boolean {
  return lightTags.has(item.target_label) || lightingText(`${item.target_label} ${item.reason}`);
}

export function proposalsFor(
  part: string,
  agents: string[],
  proposals: Proposal[],
  lightTags: ReadonlySet<string> = new Set(),
): Proposal[] {
  if (part === "alumbrado") {
    return proposals.filter(
      (item) => item.status === "proposed" && LIGHT_AGENTS.has(item.agent_id) && isLightingProposal(item, lightTags),
    );
  }
  const open = proposals.filter((item) => item.status === "proposed" && agents.includes(item.agent_id));
  if (part === "calculos") {
    return open.filter((item) => !isLightingProposal(item, lightTags));
  }
  return open;
}

export function AcceptWork({
  projectId,
  part,
  agents,
  proposals,
  lightTags = new Set<string>(),
  multiple = false,
}: {
  projectId: string;
  part: string;
  agents: string[];
  proposals: Proposal[];
  lightTags?: ReadonlySet<string>;
  multiple?: boolean;
}) {
  const client = useQueryClient();
  const me = useMe();
  const validations = useValidations();
  const agentKey = agents.join("|");
  const [picked, setPicked] = useState<string[]>(agents);
  useEffect(() => {
    setPicked(agentKey.split("|").filter(Boolean));
  }, [agentKey]);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const canReview = REVIEWERS.has(me.data?.role ?? "");
  const chosen = multiple ? picked.filter((id) => agents.includes(id)) : agents;
  const open = multiple
    ? proposals.filter((item) => item.status === "proposed" && chosen.includes(item.agent_id))
    : proposalsFor(part, chosen, proposals, lightTags);
  const pending = (validations.data ?? []).filter(
    (item) => item.project_id === projectId && item.status === "pending" && chosen.includes(item.agent_id) && part !== "alumbrado",
  );
  const ready = open.length + pending.length > 0;

  const toggle = (id: string) => {
    setPicked((current) => (current.includes(id) ? current.filter((item) => item !== id) : [...current, id]));
  };

  const accept = async () => {
    setBusy(true);
    setNote("");
    try {
      for (const item of open) {
        await api(`/api/v1/agents/proposals/${item.id}/decision`, {
          method: "POST",
          body: JSON.stringify({ decision: "accept", comment: "" }),
        });
      }
      const order = DEPARTMENTS.map((item) => item.id).filter((id) => pending.some((row) => row.agent_id === id));
      for (const agentId of order) {
        await api(`/api/v1/agents/validations/${projectId}/${agentId}/review`, {
          method: "POST",
          body: JSON.stringify({ decision: "approved", comment: "" }),
        });
      }
      setNote(open.length > 0 ? "Trabajo aceptado." : "Parte verificada.");
    } catch (caught) {
      const status = caught instanceof ApiError ? caught.status : 0;
      if (status === 403) {
        setNote("No tienes permiso para aceptar el trabajo.");
      } else if (status === 409) {
        setNote("La jerarquía anterior todavía no está verificada.");
      } else {
        setNote("No se ha podido aceptar el trabajo.");
      }
    } finally {
      setBusy(false);
      await Promise.all(
        ["proposals", "validations", "pem", "circuits"].map((key) => client.invalidateQueries({ queryKey: [key] })),
      );
    }
  };

  return (
    <div className="border-b border-edge px-4 py-2">
      {multiple ? (
        <div className="mb-2 flex flex-wrap gap-2">
          {agents.map((id) => (
            <label key={id} className="flex items-center gap-1.5 text-xs text-slate-300">
              <input type="checkbox" checked={picked.includes(id)} onChange={() => toggle(id)} />
              {BY_ID[id as DepartmentId]?.name ?? id}
            </label>
          ))}
        </div>
      ) : null}
      <div className="flex flex-wrap items-center gap-3">
        <Button type="button" disabled={busy || !canReview || !ready || chosen.length === 0} onClick={() => void accept()}>
          {multiple ? "Aceptar el trabajo seleccionado" : "Aceptar el trabajo de esta parte"}
        </Button>
        {note ? <p className="text-xs text-mist">{note}</p> : null}
        {!canReview ? <p className="text-xs text-mist">Solo un administrador o un revisor puede aceptar.</p> : null}
      </div>
    </div>
  );
}
