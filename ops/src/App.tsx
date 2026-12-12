import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom"

import { OpsShell } from "@/shared/components/OpsShell"
import { QueuePage } from "@/features/queue/QueuePage"
import { OpsClaimDetailPage } from "@/features/review/OpsClaimDetailPage"

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<OpsShell />}>
          <Route index element={<QueuePage />} />
          <Route path="claims/:claimId" element={<OpsClaimDetailPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}

