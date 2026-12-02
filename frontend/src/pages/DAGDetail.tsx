import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  executePredefinedDagDagsDagIdExecutePost,
  listPredefinedDagsDagsGet,
} from '../client'
import type {
  DagExecutionResponse,
  PredefinedDagInfo,
  ExecutionStatus,
} from '../client'
import { Button } from '../components/ui/button'
import { ArrowLeft, Play, Loader2, CheckCircle2, XCircle, AlertCircle } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent, CardDescription, CardFooter } from '../components/ui/card'
import { Badge } from '../components/ui/badge'

export default function DAGDetail() {
  const { dagId } = useParams<{ dagId: string }>()
  const navigate = useNavigate()
  const [dagInfo, setDagInfo] = useState<PredefinedDagInfo | null>(null)
  const [executionResult, setExecutionResult] = useState<DagExecutionResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [executing, setExecuting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (dagId) {
      loadDAGInfo()
    }
  }, [dagId])

  const loadDAGInfo = async () => {
    if (!dagId) return

    try {
      setLoading(true)
      setError(null)
      const response = await listPredefinedDagsDagsGet({})
      if (response.data) {
        const dag = response.data.find((d) => d.dag_id === dagId)
        if (dag) {
          setDagInfo(dag)
        } else {
          setError(`DAG with ID "${dagId}" not found`)
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load DAG info')
    } finally {
      setLoading(false)
    }
  }

  const handleExecute = async () => {
    if (!dagId) return

    try {
      setExecuting(true)
      setError(null)
      setExecutionResult(null)

      const response = await executePredefinedDagDagsDagIdExecutePost({
        path: { dag_id: dagId },
      })

      if (response.error) {
        // Handle error response from the client
        const errorDetail = response.error as any
        const errorMessage =
          errorDetail?.detail?.message ||
          errorDetail?.detail ||
          (typeof errorDetail === 'string' ? errorDetail : 'Failed to execute DAG')
        setError(errorMessage)
      } else if (response.data) {
        setExecutionResult(response.data)
      }
    } catch (err: any) {
      // Handle thrown errors (when throwOnError is true or network errors)
      const errorMessage =
        err?.response?.data?.detail?.message ||
        err?.response?.data?.detail ||
        err?.message ||
        'Failed to execute DAG'
      setError(errorMessage)
    } finally {
      setExecuting(false)
    }
  }

  const getStatusBadge = (status: ExecutionStatus) => {
    switch (status) {
      case 'COMPLETED':
        return <Badge variant="default" className="bg-green-500 hover:bg-green-600">Completed</Badge>
      case 'FAILED':
        return <Badge variant="destructive">Failed</Badge>
      case 'RUNNING':
        return <Badge variant="outline" className="text-blue-500 border-blue-500 gap-1"><Loader2 className="size-3 animate-spin" /> Running</Badge>
      case 'PENDING':
        return <Badge variant="secondary">Pending</Badge>
      default:
        return <Badge variant="outline">{status}</Badge>
    }
  }

  const getStatusIcon = (status: ExecutionStatus) => {
    switch (status) {
      case 'COMPLETED':
        return <CheckCircle2 className="size-4 text-green-500" />
      case 'FAILED':
        return <XCircle className="size-4 text-red-500" />
      case 'RUNNING':
        return <Loader2 className="size-4 text-blue-500 animate-spin" />
      case 'PENDING':
        return <AlertCircle className="size-4 text-yellow-500" />
      default:
        return <AlertCircle className="size-4 text-gray-500" />
    }
  }

  const getStatusColor = (status: ExecutionStatus) => {
    switch (status) {
      case 'COMPLETED':
        return 'text-green-600 dark:text-green-400'
      case 'FAILED':
        return 'text-red-600 dark:text-red-400'
      case 'RUNNING':
        return 'text-blue-600 dark:text-blue-400'
      case 'PENDING':
        return 'text-yellow-600 dark:text-yellow-400'
      default:
        return 'text-gray-600 dark:text-gray-400'
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="flex items-center gap-2 text-muted-foreground">
          <Loader2 className="size-4 animate-spin" />
          Loading DAG details...
        </div>
      </div>
    )
  }

  if (error && !dagInfo) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px] gap-4">
        <div className="text-destructive font-medium">Error: {error}</div>
        <Button onClick={() => navigate('/dags')} variant="outline">Back to DAGs</Button>
      </div>
    )
  }

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      <div className="space-y-4">
        <Button
          variant="ghost"
          onClick={() => navigate('/dags')}
          className="-ml-2 gap-2 text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="size-4" />
          Back to DAGs
        </Button>
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-4xl font-bold tracking-tight mb-2">{dagId}</h1>
            {dagInfo && (
              <div className="flex gap-4 text-sm text-muted-foreground">
                <span className="flex items-center gap-1.5 font-medium border-r pr-4 border-border">
                  {dagInfo.node_count} nodes
                </span>
                <span className="font-medium pr-4 border-r border-border">
                   {dagInfo.edge_count} edges
                </span>
              </div>
            )}
          </div>
          <Button
            onClick={handleExecute}
            disabled={executing}
            className="gap-2 px-8"
          >
            {executing ? (
              <>
                <Loader2 className="size-4 animate-spin" />
                Executing...
              </>
            ) : (
              <>
                <Play className="size-4" />
                Execute DAG
              </>
            )}
          </Button>
        </div>
      </div>

      {error && (
        <Card className="border-destructive/50 bg-destructive/5 overflow-hidden">
          <CardHeader className="flex flex-row items-center gap-4 py-4">
            <XCircle className="size-6 text-destructive shrink-0" />
            <div className="space-y-1">
              <CardTitle className="text-lg text-destructive">Execution Error</CardTitle>
              <CardDescription className="text-destructive/80">{error}</CardDescription>
            </div>
          </CardHeader>
        </Card>
      )}

      {executionResult && (
        <div className="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div className="space-y-1">
                <CardTitle>Execution Summary</CardTitle>
                {executionResult.total_execution_time_ms && (
                  <CardDescription>
                    Took {executionResult.total_execution_time_ms}ms to complete
                  </CardDescription>
                )}
              </div>
              {getStatusBadge(executionResult.status)}
            </CardHeader>
            <CardContent>
              {executionResult.execution_order && executionResult.execution_order.length > 0 && (
                <div className="space-y-4">
                  <div className="text-sm font-semibold tracking-tight uppercase text-muted-foreground">Execution Order</div>
                  <div className="flex flex-wrap gap-2">
                    {executionResult.execution_order.map((nodeId, idx) => (
                      <Badge
                        key={nodeId}
                        variant="secondary"
                        className="font-mono text-xs px-2.5 py-1"
                      >
                        <span className="opacity-50 mr-1.5">{idx + 1}.</span>
                        {nodeId}
                      </Badge>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          <div className="space-y-4">
            <h3 className="text-xl font-semibold tracking-tight">Node Results</h3>
            <div className="grid gap-4">
              {Object.entries(executionResult.results).map(([nodeId, result]) => (
                <Card key={nodeId} className="overflow-hidden">
                  <CardHeader className="py-4 bg-muted/30">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                         <div className="size-2 rounded-full bg-primary/20" />
                         <span className="font-mono font-bold">{nodeId}</span>
                      </div>
                      <div className={`flex items-center gap-2 text-sm font-medium ${getStatusColor(result.status)}`}>
                        {getStatusIcon(result.status)}
                        {result.status}
                      </div>
                    </div>
                  </CardHeader>
                  <CardContent className="pt-4 space-y-4">
                    {result.error && (
                      <div className="p-3 bg-destructive/10 border border-destructive/20 rounded-md text-sm text-destructive font-medium">
                        {result.error}
                      </div>
                    )}
                    {result.outputs && (
                      <div className="space-y-2">
                        <div className="text-xs font-semibold uppercase text-muted-foreground tracking-wider">Outputs</div>
                        <pre className="text-xs bg-muted/50 p-4 rounded-lg overflow-auto max-h-64 font-mono border border-border">
                          {JSON.stringify(result.outputs, null, 2)}
                        </pre>
                      </div>
                    )}
                  </CardContent>
                  <CardFooter className="py-2.5 bg-muted/10 border-t text-[10px] text-muted-foreground flex justify-end">
                    {result.execution_time_ms && (
                      <span>Time: {result.execution_time_ms}ms</span>
                    )}
                  </CardFooter>
                </Card>
              ))}
            </div>
          </div>
        </div>
      )}

      {!executionResult && !error && (
        <Card className="flex flex-col items-center justify-center p-16 text-center border-dashed bg-muted/5">
          <Play className="size-12 text-muted mb-4 opacity-20" />
          <CardTitle className="mb-2 text-muted-foreground">Ready for Execution</CardTitle>
          <CardDescription>
            Click "Execute DAG" to run this DAG and see individual node results
          </CardDescription>
        </Card>
      )}
    </div>
  )
}

