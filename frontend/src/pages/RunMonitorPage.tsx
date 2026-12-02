import { useEffect, useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Clock,
  Loader2,
  OctagonX,
  XCircle,
} from 'lucide-react'
import type { NodeEventOut } from '@/client'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { TableSkeleton } from '@/components/Skeletons'
import { api, ApiError } from '@/lib/api'
import { formatDateTime } from '@/lib/format'
import { useAppStore } from '@/store/useAppStore'

export function RunMonitorPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const qc = useQueryClient()
  const { user, selectedRunId, setSelectedRunId, addToast } = useAppStore()
  const isViewer = user?.role === 'viewer'

  const activeRunId = id ?? selectedRunId ?? ''
  const [sseEvents, setSseEvents] = useState<NodeEventOut[]>([])
  const [sseConnected, setSseConnected] = useState(false)

  const { data: runs = [] } = useQuery({
    queryKey: ['runs'],
    queryFn: () => api.listRuns(),
  })

  useEffect(() => {
    if (!id && runs.length > 0 && !selectedRunId) {
      setSelectedRunId(runs[0].id)
      navigate(`/runs/${runs[0].id}`, { replace: true })
    }
  }, [id, runs, selectedRunId, setSelectedRunId, navigate])

  const { data: run, isLoading } = useQuery({
    queryKey: ['run', activeRunId],
    queryFn: () => api.getRun(activeRunId),
    enabled: Boolean(activeRunId),
    refetchInterval: (query) => {
      const st = query.state.data?.status
      return st === 'queued' || st === 'running' ? 1500 : false
    },
  })

  const isActiveRun = run ? run.status === 'queued' || run.status === 'running' : true

  const liveEvents = useMemo(() => {
    const map = new Map<number, NodeEventOut>()
    for (const ev of run?.events ?? []) map.set(ev.id, ev)
    for (const ev of sseEvents) {
      if (ev.run_id === activeRunId) map.set(ev.id, ev)
    }
    return Array.from(map.values()).sort((a, b) => a.id - b.id)
  }, [run?.events, sseEvents, activeRunId])

  useEffect(() => {
    if (!activeRunId || !isActiveRun) return

    const url = api.getSseUrl(activeRunId)
    const es = new EventSource(url)

    es.addEventListener('open', () => setSseConnected(true))

    es.addEventListener('node_event', (evt) => {
      setSseConnected(true)
      try {
        const parsed = JSON.parse((evt as MessageEvent).data) as NodeEventOut
        setSseEvents((prev) => {
          if (prev.some((e) => e.id === parsed.id)) return prev
          return [...prev, parsed]
        })
      } catch {
        // Ignore malformed SSE keepalive frames
      }
    })

    es.addEventListener('done', () => {
      setSseConnected(false)
      qc.invalidateQueries({ queryKey: ['run', activeRunId] })
      qc.invalidateQueries({ queryKey: ['runs'] })
      es.close()
    })

    es.onerror = () => {
      setSseConnected(false)
      es.close()
    }

    return () => {
      es.close()
    }
  }, [activeRunId, isActiveRun, qc])

  const cancelMut = useMutation({
    mutationFn: () => api.cancelRun(activeRunId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['run', activeRunId] })
      addToast({ title: 'Run cancellation signaled', variant: 'info' })
    },
    onError: (err) => {
      addToast({
        title: 'Cancel failed',
        description: err instanceof ApiError ? err.message : 'Unable to cancel run.',
        variant: 'error',
      })
    },
  })

  if (!activeRunId) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>No Workflow Runs Yet</CardTitle>
          <CardDescription>
            Launch a pipeline from the Workflow Builder to watch live SSE execution progress.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Link to="/workflows">
            <Button className="bg-blue-600 text-white hover:bg-blue-700">
              Open Workflow Builder
            </Button>
          </Link>
        </CardContent>
      </Card>
    )
  }

  if (isLoading || !run) {
    return <TableSkeleton rows={6} />
  }

  const plannedNodes = (run.spec?.nodes as string[] | undefined) ?? []
  const completedNodeNames = new Set(
    liveEvents.filter((e) => e.status === 'completed').map((e) => e.node_name),
  )
  const progressPct =
    run.status === 'completed'
      ? 100
      : plannedNodes.length > 0
        ? Math.min(95, Math.round((completedNodeNames.size / plannedNodes.length) * 100))
        : 0

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight">Execution Monitor</h1>
            <Badge
              variant={
                run.status === 'completed'
                  ? 'default'
                  : run.status === 'failed'
                    ? 'destructive'
                    : 'secondary'
              }
              className="uppercase text-xs"
            >
              {run.status}
            </Badge>
            {sseConnected && (
              <Badge variant="outline" className="text-[10px] text-emerald-600 border-emerald-500/40">
                SSE Live
              </Badge>
            )}
          </div>
          <p className="text-xs text-muted-foreground mt-1">
            Run {run.id} · Thread {run.thread_id} · Planner: {run.planner_used} · Horizon: {run.horizon_months} mo
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {runs.length > 1 && (
            <select
              aria-label="Switch active run"
              value={activeRunId}
              onChange={(e) => {
                setSelectedRunId(e.target.value)
                navigate(`/runs/${e.target.value}`)
              }}
              className="rounded-lg border bg-background px-3 py-2 text-xs"
            >
              {runs.map((r) => (
                <option key={r.id} value={r.id}>
                  Run {r.id.slice(0, 8)} ({r.status})
                </option>
              ))}
            </select>
          )}
          {!isViewer && (run.status === 'queued' || run.status === 'running') && (
            <Button
              variant="destructive"
              size="sm"
              className="gap-1.5"
              disabled={cancelMut.isPending}
              onClick={() => cancelMut.mutate()}
            >
              <OctagonX className="size-4" />
              Cancel Run
            </Button>
          )}
          {run.status === 'completed' && (
            <Link to={`/runs/${run.id}/results`}>
              <Button size="sm" className="gap-1.5 bg-emerald-600 hover:bg-emerald-700 text-white">
                View Results Dashboard
                <ArrowRight className="size-4" />
              </Button>
            </Link>
          )}
        </div>
      </div>

      {/* Progress Bar Card */}
      <Card>
        <CardContent className="p-5 space-y-3">
          <div className="flex items-center justify-between text-sm">
            <span className="font-medium flex items-center gap-2">
              {run.status === 'running' || run.status === 'queued' ? (
                <Loader2 className="size-4 animate-spin text-blue-600" />
              ) : run.status === 'completed' ? (
                <CheckCircle2 className="size-4 text-emerald-600" />
              ) : (
                <XCircle className="size-4 text-destructive" />
              )}
              {completedNodeNames.size} of {plannedNodes.length} LangGraph nodes executed
            </span>
            <span className="font-mono text-xs font-semibold">{progressPct}%</span>
          </div>
          <div className="h-2.5 w-full rounded-full bg-muted overflow-hidden">
            <div
              className={`h-full transition-all duration-300 ${
                run.status === 'failed'
                  ? 'bg-destructive'
                  : run.status === 'completed'
                    ? 'bg-emerald-600'
                    : 'bg-blue-600'
              }`}
              style={{ width: `${progressPct}%` }}
            />
          </div>
          {run.error_message && (
            <p className="text-xs text-destructive font-medium">{run.error_message}</p>
          )}
        </CardContent>
      </Card>

      {/* Node Execution Events Log */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg flex items-center gap-2">
            <Activity className="size-4 text-blue-600" /> Node Execution Trace
          </CardTitle>
          <CardDescription>
            Checkpointed state transitions streamed from the LangGraph runner.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {liveEvents.length === 0 ? (
            <p className="text-sm text-muted-foreground py-6 text-center">
              Waiting for worker events...
            </p>
          ) : (
            <div className="space-y-2">
              {liveEvents.map((ev) => (
                <div
                  key={`${ev.id}-${ev.node_name}-${ev.status}`}
                  className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 rounded-xl border p-3 text-sm"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <Badge
                      variant={
                        ev.status === 'completed'
                          ? 'default'
                          : ev.status === 'failed'
                            ? 'destructive'
                            : 'secondary'
                      }
                      className="text-[10px] uppercase shrink-0"
                    >
                      {ev.status}
                    </Badge>
                    <span className="font-mono text-xs font-semibold shrink-0">{ev.node_name}</span>
                    <span className="text-xs text-muted-foreground truncate">{ev.message}</span>
                  </div>
                  <div className="flex items-center gap-3 text-xs text-muted-foreground shrink-0">
                    {ev.duration_ms !== null && ev.duration_ms !== undefined && (
                      <span className="inline-flex items-center gap-1 font-mono">
                        <Clock className="size-3" /> {ev.duration_ms} ms
                      </span>
                    )}
                    <span>{formatDateTime(ev.created_at)}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
