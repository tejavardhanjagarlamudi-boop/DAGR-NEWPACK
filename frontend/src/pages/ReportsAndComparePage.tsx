import { useMemo, useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { ArrowRight, Download, FileSpreadsheet, FileText, GitBranch, GitCompare, Share2 } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { TableSkeleton } from '@/components/Skeletons'
import { api, type AnalyticsResultsPayload } from '@/lib/api'
import { formatDateTime, formatNumber } from '@/lib/format'
import { useAppStore } from '@/store/useAppStore'

function formatDelta(a: number | undefined, b: number | undefined, suffix = ''): string {
  if (a === undefined || b === undefined || Number.isNaN(a) || Number.isNaN(b)) return '—'
  const diff = b - a
  const sign = diff > 0 ? '+' : ''
  return `${sign}${formatNumber(diff, suffix ? 1 : 0)}${suffix}`
}

export function ReportsAndComparePage() {
  const { user, addToast } = useAppStore()
  const { data: runs = [], isLoading } = useQuery({
    queryKey: ['runs'],
    queryFn: () => api.listRuns(),
  })
  const { data: datasets = [] } = useQuery({
    queryKey: ['datasets'],
    queryFn: () => api.listDatasets(),
  })

  const datasetNames = useMemo(
    () => new Map(datasets.map((d) => [d.id, d.name])),
    [datasets],
  )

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

  const runALabel = completed.find((r) => r.id === runA)
    ? `${datasetNames.get(completed.find((r) => r.id === runA)!.dataset_id) ?? 'Run'} (${runA.slice(0, 8)})`
    : 'Run A'
  const runBLabel = completed.find((r) => r.id === runB)
    ? `${datasetNames.get(completed.find((r) => r.id === runB)!.dataset_id) ?? 'Run'} (${runB.slice(0, 8)})`
    : 'Run B'

  const chartComparisonData =
    runA && runB && resA && resB
      ? [
          {
            metric: 'Total Revenue',
            RunA: Number(aPayload.kpis?.total_revenue ?? 0),
            RunB: Number(bPayload.kpis?.total_revenue ?? 0),
          },
          {
            metric: 'Total Profit',
            RunA: Number(aPayload.kpis?.total_profit ?? 0),
            RunB: Number(bPayload.kpis?.total_profit ?? 0),
          },
          {
            metric: 'Forecast Total',
            RunA: Number(aPayload.forecast?.forecast_total ?? 0),
            RunB: Number(bPayload.forecast?.forecast_total ?? 0),
          },
        ]
      : []

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">Reports, Exports &amp; Run Comparison</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Export corporate PDF, Excel (XLSX), and HTML reports or compare completed runs side-by-side.
          </p>
        </div>
        <Link to="/workflows">
          <Button type="button" variant="brand" size="sm" className="gap-1.5">
            <GitBranch className="size-4" />
            New Analysis Run
          </Button>
        </Link>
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
            <div className="rounded-xl border border-dashed p-8 text-center space-y-3">
              <p className="text-sm text-muted-foreground">
                No completed workflow runs found yet. Launch a workflow on any dataset to generate exports and comparisons.
              </p>
              <Link to="/workflows">
                <Button type="button" variant="brand" size="sm" className="gap-1.5">
                  <GitBranch className="size-4" /> Go to Workflow Builder
                </Button>
              </Link>
            </div>
          ) : (
            completed.map((run) => {
              const dsLabel = datasetNames.get(run.dataset_id) ?? `Dataset ${run.dataset_id.slice(0, 8)}`
              return (
                <div
                  key={run.id}
                  className="flex flex-col lg:flex-row lg:items-center justify-between gap-3 rounded-xl border p-4"
                >
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold text-sm">{dsLabel}</span>
                      <Badge variant="outline" className="font-mono text-[10px]">
                        Run {run.id.slice(0, 8)}
                      </Badge>
                      <Badge variant="outline">Planner: {run.planner_used}</Badge>
                      <Badge variant="secondary">{run.horizon_months}-mo horizon</Badge>
                    </div>
                    <p className="text-xs text-muted-foreground">
                      Completed {formatDateTime(run.completed_at)} · Nodes:{' '}
                      {((run.spec?.nodes as string[] | undefined) ?? []).length}
                    </p>
                    {shareLinks[run.id] && (
                      <p className="text-xs font-mono text-blue-600 dark:text-blue-400 break-all">
                        Share URL:{' '}
                        <a href={shareLinks[run.id]} target="_blank" rel="noreferrer" className="underline">
                          {shareLinks[run.id]}
                        </a>
                      </p>
                    )}
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <a href={api.getReportUrl(run.id, 'pdf')} target="_blank" rel="noreferrer">
                      <Button type="button" variant="outline" size="sm" className="gap-1.5">
                        <FileText className="size-3.5 text-red-600" /> PDF
                      </Button>
                    </a>
                    <a href={api.getReportUrl(run.id, 'xlsx')} target="_blank" rel="noreferrer">
                      <Button type="button" variant="outline" size="sm" className="gap-1.5">
                        <FileSpreadsheet className="size-3.5 text-emerald-600" /> XLSX
                      </Button>
                    </a>
                    <a href={api.getReportUrl(run.id, 'html')} target="_blank" rel="noreferrer">
                      <Button type="button" variant="outline" size="sm" className="gap-1.5">
                        <Download className="size-3.5 text-blue-600" /> HTML
                      </Button>
                    </a>
                    {user?.role !== 'viewer' && (
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        className="gap-1.5"
                        onClick={() => shareMut.mutate(run.id)}
                      >
                        <Share2 className="size-3.5" /> Share
                      </Button>
                    )}
                    <Link to={`/runs/${run.id}/results`}>
                      <Button type="button" variant="brand" size="sm" className="gap-1.5">
                        Dashboard <ArrowRight className="size-3.5" />
                      </Button>
                    </Link>
                  </div>
                </div>
              )
            })
          )}
        </CardContent>
      </Card>

      {/* Side-by-side Run Comparison */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg flex items-center gap-2">
            <GitCompare className="size-4 text-indigo-600 dark:text-indigo-400" /> Side-by-Side Run Comparison
          </CardTitle>
          <CardDescription>Compare KPI totals, growth trends, deltas, and forecast accuracy across two runs.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-5">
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
                    className="mt-1 w-full rounded-lg border bg-background text-foreground px-3 py-2 text-sm"
                  >
                    {completed.map((r) => (
                      <option key={r.id} value={r.id}>
                        {datasetNames.get(r.dataset_id) ?? 'Run'} · {r.id.slice(0, 8)} ({r.planner_used})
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
                    className="mt-1 w-full rounded-lg border bg-background text-foreground px-3 py-2 text-sm"
                  >
                    {completed.map((r) => (
                      <option key={r.id} value={r.id}>
                        {datasetNames.get(r.dataset_id) ?? 'Run'} · {r.id.slice(0, 8)} ({r.planner_used})
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              {chartComparisonData.length > 0 && (
                <div className="h-[260px] w-full min-w-0">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartComparisonData}>
                      <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                      <XAxis dataKey="metric" tick={{ fontSize: 12 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip formatter={(val) => formatNumber(Number(val), 0)} />
                      <Legend />
                      <Bar dataKey="RunA" name={runALabel} fill="#2563eb" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="RunB" name={runBLabel} fill="#0d9488" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}

              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b text-xs uppercase text-muted-foreground">
                      <th scope="col" className="py-2 text-left">Metric</th>
                      <th scope="col" className="py-2 text-right">{runALabel}</th>
                      <th scope="col" className="py-2 text-right">{runBLabel}</th>
                      <th scope="col" className="py-2 text-right">Delta (B - A)</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr className="border-b">
                      <td className="py-2.5 font-medium">Total Observed Revenue</td>
                      <td className="py-2.5 text-right">{formatNumber(aPayload.kpis?.total_revenue, 0)}</td>
                      <td className="py-2.5 text-right">{formatNumber(bPayload.kpis?.total_revenue, 0)}</td>
                      <td className="py-2.5 text-right font-mono text-xs">
                        {formatDelta(
                          Number(aPayload.kpis?.total_revenue ?? NaN),
                          Number(bPayload.kpis?.total_revenue ?? NaN),
                        )}
                      </td>
                    </tr>
                    <tr className="border-b">
                      <td className="py-2.5 font-medium">Total Observed Profit</td>
                      <td className="py-2.5 text-right">{formatNumber(aPayload.kpis?.total_profit, 0)}</td>
                      <td className="py-2.5 text-right">{formatNumber(bPayload.kpis?.total_profit, 0)}</td>
                      <td className="py-2.5 text-right font-mono text-xs">
                        {formatDelta(
                          Number(aPayload.kpis?.total_profit ?? NaN),
                          Number(bPayload.kpis?.total_profit ?? NaN),
                        )}
                      </td>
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
                      <td className="py-2.5 text-right font-mono text-xs">
                        {formatDelta(
                          Number(aPayload.kpis?.profit_margin_pct ?? NaN),
                          Number(bPayload.kpis?.profit_margin_pct ?? NaN),
                          '%',
                        )}
                      </td>
                    </tr>
                    <tr className="border-b">
                      <td className="py-2.5 font-medium">Winning Forecast Model</td>
                      <td className="py-2.5 text-right">{aPayload.forecast?.best_model ?? '—'}</td>
                      <td className="py-2.5 text-right">{bPayload.forecast?.best_model ?? '—'}</td>
                      <td className="py-2.5 text-right font-mono text-xs">—</td>
                    </tr>
                    <tr className="border-b">
                      <td className="py-2.5 font-medium">Projected Horizon Total</td>
                      <td className="py-2.5 text-right">{formatNumber(aPayload.forecast?.forecast_total, 0)}</td>
                      <td className="py-2.5 text-right">{formatNumber(bPayload.forecast?.forecast_total, 0)}</td>
                      <td className="py-2.5 text-right font-mono text-xs">
                        {formatDelta(aPayload.forecast?.forecast_total, bPayload.forecast?.forecast_total)}
                      </td>
                    </tr>
                    <tr>
                      <td className="py-2.5 font-medium">Anomalies Detected</td>
                      <td className="py-2.5 text-right">{aPayload.risk?.anomaly_count ?? 0}</td>
                      <td className="py-2.5 text-right">{bPayload.risk?.anomaly_count ?? 0}</td>
                      <td className="py-2.5 text-right font-mono text-xs">
                        {formatDelta(aPayload.risk?.anomaly_count ?? 0, bPayload.risk?.anomaly_count ?? 0)}
                      </td>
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
