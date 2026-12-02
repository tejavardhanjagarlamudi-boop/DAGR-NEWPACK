import '@xyflow/react/dist/style.css'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { useNavigate, useSearchParams } from 'react-router-dom'
import {
  addEdge,
  Background,
  Controls,
  MarkerType,
  MiniMap,
  ReactFlow,
  useEdgesState,
  useNodesState,
  type Connection,
  type Edge,
  type Node,
} from '@xyflow/react'
import {
  CheckCircle2,
  GitBranch,
  Play,
  Plus,
  ShieldAlert,
  Sparkles,
  Trash2,
} from 'lucide-react'
import type { RegistryNodeOut } from '@/client'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { api, ApiError } from '@/lib/api'
import { useAppStore } from '@/store/useAppStore'

const CATEGORY_COLORS: Record<string, string> = {
  ingestion: '#2563eb',
  descriptive: '#0d9488',
  predictive: '#7c3aed',
  prescriptive: '#d97706',
  customer: '#db2777',
  output: '#059669',
}

function buildGraphElements(
  nodeIds: string[],
  edgesList: string[][],
  catalog: RegistryNodeOut[],
): { nodes: Node[]; edges: Edge[] } {
  const byId = new Map(catalog.map((c) => [c.id, c]))
  const depthMap = new Map<string, number>()
  nodeIds.forEach((id) => depthMap.set(id, 0))

  // Compute DAG topological column levels
  for (let i = 0; i < nodeIds.length; i++) {
    for (const [src, dst] of edgesList) {
      if (depthMap.has(src) && depthMap.has(dst)) {
        const nextDepth = Math.max(depthMap.get(dst) ?? 0, (depthMap.get(src) ?? 0) + 1)
        depthMap.set(dst, nextDepth)
      }
    }
  }

  const colBuckets = new Map<number, string[]>()
  for (const id of nodeIds) {
    const d = depthMap.get(id) ?? 0
    const bucket = colBuckets.get(d) ?? []
    bucket.push(id)
    colBuckets.set(d, bucket)
  }

  const rfNodes: Node[] = nodeIds.map((id) => {
    const col = depthMap.get(id) ?? 0
    const bucket = colBuckets.get(col) ?? [id]
    const row = bucket.indexOf(id)
    const meta = byId.get(id)
    const accent = CATEGORY_COLORS[meta?.category ?? 'descriptive'] ?? '#2563eb'
    return {
      id,
      position: { x: 40 + col * 220, y: 40 + row * 100 },
      data: { label: meta ? `${meta.label} (${id})` : id },
      style: {
        borderRadius: 12,
        border: `2px solid ${accent}`,
        padding: '10px 14px',
        fontSize: 12,
        fontWeight: 600,
        background: 'var(--card)',
        color: 'var(--foreground)',
        minWidth: 165,
        textAlign: 'center',
      },
    }
  })

  const rfEdges: Edge[] = edgesList.map(([source, target]) => ({
    id: `${source}->${target}`,
    source,
    target,
    animated: true,
    markerEnd: { type: MarkerType.ArrowClosed },
    style: { strokeWidth: 2 },
  }))

  return { nodes: rfNodes, edges: rfEdges }
}

