import { CarFront, CloudRain, ShieldAlert, Sparkles } from "lucide-react"

import type { ClaimType } from "@/shared/api/types"

const icons = {
  accident: CarFront,
  theft: ShieldAlert,
  flood: CloudRain,
  glass: Sparkles,
} as const

export function ClaimTypeIcon({
  claimType,
  className,
}: {
  claimType: ClaimType
  className?: string
}) {
  const Icon = icons[claimType] ?? CarFront
  return <Icon aria-hidden="true" className={className} />
}
