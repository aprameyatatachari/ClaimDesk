import { useEffect } from "react"
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom"

import { AppShell } from "@/shared/components/AppShell"
import { SessionProvider } from "@/features/session/SessionProvider"
import { SessionGate } from "@/features/session/SessionGate"
import { LookupPage } from "@/features/session/LookupPage"
import { ClaimsListPage } from "@/features/tracker/ClaimsListPage"
import { ClaimDetailPage } from "@/features/tracker/ClaimDetailPage"
import { ClaimStatusPage } from "@/features/tracker/ClaimStatusPage"
import { FileClaimPage } from "@/features/filing/FileClaimPage"

function ScrollToTop() {
  const { pathname } = useLocation()
  useEffect(() => {
    window.scrollTo({ top: 0 })
  }, [pathname])
  return null
}

export default function App() {
  return (
    <SessionProvider>
      <BrowserRouter>
        <ScrollToTop />
        <Routes>
          <Route element={<AppShell />}>
            <Route index element={<LookupPage />} />
            <Route
              path="claims"
              element={
                <SessionGate>
                  <ClaimsListPage />
                </SessionGate>
              }
            />
            <Route
              path="claims/new"
              element={
                <SessionGate>
                  <FileClaimPage />
                </SessionGate>
              }
            />
            <Route
              path="claims/:claimId"
              element={
                <SessionGate>
                  <ClaimDetailPage />
                </SessionGate>
              }
            />
            <Route path="track/:claimId" element={<ClaimStatusPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </SessionProvider>
  )
}