export function WorkflowBuilderPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const {
    user,
    selectedDatasetId,
    setSelectedDatasetId,
    setSelectedRunId,
    addToast,
  } = useAppStore()
  const isViewer = user?.role === 'viewer'

  const paramDs = searchParams.get('dataset')
  const [selectedDs, setDatasetId] = useState<string>(paramDs ?? selectedDatasetId ?? '')
  const [nlPrompt, setNlPrompt] = useState(
    'Analyze monthly revenue growth, top categories, anomaly risks, and 6-month forecast',
  )
  const [provider, setProvider] = useState<string>('rule_based')
  const [horizon, setHorizon] = useState<number>(6)
  const [plannerInfo, setPlannerInfo] = useState<{
    plannerUsed: string
    reason: string
    ok: boolean
  } | null>(null)
  const [validationErrors, setValidationErrors] = useState<string[]>([])

  const [nodes, setNodes, onNodesChange] = useNodesState<Node>([])
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([])

  const { data: datasets = [] } = useQuery({
    queryKey: ['datasets'],
    queryFn: () => api.listDatasets(),
  })
  const { data: registry = [] } = useQuery({
    queryKey: ['workflow-registry'],
    queryFn: () => api.getWorkflowRegistry(),
  })

  const datasetId = selectedDs || datasets[0]?.id || ''

  useEffect(() => {
    if (nodes.length === 0 && registry.length > 0) {
      const initial = buildGraphElements(
        ['validate', 'clean', 'monthly_revenue', 'trends', 'forecast', 'charts', 'report'],
        [
          ['validate', 'clean'],
          ['clean', 'monthly_revenue'],
          ['monthly_revenue', 'trends'],
          ['monthly_revenue', 'forecast'],
          ['trends', 'charts'],
          ['forecast', 'charts'],
          ['charts', 'report'],
        ],
        registry,
      )
      setNodes(initial.nodes)
      setEdges(initial.edges)
    }
  }, [nodes.length, registry, setEdges, setNodes])

  const currentSpec = useMemo(() => {
    const nodeIds = nodes.map((n) => n.id)
    const edgePairs = edges.map((e) => [e.source, e.target])
    return { nodes: nodeIds, edges: edgePairs }
  }, [nodes, edges])

  const onConnect = useCallback(
    (connection: Connection) => {
      setEdges((eds) =>
        addEdge(
          {
            ...connection,
            animated: true,
            markerEnd: { type: MarkerType.ArrowClosed },
          },
          eds,
        ),
      )
    },
    [setEdges],
  )

  const planMut = useMutation({
    mutationFn: () =>
      api.planWorkflow(datasetId, {
        nl_prompt: nlPrompt.trim() || undefined,
        provider: provider || undefined,
      }),
    onSuccess: (res) => {
      const specNodes = (res.spec.nodes as string[]) ?? []
      const specEdges = (res.spec.edges as string[][]) ?? []
      const graph = buildGraphElements(specNodes, specEdges, registry)
      setNodes(graph.nodes)
      setEdges(graph.edges)
      setPlannerInfo({
        plannerUsed: res.planner_used,
        reason: res.planner_reason ?? 'Generated workflow graph',
        ok: res.validation_ok,
      })
      setValidationErrors(res.validation_errors ?? [])
      addToast({
        title: `Plan ready (${res.planner_used})`,
        description: `${specNodes.length} validated analytics nodes selected.`,
        variant: 'success',
      })
    },
    onError: (err) => {
      addToast({
        title: 'Planning failed',
        description: err instanceof ApiError ? err.message : 'Unable to generate plan.',
        variant: 'error',
      })
    },
  })

  const validateMut = useMutation({
    mutationFn: () => api.validateWorkflow(currentSpec),
    onSuccess: (res) => {
      const errs = res.errors ?? []
      setValidationErrors(errs)
      addToast({
        title: res.ok ? 'Workflow spec is valid' : 'Validation failed',
        description: res.ok
          ? `Execution order: ${(res.execution_order ?? []).join(' → ')}`
          : (errs[0] ?? 'Invalid workflow specification'),
        variant: res.ok ? 'success' : 'error',
      })
    },
  })

  const runMut = useMutation({
    mutationFn: () =>
      api.startRun({
        dataset_id: datasetId,
        spec: currentSpec,
        horizon,
        planner_used: plannerInfo?.plannerUsed ?? 'custom',
      }),
    onSuccess: (run) => {
      setSelectedRunId(run.id)
      addToast({ title: 'LangGraph workflow launched', variant: 'success' })
      navigate(`/runs/${run.id}`)
    },
    onError: (err) => {
      addToast({
        title: 'Run rejected',
        description: err instanceof ApiError ? err.message : 'Workflow validation failed.',
        variant: 'error',
      })
    },
  })

  const toggleCatalogNode = (catNode: RegistryNodeOut) => {
    const exists = nodes.some((n) => n.id === catNode.id)
    if (exists) {
      setNodes((prev) => prev.filter((n) => n.id !== catNode.id))
      setEdges((prev) =>
        prev.filter((e) => e.source !== catNode.id && e.target !== catNode.id),
      )
      return
    }
    const nextNodeIds = [...nodes.map((n) => n.id), catNode.id]
    const nextEdges = [...edges.map((e) => [e.source, e.target])]
    for (const dep of catNode.depends_on ?? []) {
      if (nextNodeIds.includes(dep) && !nextEdges.some(([s, t]) => s === dep && t === catNode.id)) {
        nextEdges.push([dep, catNode.id])
      }
    }
    const graph = buildGraphElements(nextNodeIds, nextEdges, registry)
    setNodes(graph.nodes)
    setEdges(graph.edges)
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">Workflow Builder</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Plan pipelines from schema metadata with AI fallback protection, edit DAG edges visually, and execute in LangGraph.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            className="gap-1.5"
            onClick={() => validateMut.mutate()}
            disabled={validateMut.isPending}
          >
            <CheckCircle2 className="size-4 text-emerald-600" />
            Validate Spec
          </Button>
          <Button
            type="button"
            variant="brand"
            size="sm"
            className="gap-1.5"
            disabled={isViewer || !datasetId || runMut.isPending || nodes.length === 0}
            onClick={() => runMut.mutate()}
          >
            <Play className="size-4" />
            {runMut.isPending ? 'Launching...' : 'Run Workflow'}
          </Button>
        </div>
      </div>

      {/* Controls & AI Planner Prompt */}
      <Card>
        <CardContent className="p-4 sm:p-5 space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
            <div className="space-y-1">
              <label htmlFor="wf-dataset" className="text-xs font-semibold text-muted-foreground">
                Target Dataset
              </label>
              <select
                id="wf-dataset"
                value={datasetId}
                onChange={(e) => {
                  setDatasetId(e.target.value)
                  setSelectedDatasetId(e.target.value)
                }}
                className="w-full rounded-lg border bg-background px-3 py-2 text-sm"
              >
                <option value="">Select dataset...</option>
                {datasets.map((ds) => (
                  <option key={ds.id} value={ds.id}>
                    {ds.name} ({ds.row_count} rows)
                  </option>
                ))}
              </select>
            </div>

            <div className="space-y-1">
              <label htmlFor="wf-provider" className="text-xs font-semibold text-muted-foreground">
                AI Planner Provider
              </label>
              <select
                id="wf-provider"
                value={provider}
                onChange={(e) => setProvider(e.target.value)}
                className="w-full rounded-lg border bg-background px-3 py-2 text-sm"
              >
                <option value="rule_based">Rule-Based (Metadata Deterministic)</option>
                <option value="gemini">Gemini (with Auto-Fallback)</option>
                <option value="openai">OpenAI (with Auto-Fallback)</option>
                <option value="anthropic">Anthropic (with Auto-Fallback)</option>
                <option value="local">Local Ollama (with Auto-Fallback)</option>
              </select>
            </div>

            <div className="space-y-1">
              <label htmlFor="wf-horizon" className="text-xs font-semibold text-muted-foreground">
                Forecast Horizon: {horizon} months
              </label>
              <input
                id="wf-horizon"
                type="range"
                min={1}
                max={24}
                value={horizon}
                onChange={(e) => setHorizon(Number(e.target.value))}
                className="w-full mt-2 accent-blue-600"
              />
            </div>

            <div className="flex items-end">
              <Button
                className="w-full gap-2"
                variant="secondary"
                disabled={isViewer || !datasetId || planMut.isPending}
                onClick={() => planMut.mutate()}
              >
                <Sparkles className="size-4 text-blue-600" />
                {planMut.isPending ? 'Planning...' : 'Generate AI Plan'}
              </Button>
            </div>
          </div>

          <div className="space-y-1">
            <label htmlFor="wf-prompt" className="text-xs font-semibold text-muted-foreground">
              Natural-Language Analytics Goal (optional)
            </label>
            <textarea
              id="wf-prompt"
              rows={2}
              value={nlPrompt}
              onChange={(e) => setNlPrompt(e.target.value)}
              placeholder="E.g. Segment customers, highlight anomalous months, and forecast revenue for the next 6 months"
              className="w-full rounded-lg border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          {plannerInfo && (
            <div className="flex flex-wrap items-center gap-2 text-xs rounded-xl bg-muted/50 px-3 py-2 border">
              <Badge variant={plannerInfo.plannerUsed === 'llm' ? 'default' : 'secondary'}>
                Planner: {plannerInfo.plannerUsed}
              </Badge>
              <span className="text-muted-foreground">{plannerInfo.reason}</span>
            </div>
          )}

          {validationErrors.length > 0 && (
            <div className="rounded-xl border border-destructive/40 bg-destructive/10 p-3 text-xs text-destructive space-y-1">
              <div className="font-semibold flex items-center gap-1.5">
                <ShieldAlert className="size-4" /> Spec Validation Errors
              </div>
              {validationErrors.map((err, i) => (
                <div key={i}>• {err}</div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Node Catalog + Interactive React Flow Canvas */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <Card className="lg:col-span-4">
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              <GitBranch className="size-4 text-blue-600" /> Approved Node Registry ({registry.length})
            </CardTitle>
            <CardDescription className="text-xs">
              Click any node to add or remove it from the workflow canvas.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 max-h-[500px] overflow-y-auto pr-2">
            {registry.map((item) => {
              const active = nodes.some((n) => n.id === item.id)
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => toggleCatalogNode(item)}
                  className={`w-full text-left rounded-xl border p-2.5 transition-colors ${
                    active
                      ? 'border-blue-500 bg-blue-500/10'
                      : 'hover:bg-muted/50 border-border'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold">{item.label}</span>
                    <div className="flex items-center gap-1.5">
                      <Badge variant="outline" className="text-[10px]">
                        {item.category}
                      </Badge>
                      {active ? (
                        <Trash2 className="size-3.5 text-destructive" />
                      ) : (
                        <Plus className="size-3.5 text-blue-600" />
                      )}
                    </div>
                  </div>
                  <p className="text-[11px] text-muted-foreground mt-1">{item.description}</p>
                </button>
              )
            })}
          </CardContent>
        </Card>

        <Card className="lg:col-span-8 overflow-hidden">
          <div className="h-[560px] w-full bg-muted/15">
            <ReactFlow
              nodes={nodes}
              edges={edges}
              onNodesChange={onNodesChange}
              onEdgesChange={onEdgesChange}
              onConnect={onConnect}
              fitView
            >
              <Background />
              <Controls />
              <MiniMap zoomable pannable />
            </ReactFlow>
          </div>
        </Card>
      </div>
    </div>
  )
}
