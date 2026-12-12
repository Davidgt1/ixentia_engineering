import { HTMLAttributes, ReactNode } from "react";
import { cn } from "../../lib/utils";

export function Card({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("rounded-xl border border-edge bg-panel shadow-panel", className)} {...props} />;
}

export function CardHeader({
  title,
  subtitle,
  action,
  className,
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("flex items-start justify-between gap-3 px-5 pt-4", className)}>
      <div>
        <h2 className="text-[15px] font-semibold text-white">{title}</h2>
        {subtitle ? <p className="mt-0.5 text-xs text-mist">{subtitle}</p> : null}
      </div>
      {action}
    </div>
  );
}
