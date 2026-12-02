import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import {
  Activity,
  ArrowRight,
  Database,
  FileBarChart2,
  GitBranch,
  Sparkles,
  TrendingUp,
} from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { DashboardSkeleton } from '@/components/Skeletons'
import { api } from '@/lib/api'
import { formatDateTime, formatNumber } from '@/lib/format'

export function DashboardHome() {
  const { data: datasets = [], isLoading: loadingDatasets } = useQuery({
    queryKey: ['datasets'],
    queryFn: () => api.listDatasets(),
  })
  const { data: runs = [], isLoading: loadingRuns } = useQuery({
    queryKey: ['runs'],
    queryFn: () => api.listRuns(),
  })

  if (loadingDatasets || loadingRuns) {
    return <DashboardSkeleton />
  }

  const completedRuns = runs.filter((r) => r.status === 'completed')
  const latestCompleted = completedRuns[0]
  const avgQuality =
    datasets.length > 0
      ? datasets.reduce((acc, d) => acc + d.quality_score, 0) / datasets.length
      : 0

  return (
    <div className="space-y-8">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">Analytics Workspace</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Upload any CSV, XLSX, or JSON dataset, generate a validated LangGraph pipeline, and monitor forecasts.
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Link to="/datasets">
            <Button variant="outline" className="gap-2">
              <Database className="size-4" />
              Manage Datasets
            </Button>
          </Link>
          <Link to="/workflows">
            <Button className="gap-2 bg-blue-600 hover:bg-blue-700 text-white">
              <Sparkles className="size-4" />
              Plan New Workflow
            </Button>
          </Link>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="flex items-center justify-between">
              <span>Datasets Available</span>
              <Database className="size-4 text-blue-600" />
            </CardDescription>
            <CardTitle className="text-3xl font-bold">{datasets.length}</CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-muted-foreground">
            Average data quality score: {avgQuality.toFixed(1)}/100
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="flex items-center justify-between">
              <span>Workflow Runs</span>
              <Activity className="size-4 text-indigo-600" />
            </CardDescription>
            <CardTitle className="text-3xl font-bold">{runs.length}</CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-muted-foreground">
            {completedRuns.length} completed · {runs.filter((r) => r.status === 'running').length} running
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="flex items-center justify-between">
              <span>Latest Forecast Horizon</span>
              <TrendingUp className="size-4 text-emerald-600" />
            </CardDescription>
            <CardTitle className="text-3xl font-bold">
              {latestCompleted ? `${latestCompleted.horizon_months} mo` : '—'}
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-muted-foreground">
            {latestCompleted ? `Planner: ${latestCompleted.planner_used}` : 'Execute a run to generate forecasts'}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="flex items-center justify-between">
              <span>Approved Graph Nodes</span>
              <GitBranch className="size-4 text-amber-600" />
            </CardDescription>
            <CardTitle className="text-3xl font-bold">13</CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-muted-foreground">
            Strict DAG registry + checkpoint resume
          </CardContent>
        </Card>
      </div>

      {/* Recent Datasets & Runs */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle className="text-lg">Recent Datasets</CardTitle>
              <CardDescription>Profiled schemas ready for LangGraph analytics</CardDescription>
            </div>
            <Link to="/datasets">
              <Button variant="ghost" size="sm" className="gap-1">
                View all <ArrowRight className="size-3.5" />
              </Button>
            </Link>
          </CardHeader>
          <CardContent className="space-y-3">
            {datasets.length === 0 ? (
              <div className="text-center py-8 text-sm text-muted-foreground border rounded-xl border-dashed">
                No datasets uploaded yet. Go to Datasets to upload a CSV, XLSX, or JSON file.
              </div>
            ) : (
              datasets.slice(0, 5).map((ds) => (
                <Link
                  key={ds.id}
                  to={`/datasets/${ds.id}`}
                  className="flex items-center justify-between p-3 rounded-xl border hover:bg-muted/50 transition-colors"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-sm truncate">{ds.name}</span>
                      <Badge variant="outline" className="uppercase text-[10px]">
                        {ds.file_format}
                      </Badge>
                    </div>
                    <p className="text-xs text-muted-foreground mt-0.5">
                      {formatNumber(ds.row_count)} rows · {ds.column_count} cols · Quality {ds.quality_score.toFixed(0)}/100
                    </p>
                  </div>
                  <ArrowRight className="size-4 text-muted-foreground shrink-0" />
                </Link>
              ))
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle className="text-lg">Recent Workflow Runs</CardTitle>
              <CardDescription>Checkpointed execution history and interactive results</CardDescription>
            </div>
            <Link to="/reports">
              <Button variant="ghost" size="sm" className="gap-1">
                Compare <FileBarChart2 className="size-3.5" />
              </Button>
            </Link>
          </CardHeader>
          <CardContent className="space-y-3">
            {runs.length === 0 ? (
              <div className="text-center py-8 text-sm text-muted-foreground border rounded-xl border-dashed">
                No runs yet. Plan a workflow from any dataset to launch your first analysis.
              </div>
            ) : (
              runs.slice(0, 5).map((run) => (
                <Link
                  key={run.id}
                  to={run.status === 'completed' ? `/runs/${run.id}/results` : `/runs/${run.id}`}
                  className="flex items-center justify-between p-3 rounded-xl border hover:bg-muted/50 transition-colors"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-semibold">Run {run.id.slice(0, 8)}</span>
                      <Badge
                        variant={
                          run.status === 'completed'
                            ? 'default'
                            : run.status === 'failed'
                              ? 'destructive'
                              : 'secondary'
                        }
                        className="text-[10px] capitalize"
                      >
                        {run.status}
                      </Badge>
                    </div>
                    <p className="text-xs text-muted-foreground mt-0.5">
                      {(run.spec?.nodes as string[] | undefined)?.length ?? 0} nodes · {formatDateTime(run.created_at)}
                    </p>
                  </div>
                  <ArrowRight className="size-4 text-muted-foreground shrink-0" />
                </Link>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
