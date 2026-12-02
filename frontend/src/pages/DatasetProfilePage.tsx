import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { AlertTriangle, ArrowLeft, ArrowRight, CheckCircle2, Save } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { DashboardSkeleton } from '@/components/Skeletons'
import { api, ApiError } from '@/lib/api'
import { formatNumber } from '@/lib/format'
import { useAppStore } from '@/store/useAppStore'

interface ColumnStatsMeta {
  kind: string
  dtype: string
  role?: string | null
  missing: number
  missing_pct: number
  unique: number
  min?: number | null
  median?: number | null
  max?: number | null
  min_date?: string | null
  max_date?: string | null
  top_values?: Array<{ value: string; count: number }>
}

interface WarningMeta {
  code?: string
  severity?: string
  message: string
}

const SEMANTIC_ROLES = [
  { key: 'date', label: 'Date / Period', desc: 'Time-series aggregation & rolling-origin forecasting' },
  { key: 'revenue', label: 'Revenue / Sales / Income', desc: 'Primary business KPI target series' },
  { key: 'cost', label: 'Cost / Expense / COGS', desc: 'Profit, expense breakdown & scenarios' },
  { key: 'profit', label: 'Profit (Optional)', desc: 'Direct profit override if not Revenue - Cost' },
  { key: 'quantity', label: 'Quantity / Units', desc: 'Volume totals & scatter relationship charts' },
  { key: 'price', label: 'Unit Price', desc: 'Pricing & average order metrics' },
  { key: 'product', label: 'Product / Category', desc: 'Top-contributor categorical dimension' },
  { key: 'region', label: 'Region / Market', desc: 'Regional donut & segment share analysis' },
  { key: 'department', label: 'Department / Segment', desc: 'Secondary categorical slice dimension' },
  { key: 'customer_id', label: 'Customer ID', desc: 'Enables RFM segmentation & cohort retention' },
  { key: 'order_id', label: 'Order ID', desc: 'Distinct order count metrics' },
]

