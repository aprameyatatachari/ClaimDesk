import { Badge } from "@/shared/ui/badge"
import { cn } from "@/shared/lib/utils"
import { statusToneClass } from "@/shared/lib/format"

interface StatusBadgeProps {
  status: string
  label: string
  className?: string
}

export function StatusBadge({ status, label, className }: StatusBadgeProps) {
  return (
    <Badge
      variant="outline"
      className={cn("h-6 rounded-full px-2.5 text-[0.72rem] font-medium", statusToneClass(status), className)}
    >
      {label}
    </Badge>
  )
}
