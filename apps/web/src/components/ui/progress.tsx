import { cn } from "../../lib/utils";

const TONES = {
  blue: "bg-electric",
  green: "bg-ok",
  amber: "bg-risk",
  red: "bg-fault",
} as const;

export function Progress({
  value,
  tone = "blue",
  className,
}: {
  value: number;
  tone?: keyof typeof TONES;
  className?: string;
}) {
  const width = Math.max(0, Math.min(100, value));
  return (
    <div className={cn("h-1.5 w-full overflow-hidden rounded-full bg-deep", className)}>
      <div className={cn("h-full rounded-full", TONES[tone])} style={{ width: `${width}%` }} />
    </div>
  );
}
