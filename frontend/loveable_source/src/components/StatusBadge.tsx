import { cn } from "@/lib/utils";

interface StatusBadgeProps {
  variant?: "neutral" | "info" | "success" | "warning" | "review";
  children: React.ReactNode;
  className?: string;
  dot?: boolean;
}

const variantStyles: Record<NonNullable<StatusBadgeProps["variant"]>, string> = {
  neutral: "bg-muted text-muted-foreground border-border",
  info: "bg-info-soft text-[hsl(var(--info))] border-[hsl(var(--info)/0.2)]",
  success: "bg-success-soft text-[hsl(var(--success))] border-[hsl(var(--success)/0.2)]",
  warning: "bg-warning-soft text-[hsl(var(--warning))] border-[hsl(var(--warning)/0.25)]",
  review: "bg-accent text-accent-foreground border-[hsl(var(--primary)/0.2)]",
};

const dotStyles: Record<NonNullable<StatusBadgeProps["variant"]>, string> = {
  neutral: "bg-muted-foreground",
  info: "bg-[hsl(var(--info))]",
  success: "bg-[hsl(var(--success))]",
  warning: "bg-[hsl(var(--warning))]",
  review: "bg-primary",
};

export function StatusBadge({
  variant = "neutral",
  children,
  className,
  dot = false,
}: StatusBadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium tracking-wide",
        variantStyles[variant],
        className,
      )}
    >
      {dot && (
        <span className={cn("h-1.5 w-1.5 rounded-full", dotStyles[variant])} />
      )}
      {children}
    </span>
  );
}
