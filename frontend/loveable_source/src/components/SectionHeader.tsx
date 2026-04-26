import { cn } from "@/lib/utils";

interface SectionHeaderProps {
  eyebrow?: string;
  title: string;
  description?: string;
  className?: string;
  trailing?: React.ReactNode;
}

export function SectionHeader({
  eyebrow,
  title,
  description,
  className,
  trailing,
}: SectionHeaderProps) {
  return (
    <div className={cn("flex items-start justify-between gap-4", className)}>
      <div className="min-w-0">
        {eyebrow && <div className="label-eyebrow mb-1.5">{eyebrow}</div>}
        <h3 className="font-display text-[17px] leading-tight text-ink">
          {title}
        </h3>
        {description && (
          <p className="mt-1 text-[13px] text-muted-foreground leading-relaxed">
            {description}
          </p>
        )}
      </div>
      {trailing && <div className="shrink-0">{trailing}</div>}
    </div>
  );
}
