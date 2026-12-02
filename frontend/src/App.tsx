import { type ReactNode, useEffect } from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { ErrorBoundary } from '@/components/ErrorBoundary'
import { Layout } from '@/components/Layout'
import { Toaster } from '@/components/Toaster'
import { AuthPage } from '@/pages/AuthPage'
import { DashboardHome } from '@/pages/DashboardHome'
import { DatasetProfilePage } from '@/pages/DatasetProfilePage'
import { DatasetsPage } from '@/pages/DatasetsPage'
import { ReportsAndComparePage } from '@/pages/ReportsAndComparePage'
import { ResultsDashboardPage } from '@/pages/ResultsDashboardPage'
import { RunMonitorPage } from '@/pages/RunMonitorPage'
import { SettingsAdminPage } from '@/pages/SettingsAdminPage'
import { SharedSnapshotPage } from '@/pages/SharedSnapshotPage'
import { WorkflowBuilderPage } from '@/pages/WorkflowBuilderPage'
import { useAppStore } from '@/store/useAppStore'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 10_000,
    },
  },
})

function ProtectedShell({ children }: { children: ReactNode }) {
  const accessToken = useAppStore((s) => s.accessToken)
  if (!accessToken) {
    return <Navigate to="/auth" replace />
  }
  return (
    <Layout>
      <ErrorBoundary>{children}</ErrorBoundary>
    </Layout>
  )
}

export function AppRoutes() {
  const theme = useAppStore((s) => s.theme)

  useEffect(() => {
    const root = document.documentElement
    if (theme === 'dark') {
      root.classList.add('dark')
    } else {
      root.classList.remove('dark')
    }
  }, [theme])

  return (
    <Routes>
      <Route path="/auth" element={<AuthPage />} />
      <Route path="/shared/:token" element={<SharedSnapshotPage />} />
      <Route
        path="/"
        element={
          <ProtectedShell>
            <DashboardHome />
          </ProtectedShell>
        }
      />
      <Route
        path="/datasets"
        element={
          <ProtectedShell>
            <DatasetsPage />
          </ProtectedShell>
        }
      />
      <Route
        path="/datasets/:id"
        element={
          <ProtectedShell>
            <DatasetProfilePage />
          </ProtectedShell>
        }
      />
      <Route
        path="/workflows"
        element={
          <ProtectedShell>
            <WorkflowBuilderPage />
          </ProtectedShell>
        }
      />
      <Route
        path="/runs"
        element={
          <ProtectedShell>
            <RunMonitorPage />
          </ProtectedShell>
        }
      />
      <Route
        path="/runs/:id"
        element={
          <ProtectedShell>
            <RunMonitorPage />
          </ProtectedShell>
        }
      />
      <Route
        path="/runs/:id/results"
        element={
          <ProtectedShell>
            <ResultsDashboardPage />
          </ProtectedShell>
        }
      />
      <Route
        path="/reports"
        element={
          <ProtectedShell>
            <ReportsAndComparePage />
          </ProtectedShell>
        }
      />
      <Route
        path="/settings"
        element={
          <ProtectedShell>
            <SettingsAdminPage />
          </ProtectedShell>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AppRoutes />
        <Toaster />
      </BrowserRouter>
    </QueryClientProvider>
  )
}
