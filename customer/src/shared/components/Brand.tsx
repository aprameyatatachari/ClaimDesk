import { ShieldCheck } from "lucide-react"

import { cn } from "@/shared/lib/utils"

interface BrandProps {
  variant?: "default" | "inverse"
  className?: string
}

export function Brand({ variant = "default", className }: BrandProps) {
  return (
    <span className={cn("flex items-center gap-2.5", className)}>
      <span
        className={cn(
          "flex size-8 items-center justify-center rounded-lg",
          variant === "inverse"
            ? "bg-sidebar-primary text-sidebar-primary-foreground"
            : "bg-primary text-primary-foreground",
        )}
      >
        <ShieldCheck aria-hidden="true" className="size-4.5" strokeWidth={2.2} />
      </span>
      <span className="flex flex-col leading-none">
        <span
          className={cn(
            "text-[1.05rem] font-semibold tracking-[-0.02em]",
            variant === "inverse" ? "text-sidebar-foreground" : "text-foreground",
          )}
        >
          ClaimDesk
        </span>
        <span
          className={cn(
            "mt-1 text-[0.65rem] font-medium tracking-[0.14em] uppercase",
            variant === "inverse" ? "text-sidebar-foreground/55" : "text-muted-foreground",
          )}
        >
          SureDrive claims
        </span>
      </span>
    </span>
  )
}
