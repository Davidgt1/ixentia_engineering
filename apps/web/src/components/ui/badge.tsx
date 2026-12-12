import { cva, type VariantProps } from "class-variance-authority";
import { HTMLAttributes } from "react";
import { cn } from "../../lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1.5 whitespace-nowrap rounded-md px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide",
  {
    variants: {
      tone: {
        blue: "bg-electric/15 text-electric",
        cyan: "bg-ai/15 text-ai",
        green: "bg-ok/15 text-ok",
        amber: "bg-risk/15 text-risk",
        red: "bg-fault/15 text-fault",
        slate: "bg-mist/15 text-mist",
      },
    },
    defaultVariants: { tone: "slate" },
  },
);

type BadgeProps = HTMLAttributes<HTMLSpanElement> & VariantProps<typeof badgeVariants> & { pulse?: boolean };

export function Badge({ className, tone, pulse = false, children, ...props }: BadgeProps) {
  return (
    <span className={cn(badgeVariants({ tone }), className)} {...props}>
      {pulse ? <span className="h-1.5 w-1.5 animate-pulse-dot rounded-full bg-current" /> : null}
      {children}
    </span>
  );
}
