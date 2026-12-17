import { PARTS, STATUS_VIEW, type PartId, type StatusKey } from "../lib/departments";
import { cn } from "../lib/utils";

const RING: Record<StatusKey, string> = {
  none: "border-edge",
  pending: "border-risk/70",
  approved: "border-ok/70",
  rejected: "border-fault/70",
  outdated: "border-electric/60",
};

const DOT: Record<StatusKey, string> = {
  none: "bg-mist/50",
  pending: "bg-risk",
  approved: "bg-ok",
  rejected: "bg-fault",
  outdated: "bg-electric",
};

export function StatusDot({ status, pulse = false }: { status: StatusKey; pulse?: boolean }) {
  return <span className={cn("h-2 w-2 shrink-0 rounded-full", DOT[status], pulse && "animate-pulse")} />;
}

export function ValidationChain({
  statuses,
  onOpen,
}: {
  statuses: Record<PartId, StatusKey>;
  onOpen?: (id: PartId) => void;
}) {
  return (
    <div className="grid gap-2 md:grid-cols-2 xl:grid-cols-4">
      {PARTS.map((item) => {
        const status = statuses[item.id];
        const Icon = item.icon;
        return (
          <button
            key={item.id}
            type="button"
            disabled={!onOpen}
            onClick={() => onOpen?.(item.id)}
            className={cn(
              "flex w-full items-center gap-2.5 rounded-lg border bg-deep px-3 py-2.5 text-left transition-colors",
              RING[status],
              onOpen ? "hover:bg-raised" : "cursor-default",
            )}
          >
            <Icon className="h-4 w-4 shrink-0 text-ai" />
            <span className="min-w-0 flex-1">
              <span className="block truncate text-sm text-white">{item.name}</span>
              <span className="flex items-center gap-1.5 text-[11px] text-mist">
                <StatusDot status={status} />
                {STATUS_VIEW[status].text}
              </span>
            </span>
          </button>
        );
      })}
    </div>
  );
}
