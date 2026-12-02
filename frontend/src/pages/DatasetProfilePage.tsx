import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { AlertTriangle, ArrowLeft, ArrowRight, CheckCircle2, RotateCcw, Save } from 'lucide-react'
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
  const [saveFeedback, setSaveFeedback] = useState<{ kind: 'success' | 'error'; message: string } | null>(null)

  const savedMapping = dataset?.profile?.column_mapping ?? {}
  const mapping = draftMapping ?? savedMapping
  const hasUnsavedChanges =
    draftMapping !== null && JSON.stringify(draftMapping) !== JSON.stringify(savedMapping)

  const saveMapMut = useMutation({
    mutationFn: () => api.updateColumnMapping(id!, mapping),
    onSuccess: (updatedProfile) => {
      setDraftMapping(null)
      qc.setQueryData(['dataset', id], (old: typeof dataset) =>
        old ? { ...old, quality_score: updatedProfile.quality_score, profile: updatedProfile } : old,
      )
      qc.invalidateQueries({ queryKey: ['dataset', id] })
      setSaveFeedback({ kind: 'success', message: 'Column mapping saved and profile metadata refreshed.' })
      addToast({ title: 'Column mapping updated', variant: 'success' })
    },
    onError: (err) => {
      const msg = err instanceof ApiError ? err.message : 'Unable to save column mapping.'
      setSaveFeedback({ kind: 'error', message: msg })
      addToast({
        title: 'Failed to save mapping',
        description: msg,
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

  // Detect duplicate column selections across distinct roles
  const colToRoles = new Map<string, string[]>()
  for (const [role, col] of Object.entries(mapping)) {
    if (!col) continue
    colToRoles.set(col, [...(colToRoles.get(col) ?? []), role])
  }
  const duplicateBindings = Array.from(colToRoles.entries()).filter(([, roles]) => roles.length > 1)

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
            <Badge variant={dataset.quality_score >= 85 ? 'brand' : 'secondary'}>
              Quality {dataset.quality_score.toFixed(1)} / 100
            </Badge>
          </div>
          <p className="text-xs text-muted-foreground">
            File: {dataset.original_filename} · {formatNumber(dataset.row_count)} rows · {dataset.column_count} columns ·{' '}
            {duplicateRows} duplicate rows · Date span: {dateRange.start ?? 'N/A'} to {dateRange.end ?? 'N/A'}
          </p>
        </div>

        <Button
          type="button"
          variant="brand"
          className="gap-2 shrink-0"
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
            <div className="flex flex-wrap items-center gap-2">
              <CardTitle className="text-lg">Semantic Column Mapping</CardTitle>
              {hasUnsavedChanges && <Badge variant="secondary">Unsaved changes</Badge>}
            </div>
            <CardDescription>
              Verify or override how detected columns map to business analytics roles before running workflows.
            </CardDescription>
          </div>
          {!isViewer && (
            <div className="flex flex-wrap items-center gap-2">
              {hasUnsavedChanges && (
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  className="gap-1.5"
                  onClick={() => {
                    setDraftMapping(null)
                    setSaveFeedback(null)
                  }}
                >
                  <RotateCcw className="size-3.5" /> Reset
                </Button>
              )}
              <Button
                type="button"
                variant="brand"
                size="sm"
                className="gap-1.5"
                onClick={() => saveMapMut.mutate()}
                disabled={saveMapMut.isPending}
              >
                <Save className="size-4" />
                {saveMapMut.isPending ? 'Saving...' : 'Save Mapping'}
              </Button>
            </div>
          )}
        </CardHeader>
        <CardContent className="space-y-4">
          {saveFeedback && (
            <div
              role={saveFeedback.kind === 'error' ? 'alert' : 'status'}
              className={`rounded-xl border px-3.5 py-2.5 flex items-center gap-2 text-xs ${
                saveFeedback.kind === 'error'
                  ? 'border-red-500/40 bg-red-500/10 text-red-700 dark:text-red-300'
                  : 'border-emerald-500/40 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300'
              }`}
            >
              {saveFeedback.kind === 'error' ? (
                <AlertTriangle className="size-4 shrink-0" />
              ) : (
                <CheckCircle2 className="size-4 shrink-0" />
              )}
              <span>{saveFeedback.message}</span>
            </div>
          )}

          {duplicateBindings.length > 0 && (
            <div
              role="status"
              className="rounded-xl border border-amber-500/40 bg-amber-500/10 px-3.5 py-2.5 flex items-center gap-2 text-xs text-amber-800 dark:text-amber-200"
            >
              <AlertTriangle className="size-4 shrink-0" />
              <span>
                Note: Multiple roles share the same column (
                {duplicateBindings.map(([col, roles]) => `${col}: ${roles.join(', ')}`).join('; ')}).
              </span>
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {SEMANTIC_ROLES.map((role) => (
              <div key={role.key} className="rounded-xl border p-3.5 space-y-2 bg-muted/25">
                <div className="flex items-center justify-between gap-2">
                  <label htmlFor={`map-${role.key}`} className="text-xs font-semibold text-foreground">
                    {role.label}
                  </label>
                  {mapping[role.key] && (
                    <CheckCircle2 aria-label="Mapped" className="size-3.5 text-emerald-600 dark:text-emerald-400 shrink-0" />
                  )}
                </div>
                <select
                  id={`map-${role.key}`}
                  disabled={isViewer}
                  value={mapping[role.key] ?? ''}
                  onChange={(e) => {
                    const val = e.target.value
                    setSaveFeedback(null)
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
                  className="w-full rounded-lg border bg-background text-foreground px-2.5 py-1.5 text-xs"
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
                <th scope="col" className="py-2.5 pr-4">Column</th>
                <th scope="col" className="py-2.5 pr-4">Detected Kind</th>
                <th scope="col" className="py-2.5 pr-4">Semantic Role</th>
                <th scope="col" className="py-2.5 pr-4">Missing %</th>
                <th scope="col" className="py-2.5 pr-4">Distinct</th>
                <th scope="col" className="py-2.5">Summary Stats / Top Values</th>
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
                      <Badge variant="brand" className="text-xs">{stats.role}</Badge>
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
