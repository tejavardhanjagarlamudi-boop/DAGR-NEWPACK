import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import * as Tabs from '@radix-ui/react-tabs'
import {
  ArrowLeft,
  Calendar,
  Download,
  Filter,
  RotateCcw,
  Share2,
  TrendingDown,
  TrendingUp,
} from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { DashboardSkeleton } from '@/components/Skeletons'
import { BreakdownsTab } from '@/components/results/BreakdownsTab'
import { ForecastTab } from '@/components/results/ForecastTab'
import { InsightsAndScenarioTab } from '@/components/results/InsightsAndScenarioTab'
import { RiskAndCustomersTab } from '@/components/results/RiskAndCustomersTab'
import { api, type AnalyticsResultsPayload } from '@/lib/api'
import { formatNumber, formatPercent } from '@/lib/format'
import { useAppStore } from '@/store/useAppStore'

export function ResultsDashboardPage() {
  const { id } = useParams<{ id: string }>()
  const runId = id ?? ''
  const addToast = useAppStore((s) => s.addToast)
  const user = useAppStore((s) => s.user)

  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')
  const [product, setProduct] = useState('')
  const [region, setRegion] = useState('')
  const [shareUrl, setShareUrl] = useState<string | null>(null)

  const filters = {
    start_date: startDate || undefined,
    end_date: endDate || undefined,
    product: product || undefined,
    region: region || undefined,
  }

  const { data, isLoading, isFetching } = useQuery({
    queryKey: ['run-results', runId, startDate, endDate, product, region],
    queryFn: () => api.getRunResults(runId, filters),
    enabled: Boolean(runId),
  })

  const shareMut = useMutation({
    mutationFn: () => api.createShareLink(runId),
    onSuccess: (res) => {
      const fullUrl = `${window.location.origin}${res.share_url}`
      setShareUrl(fullUrl)
      navigator.clipboard?.writeText(fullUrl).catch(() => {})
      addToast({
        title: 'Read-only share link created',
        description: 'Copied share URL to clipboard.',
        variant: 'success',
      })
    },
  })

  if (isLoading || !data) {
    return <DashboardSkeleton />
  }

  const results = (data.results ?? {}) as AnalyticsResultsPayload
  const kpis = results.kpis ?? {}
  const filterOpts = (data.filter_options ?? {}) as {
    products?: string[]
    regions?: string[]
    min_date?: string | null
    max_date?: string | null
  }

  const hasFilters = Boolean(startDate || endDate || product || region)
  const mom = kpis.mom_growth_pct

  return (
    <div className="space-y-6">
      {/* Header & Exports */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="space-y-1">
          <Link
            to={`/runs/${runId}`}
            className="inline-flex items-center gap-1.5 text-xs text-muted-foreground hover:text-foreground"
          >
            <ArrowLeft className="size-3.5" /> Back to Run Monitor
          </Link>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">Analytics Results Dashboard</h1>
            <Badge variant="outline" className="font-mono text-xs">
              Run {runId.slice(0, 8)}
            </Badge>
            {isFetching && <Badge variant="secondary">Refreshing filters...</Badge>}
          </div>
          <p className="text-xs text-muted-foreground">
            Observed business performance separated cleanly from rolling-origin out-of-sample forecasts.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <a href={api.getReportUrl(runId, 'pdf')} target="_blank" rel="noreferrer">
            <Button variant="outline" size="sm" className="gap-1.5">
              <Download className="size-3.5" /> PDF
            </Button>
          </a>
          <a href={api.getReportUrl(runId, 'xlsx')} target="_blank" rel="noreferrer">
            <Button variant="outline" size="sm" className="gap-1.5">
              <Download className="size-3.5" /> Excel
            </Button>
          </a>
          <a href={api.getReportUrl(runId, 'html')} target="_blank" rel="noreferrer">
            <Button variant="outline" size="sm" className="gap-1.5">
              <Download className="size-3.5" /> HTML
            </Button>
          </a>
          {user?.role !== 'viewer' && (
            <Button
              type="button"
              variant="brand"
              size="sm"
              className="gap-1.5"
              onClick={() => shareMut.mutate()}
              disabled={shareMut.isPending}
            >
              <Share2 className="size-3.5" /> Share Read-Only
            </Button>
          )}
        </div>
      </div>

      {shareUrl && (
        <div className="rounded-xl border border-blue-500/30 bg-blue-500/5 px-4 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
          <span>
            Public read-only snapshot URL (valid 7 days):{' '}
            <a href={shareUrl} target="_blank" rel="noreferrer" className="font-mono underline text-blue-600">
              {shareUrl}
            </a>
          </span>
        </div>
      )}

      {/* Interactive Filter Bar */}
      <Card>
        <CardContent className="p-4 flex flex-col lg:flex-row lg:items-end gap-3">
          <div className="flex items-center gap-2 text-xs font-semibold text-muted-foreground lg:pb-2 shrink-0">
            <Filter className="size-4 text-blue-600" />
            Live Slice Filters
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 flex-1">
            <div className="space-y-1">
              <label htmlFor="flt-start" className="text-[11px] text-muted-foreground flex items-center gap-1">
                <Calendar className="size-3" /> Start Date
              </label>
              <input
                id="flt-start"
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="w-full rounded-lg border bg-background px-2.5 py-1.5 text-xs"
              />
            </div>
            <div className="space-y-1">
              <label htmlFor="flt-end" className="text-[11px] text-muted-foreground flex items-center gap-1">
                <Calendar className="size-3" /> End Date
              </label>
              <input
                id="flt-end"
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="w-full rounded-lg border bg-background px-2.5 py-1.5 text-xs"
              />
            </div>
            <div className="space-y-1">
              <label htmlFor="flt-prod" className="text-[11px] text-muted-foreground">
                {results.product_column ?? 'Product / Category'}
              </label>
              <select
                id="flt-prod"
                value={product}
                onChange={(e) => setProduct(e.target.value)}
                className="w-full rounded-lg border bg-background px-2.5 py-1.5 text-xs"
              >
                <option value="">All Categories</option>
                {(filterOpts.products ?? []).map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
            </div>
            <div className="space-y-1">
              <label htmlFor="flt-reg" className="text-[11px] text-muted-foreground">
                {results.region_column ?? 'Region / Segment'}
              </label>
              <select
                id="flt-reg"
                value={region}
                onChange={(e) => setRegion(e.target.value)}
                className="w-full rounded-lg border bg-background px-2.5 py-1.5 text-xs"
              >
                <option value="">All Regions</option>
                {(filterOpts.regions ?? []).map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
            </div>
          </div>
          {hasFilters && (
            <Button
              variant="ghost"
              size="sm"
              className="gap-1.5 text-xs shrink-0"
              onClick={() => {
                setStartDate('')
                setEndDate('')
                setProduct('')
                setRegion('')
              }}
            >
              <RotateCcw className="size-3.5" /> Reset
            </Button>
          )}
        </CardContent>
      </Card>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Total Observed Revenue</CardDescription>
            <CardTitle className="text-2xl font-bold">{formatNumber(kpis.total_revenue, 0)}</CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-muted-foreground">
            {formatNumber(kpis.total_records, 0)} clean records · Avg/mo {formatNumber(kpis.avg_monthly_revenue, 0)}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Total Observed Profit</CardDescription>
            <CardTitle className="text-2xl font-bold">
              {kpis.total_profit !== undefined ? formatNumber(kpis.total_profit, 0) : 'N/A'}
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-muted-foreground">
            {kpis.profit_margin_pct !== undefined
              ? `Profit margin: ${Number(kpis.profit_margin_pct).toFixed(1)}%`
              : 'Cost column not mapped'}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Peak Monthly Performance</CardDescription>
            <CardTitle className="text-2xl font-bold">
              {kpis.peak_month ?? '—'}
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-muted-foreground">
            Peak value: {formatNumber(kpis.peak_month_revenue, 0)}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Latest Month-over-Month</CardDescription>
            <CardTitle className="text-2xl font-bold flex items-center gap-2">
              {formatPercent(mom, 1)}
              {typeof mom === 'number' &&
                (mom >= 0 ? (
                  <TrendingUp className="size-5 text-emerald-600" />
                ) : (
                  <TrendingDown className="size-5 text-destructive" />
                ))}
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-muted-foreground">
            Period growth: {formatPercent(results.trends?.yoy_growth_pct, 1)}
          </CardContent>
        </Card>
      </div>

      {/* Tabbed Sub-Views */}
      <Tabs.Root defaultValue="forecast" className="space-y-4">
        <Tabs.List className="inline-flex flex-wrap rounded-xl border bg-muted/60 p-1 gap-1">
          <Tabs.Trigger
            value="forecast"
            className="rounded-lg px-4 py-2 text-xs sm:text-sm font-medium text-muted-foreground hover:text-foreground transition-all data-[state=active]:bg-background data-[state=active]:text-foreground data-[state=active]:shadow-sm"
          >
            Forecast &amp; Models
          </Tabs.Trigger>
          <Tabs.Trigger
            value="breakdowns"
            className="rounded-lg px-4 py-2 text-xs sm:text-sm font-medium text-muted-foreground hover:text-foreground transition-all data-[state=active]:bg-background data-[state=active]:text-foreground data-[state=active]:shadow-sm"
          >
            Breakdowns &amp; Correlations
          </Tabs.Trigger>
          <Tabs.Trigger
            value="risk-customers"
            className="rounded-lg px-4 py-2 text-xs sm:text-sm font-medium text-muted-foreground hover:text-foreground transition-all data-[state=active]:bg-background data-[state=active]:text-foreground data-[state=active]:shadow-sm"
          >
            Risk &amp; Customers
          </Tabs.Trigger>
          <Tabs.Trigger
            value="insights"
            className="rounded-lg px-4 py-2 text-xs sm:text-sm font-medium text-muted-foreground hover:text-foreground transition-all data-[state=active]:bg-background data-[state=active]:text-foreground data-[state=active]:shadow-sm"
          >
            Insights, Q&amp;A &amp; Scenario
          </Tabs.Trigger>
        </Tabs.List>

        <Tabs.Content value="forecast">
          <ForecastTab results={results} />
        </Tabs.Content>

        <Tabs.Content value="breakdowns">
          <BreakdownsTab runId={runId} results={results} chartsConfig={data.charts_config} />
        </Tabs.Content>

        <Tabs.Content value="risk-customers">
          <RiskAndCustomersTab results={results} />
        </Tabs.Content>

        <Tabs.Content value="insights">
          <InsightsAndScenarioTab runId={runId} results={results} />
        </Tabs.Content>
      </Tabs.Root>
    </div>
  )
}
