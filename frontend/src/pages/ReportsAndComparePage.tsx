import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { ArrowRight, Download, FileSpreadsheet, FileText, GitCompare, Share2 } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { TableSkeleton } from '@/components/Skeletons'
import { api, type AnalyticsResultsPayload } from '@/lib/api'
import { formatDateTime, formatNumber } from '@/lib/format'
import { useAppStore } from '@/store/useAppStore'

export function ReportsAndComparePage() {
  const { user, addToast } = useAppStore()
  const { data: runs = [], isLoading } = useQuery({
    queryKey: ['runs'],
    queryFn: () => api.listRuns(),
  })

  const completed = runs.filter((r) => r.status === 'completed')
  const [selectedRunA, setRunA] = useState('')
  const [selectedRunB, setRunB] = useState('')
  const [shareLinks, setShareLinks] = useState<Record<string, string>>({})

  const runA = selectedRunA || completed[0]?.id || ''
  const runB = selectedRunB || completed[1]?.id || ''

  const { data: resA } = useQuery({
    queryKey: ['run-results-compare', runA],
    queryFn: () => api.getRunResults(runA),
    enabled: Boolean(runA),
  })
  const { data: resB } = useQuery({
    queryKey: ['run-results-compare', runB],
    queryFn: () => api.getRunResults(runB),
    enabled: Boolean(runB) && runB !== runA,
  })

  const shareMut = useMutation({
    mutationFn: (id: string) => api.createShareLink(id),
    onSuccess: (res) => {
      const full = `${window.location.origin}${res.share_url}`
      setShareLinks((prev) => ({ ...prev, [res.run_id]: full }))
      navigator.clipboard?.writeText(full).catch(() => {})
      addToast({ title: 'Share link copied', description: full, variant: 'success' })
    },
  })

  if (isLoading) return <TableSkeleton rows={5} />

  const aPayload = (resA?.results ?? {}) as AnalyticsResultsPayload
  const bPayload = (resB?.results ?? {}) as AnalyticsResultsPayload

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">Reports, Exports &amp; Run Comparison</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Export corporate PDF, Excel (XLSX), and HTML reports or compare completed runs side-by-side.
        </p>
      </div>

      {/* Completed Runs Report Center */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Completed Runs &amp; Exports ({completed.length})</CardTitle>
          <CardDescription>
            Reports embed matching KPIs, rendered Matplotlib charts, model accuracy tables, and recommendations.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {completed.length === 0 ? (
            <p className="text-sm text-muted-foreground py-6 text-center">
              No completed runs available yet. Run a workflow first.
            </p>
          ) : (
            completed.map((run) => (
              <div
                key={run.id}
                className="flex flex-col lg:flex-row lg:items-center justify-between gap-3 rounded-xl border p-4"
              >
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-sm font-semibold">Run {run.id.slice(0, 8)}</span>
                    <Badge variant="outline">Planner: {run.planner_used}</Badge>
                    <Badge variant="secondary">{run.horizon_months}-mo horizon</Badge>
                  </div>
                  <p className="text-xs text-muted-foreground">
                    Completed {formatDateTime(run.completed_at)} · Nodes:{' '}
                    {((run.spec?.nodes as string[] | undefined) ?? []).length}
                  </p>
                  {shareLinks[run.id] && (
                    <p className="text-xs font-mono text-blue-600 break-all">
                      Share URL:{' '}
                      <a href={shareLinks[run.id]} target="_blank" rel="noreferrer" className="underline">
                        {shareLinks[run.id]}
                      </a>
                    </p>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <a href={api.getReportUrl(run.id, 'pdf')} target="_blank" rel="noreferrer">
                    <Button variant="outline" size="sm" className="gap-1.5">
                      <FileText className="size-3.5 text-red-600" /> PDF
                    </Button>
                  </a>
                  <a href={api.getReportUrl(run.id, 'xlsx')} target="_blank" rel="noreferrer">
                    <Button variant="outline" size="sm" className="gap-1.5">
                      <FileSpreadsheet className="size-3.5 text-emerald-600" /> XLSX
                    </Button>
                  </a>
                  <a href={api.getReportUrl(run.id, 'html')} target="_blank" rel="noreferrer">
                    <Button variant="outline" size="sm" className="gap-1.5">
                      <Download className="size-3.5 text-blue-600" /> HTML
                    </Button>
                  </a>
                  {user?.role !== 'viewer' && (
                    <Button
                      variant="outline"
                      size="sm"
                      className="gap-1.5"
                      onClick={() => shareMut.mutate(run.id)}
                    >
                      <Share2 className="size-3.5" /> Share
                    </Button>
                  )}
                  <Link to={`/runs/${run.id}/results`}>
                    <Button size="sm" className="gap-1.5 bg-blue-600 hover:bg-blue-700 text-white">
                      Dashboard <ArrowRight className="size-3.5" />
                    </Button>
                  </Link>
                </div>
              </div>
            ))
          )}
        </CardContent>
      </Card>

      {/* Side-by-side Run Comparison */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg flex items-center gap-2">
            <GitCompare className="size-4 text-indigo-600" /> Side-by-Side Run Comparison
          </CardTitle>
          <CardDescription>Compare KPI totals, growth trends, and forecast accuracy across two runs.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {completed.length < 2 ? (
            <p className="text-sm text-muted-foreground">
              Complete at least two workflow runs to compare them side-by-side.
            </p>
          ) : (
            <>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label htmlFor="cmp-a" className="text-xs font-semibold text-muted-foreground">
                    Baseline Run A
                  </label>
                  <select
                    id="cmp-a"
                    value={runA}
                    onChange={(e) => setRunA(e.target.value)}
                    className="mt-1 w-full rounded-lg border bg-background px-3 py-2 text-sm"
                  >
                    {completed.map((r) => (
                      <option key={r.id} value={r.id}>
                        Run {r.id.slice(0, 8)} ({r.planner_used})
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label htmlFor="cmp-b" className="text-xs font-semibold text-muted-foreground">
                    Comparison Run B
                  </label>
                  <select
                    id="cmp-b"
                    value={runB}
                    onChange={(e) => setRunB(e.target.value)}
                    className="mt-1 w-full rounded-lg border bg-background px-3 py-2 text-sm"
                  >
                    {completed.map((r) => (
                      <option key={r.id} value={r.id}>
                        Run {r.id.slice(0, 8)} ({r.planner_used})
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b text-xs uppercase text-muted-foreground">
                      <th className="py-2 text-left">Metric</th>
                      <th className="py-2 text-right">Run A ({runA.slice(0, 8)})</th>
                      <th className="py-2 text-right">Run B ({runB.slice(0, 8)})</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr className="border-b">
                      <td className="py-2.5 font-medium">Total Observed Revenue</td>
                      <td className="py-2.5 text-right">{formatNumber(aPayload.kpis?.total_revenue, 0)}</td>
                      <td className="py-2.5 text-right">{formatNumber(bPayload.kpis?.total_revenue, 0)}</td>
                    </tr>
                    <tr className="border-b">
                      <td className="py-2.5 font-medium">Profit Margin (%)</td>
                      <td className="py-2.5 text-right">
                        {aPayload.kpis?.profit_margin_pct !== undefined
                          ? `${Number(aPayload.kpis.profit_margin_pct).toFixed(1)}%`
                          : 'N/A'}
                      </td>
                      <td className="py-2.5 text-right">
                        {bPayload.kpis?.profit_margin_pct !== undefined
                          ? `${Number(bPayload.kpis.profit_margin_pct).toFixed(1)}%`
                          : 'N/A'}
                      </td>
                    </tr>
                    <tr className="border-b">
                      <td className="py-2.5 font-medium">Winning Forecast Model</td>
                      <td className="py-2.5 text-right">{aPayload.forecast?.best_model ?? '—'}</td>
                      <td className="py-2.5 text-right">{bPayload.forecast?.best_model ?? '—'}</td>
                    </tr>
                    <tr className="border-b">
                      <td className="py-2.5 font-medium">Projected Horizon Total</td>
                      <td className="py-2.5 text-right">{formatNumber(aPayload.forecast?.forecast_total, 0)}</td>
                      <td className="py-2.5 text-right">{formatNumber(bPayload.forecast?.forecast_total, 0)}</td>
                    </tr>
                    <tr>
                      <td className="py-2.5 font-medium">Anomalies Detected</td>
                      <td className="py-2.5 text-right">{aPayload.risk?.anomaly_count ?? 0}</td>
                      <td className="py-2.5 text-right">{bPayload.risk?.anomaly_count ?? 0}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
