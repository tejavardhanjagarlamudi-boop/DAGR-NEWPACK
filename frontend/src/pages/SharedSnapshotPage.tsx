import { useQuery } from '@tanstack/react-query'
import { useParams } from 'react-router-dom'
import { BarChart3, Lock } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { DashboardSkeleton } from '@/components/Skeletons'
import { ForecastTab } from '@/components/results/ForecastTab'
import { api } from '@/lib/api'
import { formatDateTime, formatNumber } from '@/lib/format'

export function SharedSnapshotPage() {
  const { token } = useParams<{ token: string }>()

  const { data, isLoading, error } = useQuery({
    queryKey: ['shared-snapshot', token],
    queryFn: () => api.getSharedSnapshot(token!),
    enabled: Boolean(token),
  })

  if (isLoading) {
    return (
      <div className="max-w-6xl mx-auto p-6">
        <DashboardSkeleton />
      </div>
    )
  }

  if (error || !data) {
    return (
      <div className="max-w-lg mx-auto mt-16 p-6">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Lock className="size-5 text-destructive" /> Share Link Unavailable
            </CardTitle>
            <CardDescription>
              This shared snapshot link has expired or does not exist.
            </CardDescription>
          </CardHeader>
        </Card>
      </div>
    )
  }

  const kpis = data.results.kpis ?? {}

  return (
    <div className="min-h-screen bg-background text-foreground py-8 px-4">
      <div className="max-w-6xl mx-auto space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b pb-4">
          <div className="flex items-center gap-3">
            <div className="size-10 rounded-xl bg-blue-600 text-white flex items-center justify-center">
              <BarChart3 className="size-5" />
            </div>
            <div>
              <h1 className="text-xl font-bold">{data.dataset_name} — Shared Analytics Snapshot</h1>
              <p className="text-xs text-muted-foreground">
                Run {data.run_id.slice(0, 8)} · Planner: {data.planner_used} · Completed{' '}
                {formatDateTime(data.completed_at)}
              </p>
            </div>
          </div>
          <Badge variant="secondary">Read-Only Snapshot</Badge>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Total Observed Revenue</CardDescription>
              <CardTitle className="text-2xl">{formatNumber(kpis.total_revenue, 0)}</CardTitle>
            </CardHeader>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Total Observed Profit</CardDescription>
              <CardTitle className="text-2xl">{formatNumber(kpis.total_profit, 0)}</CardTitle>
            </CardHeader>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Best Model Forecast Total</CardDescription>
              <CardTitle className="text-2xl">{formatNumber(data.results.forecast?.forecast_total, 0)}</CardTitle>
            </CardHeader>
          </Card>
        </div>

        <ForecastTab results={data.results} />

        {(data.results.recommendations?.length ?? 0) > 0 && (
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Prescriptive Recommendations</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-xs">
              {data.results.recommendations!.map((r, i) => (
                <div key={i} className="rounded-lg border p-3">
                  <strong>{r.title}</strong> ({r.metric_cited}): {r.detail}
                </div>
              ))}
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  )
}
