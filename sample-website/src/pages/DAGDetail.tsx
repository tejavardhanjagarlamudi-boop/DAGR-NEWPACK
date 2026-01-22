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
        <div className="text-muted-foreground">Loading DAG details...</div>
      </div>
    )
  }

  if (error && !dagInfo) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px] gap-4">
        <div className="text-destructive">Error: {error}</div>
        <Button onClick={() => navigate('/dags')}>Back to DAGs</Button>
      </div>
    )
  }

  return (
    <div>
      <div className="mb-6">
        <Button
          variant="ghost"
          onClick={() => navigate('/dags')}
          className="mb-4 gap-2"
        >
          <ArrowLeft className="size-4" />
          Back to DAGs
        </Button>
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold mb-2">{dagId}</h1>
            {dagInfo && (
              <div className="flex gap-4 text-sm text-muted-foreground">
                <span>{dagInfo.node_count} nodes</span>
                <span>{dagInfo.edge_count} edges</span>
              </div>
            )}
          </div>
          <Button
            onClick={handleExecute}
            disabled={executing}
            className="gap-2"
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
        <div className="mb-6 p-4 border border-destructive/50 bg-destructive/10 rounded-lg">
          <div className="flex items-center gap-2 text-destructive">
            <XCircle className="size-5" />
            <div>
              <div className="font-semibold">Execution Error</div>
              <div className="text-sm mt-1">{error}</div>
            </div>
          </div>
        </div>
      )}

      {executionResult && (
        <div className="space-y-6">
          <div className="border border-border rounded-lg p-6 bg-card">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-semibold">Execution Results</h2>
              <div className={`flex items-center gap-2 font-medium ${getStatusColor(executionResult.status)}`}>
                {getStatusIcon(executionResult.status)}
                {executionResult.status}
              </div>
            </div>
            {executionResult.total_execution_time_ms && (
              <div className="text-sm text-muted-foreground mb-4">
                Total execution time: {executionResult.total_execution_time_ms}ms
              </div>
            )}
            {executionResult.execution_order && executionResult.execution_order.length > 0 && (
              <div className="mb-4">
                <div className="text-sm font-medium mb-2">Execution Order:</div>
                <div className="flex flex-wrap gap-2">
                  {executionResult.execution_order.map((nodeId, idx) => (
                    <span
                      key={nodeId}
                      className="px-2 py-1 bg-secondary rounded text-sm"
                    >
                      {idx + 1}. {nodeId}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="border border-border rounded-lg p-6 bg-card">
            <h3 className="text-lg font-semibold mb-4">Node Results</h3>
            <div className="space-y-4">
              {Object.entries(executionResult.results).map(([nodeId, result]) => (
                <div
                  key={nodeId}
                  className="border border-border rounded-lg p-4 bg-background"
                >
                  <div className="flex items-center justify-between mb-2">
                    <div className="font-medium">{nodeId}</div>
                    <div className={`flex items-center gap-2 text-sm ${getStatusColor(result.status)}`}>
                      {getStatusIcon(result.status)}
                      {result.status}
                    </div>
                  </div>
                  {result.error && (
                    <div className="mt-2 p-2 bg-destructive/10 border border-destructive/50 rounded text-sm text-destructive">
                      {result.error}
                    </div>
                  )}
                  {result.outputs && (
                    <div className="mt-2">
                      <div className="text-sm font-medium mb-1">Outputs:</div>
                      <pre className="text-xs bg-muted p-3 rounded overflow-auto max-h-64">
                        {JSON.stringify(result.outputs, null, 2)}
                      </pre>
                    </div>
                  )}
                  {result.execution_time_ms && (
                    <div className="mt-2 text-xs text-muted-foreground">
                      Execution time: {result.execution_time_ms}ms
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {!executionResult && !error && (
        <div className="text-center py-12 text-muted-foreground">
          Click "Execute DAG" to run this DAG and see the results
        </div>
      )}
    </div>
  )
}

