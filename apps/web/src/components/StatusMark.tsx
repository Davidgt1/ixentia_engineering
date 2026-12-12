import { label } from "../lib/format";
import { Badge } from "./ui/badge";

type Tone = "blue" | "cyan" | "green" | "amber" | "red" | "slate";

const TONE: Record<string, Tone> = {
  approved: "green",
  processed: "green",
  open: "blue",
  OPEN: "amber",
  draft: "slate",
  high: "red",
  medium: "amber",
  low: "cyan",
  rejected: "red",
  failed: "red",
};

export function StatusMark({ value }: { value: string }) {
  return <Badge tone={TONE[value] ?? "slate"}>{label(value)}</Badge>;
}