export function DatasetProfilePage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const qc = useQueryClient()
  const { user, addToast, setSelectedDatasetId } = useAppStore()
  const isViewer = user?.role === 'viewer'

  const { data: dataset, isLoading } = useQuery({
    queryKey: ['dataset', id],
    queryFn: () => api.getDataset(id!),
    enabled: Boolean(id),
  })

  const [draftMapping, setDraftMapping] = useState<Record<string, string> | null>(null)
  const mapping = draftMapping ?? dataset?.profile?.column_mapping ?? {}

  const saveMapMut = useMutation({
    mutationFn: () => api.updateColumnMapping(id!, mapping),
    onSuccess: () => {
      setDraftMapping(null)
      qc.invalidateQueries({ queryKey: ['dataset', id] })
      addToast({ title: 'Column mapping updated', variant: 'success' })
    },
    onError: (err) => {
      addToast({
        title: 'Failed to save mapping',
        description: err instanceof ApiError ? err.message : 'Check permissions.',
        variant: 'error',
      })
    },
  })

  if (isLoading || !dataset) {
    return <DashboardSkeleton />
  }

  const profileData = (dataset.profile?.profile ?? {}) as Record<string, unknown>
  const columnsRecord = (profileData.columns as Record<string, ColumnStatsMeta> | undefined) ?? {}
  const columnEntries = Object.entries(columnsRecord)
  const columnNames = columnEntries.map(([colName]) => colName)
  const warnings = (dataset.profile?.warnings as WarningMeta[] | undefined) ?? []
  const duplicateRows = (profileData.duplicates as number | undefined) ?? 0
  const dateRange = (profileData.date_range as { start?: string | null; end?: string | null } | undefined) ?? {}

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="space-y-1">
          <Link to="/datasets" className="inline-flex items-center gap-1.5 text-xs text-muted-foreground hover:text-foreground">
            <ArrowLeft className="size-3.5" /> Back to Datasets
          </Link>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight">{dataset.name}</h1>
            <Badge variant="outline" className="uppercase">{dataset.file_format}</Badge>
            <Badge variant={dataset.quality_score >= 85 ? 'default' : 'secondary'}>
              Quality {dataset.quality_score.toFixed(1)} / 100
            </Badge>
          </div>
          <p className="text-xs text-muted-foreground">
            File: {dataset.original_filename} · {formatNumber(dataset.row_count)} rows · {dataset.column_count} columns ·{' '}
            {duplicateRows} duplicate rows · Date span: {dateRange.start ?? 'N/A'} to {dateRange.end ?? 'N/A'}
          </p>
        </div>

        <Button
          className="gap-2 bg-blue-600 hover:bg-blue-700 text-white shrink-0"
          onClick={() => {
            setSelectedDatasetId(dataset.id)
            navigate(`/workflows?dataset=${dataset.id}`)
          }}
        >
          Open in Workflow Builder
          <ArrowRight className="size-4" />
        </Button>
      </div>

      {/* Warnings Banner */}
      {warnings.length > 0 && (
        <Card className="border-amber-500/40 bg-amber-500/5">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm flex items-center gap-2 text-amber-700 dark:text-amber-300">
              <AlertTriangle className="size-4" /> Data Quality Scan Notes ({warnings.length})
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-1.5 text-xs">
            {warnings.map((w, idx) => (
              <div key={idx} className="flex items-center gap-2">
                <Badge variant="outline" className="uppercase text-[10px]">{w.severity ?? 'info'}</Badge>
                <span>{w.message}</span>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      {/* Semantic Column Role Mapping */}
      <Card>
        <CardHeader className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <CardTitle className="text-lg">Semantic Column Mapping</CardTitle>
            <CardDescription>
              Verify or override how detected columns map to business analytics roles before running workflows.
            </CardDescription>
          </div>
          {!isViewer && (
            <Button
              size="sm"
              className="gap-1.5"
              onClick={() => saveMapMut.mutate()}
              disabled={saveMapMut.isPending}
            >
              <Save className="size-4" />
              {saveMapMut.isPending ? 'Saving...' : 'Save Mapping'}
            </Button>
          )}
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {SEMANTIC_ROLES.map((role) => (
              <div key={role.key} className="rounded-xl border p-3.5 space-y-2 bg-muted/20">
                <div className="flex items-center justify-between gap-2">
                  <label htmlFor={`map-${role.key}`} className="text-xs font-semibold">
                    {role.label}
                  </label>
                  {mapping[role.key] && (
                    <CheckCircle2 className="size-3.5 text-emerald-600 shrink-0" />
                  )}
                </div>
                <select
                  id={`map-${role.key}`}
                  disabled={isViewer}
                  value={mapping[role.key] ?? ''}
                  onChange={(e) => {
                    const val = e.target.value
                    setDraftMapping((prev) => {
                      const next = { ...(prev ?? mapping) }
                      if (!val) {
                        delete next[role.key]
                      } else {
                        next[role.key] = val
                      }
                      return next
                    })
                  }}
                  className="w-full rounded-lg border bg-background px-2.5 py-1.5 text-xs"
                >
                  <option value="">(Unassigned)</option>
                  {columnNames.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
                <p className="text-[11px] text-muted-foreground leading-snug">{role.desc}</p>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Column Inventory Table */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Schema &amp; Metadata Profile</CardTitle>
          <CardDescription>
            Metadata statistics sent to the workflow planner (zero raw dataset rows leave to LLMs).
          </CardDescription>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-left text-xs uppercase tracking-wider text-muted-foreground">
                <th className="py-2.5 pr-4">Column</th>
                <th className="py-2.5 pr-4">Detected Kind</th>
                <th className="py-2.5 pr-4">Semantic Role</th>
                <th className="py-2.5 pr-4">Missing %</th>
                <th className="py-2.5 pr-4">Distinct</th>
                <th className="py-2.5">Summary Stats / Top Values</th>
              </tr>
            </thead>
            <tbody>
              {columnEntries.map(([colName, stats]) => (
                <tr key={colName} className="border-b last:border-0 hover:bg-muted/30">
                  <td className="py-3 pr-4 font-medium">{colName}</td>
                  <td className="py-3 pr-4">
                    <Badge variant="outline" className="text-xs">{stats.kind}</Badge>
                  </td>
                  <td className="py-3 pr-4">
                    {stats.role ? (
                      <Badge className="text-xs bg-blue-600 text-white">{stats.role}</Badge>
                    ) : (
                      <span className="text-xs text-muted-foreground">—</span>
                    )}
                  </td>
                  <td className="py-3 pr-4 font-mono text-xs">{stats.missing_pct.toFixed(1)}%</td>
                  <td className="py-3 pr-4 font-mono text-xs">{formatNumber(stats.unique)}</td>
                  <td className="py-3 text-xs text-muted-foreground">
                    {stats.kind === 'numeric' && stats.min !== undefined && stats.min !== null
                      ? `min ${formatNumber(stats.min, 1)} · median ${formatNumber(stats.median, 1)} · max ${formatNumber(stats.max, 1)}`
                      : stats.kind === 'datetime' && stats.min_date
                        ? `${stats.min_date} → ${stats.max_date ?? 'N/A'}`
                        : Array.isArray(stats.top_values) && stats.top_values.length > 0
                          ? stats.top_values
                              .slice(0, 3)
                              .map((tc) => `${tc.value} (${tc.count})`)
                              .join(', ')
                          : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  )
}
