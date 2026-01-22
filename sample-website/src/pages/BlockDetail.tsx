import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { listBlocksInPackPacksPackNameBlocksGet, executeDagExecutePost } from '../client'
import type { BlockInfo, DagExecutionResponse, ExecutionStatus } from '../client'
import { Button } from '../components/ui/button'
import { ArrowLeft, Play, Loader2, CheckCircle2, XCircle, AlertCircle } from 'lucide-react'

export default function BlockDetail() {
  const { packName, blockId } = useParams<{ packName: string; blockId: string }>()
  const navigate = useNavigate()
  const [blockInfo, setBlockInfo] = useState<BlockInfo | null>(null)
  const [executionResult, setExecutionResult] = useState<DagExecutionResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [executing, setExecuting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [inputsJson, setInputsJson] = useState('{}')
  const [jsonError, setJsonError] = useState<string | null>(null)

  useEffect(() => {
    if (packName && blockId) {
      loadBlockInfo()
    }
  }, [packName, blockId])

  const loadBlockInfo = async () => {
    if (!packName || !blockId) return

    try {
      setLoading(true)
      setError(null)
      const response = await listBlocksInPackPacksPackNameBlocksGet({
        path: { pack_name: packName },
      })

      if (response.error) {
        const errorDetail = response.error as any
        const errorMessage =
          errorDetail?.detail?.message ||
          errorDetail?.detail ||
          (typeof errorDetail === 'string' ? errorDetail : 'Failed to load block info')
        setError(errorMessage)
        return
      }

      if (response.data) {
        const block = response.data.find((b) => b.id === blockId)
        if (block) {
          setBlockInfo(block)
        } else {
          setError(`Block with ID "${blockId}" not found in pack "${packName}"`)
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load block info')
    } finally {
      setLoading(false)
    }
  }

  const validateJson = (jsonString: string): boolean => {
    try {
      JSON.parse(jsonString)
      setJsonError(null)
      return true
    } catch (err) {
      setJsonError('Invalid JSON format')
      return false
    }
  }

  const handleInputChange = (value: string) => {
    setInputsJson(value)
    if (value.trim()) {
      validateJson(value)
    } else {
      setJsonError(null)
    }
  }

  const handleExecute = async () => {
    if (!blockId) return

    // Validate JSON
    if (!validateJson(inputsJson)) {
      return
    }

    let inputs: Record<string, any> = {}
    try {
      inputs = JSON.parse(inputsJson)
    } catch {
      setError('Invalid JSON in inputs')
      return
    }

    try {
      setExecuting(true)
      setError(null)
      setExecutionResult(null)

      // Execute block as a single-node DAG
      const response = await executeDagExecutePost({
        body: {
          nodes: [
            {
              id: 'node1',
              name: blockInfo?.name || blockId,
              description: blockInfo?.description || '',
              blockId: blockId,
              inputs: inputs,
            },
          ],
          edges: [],
        },
      })

      if (response.error) {
        const errorDetail = response.error as any
        const errorMessage =
          errorDetail?.detail?.message ||
          errorDetail?.detail ||
          (typeof errorDetail === 'string' ? errorDetail : 'Failed to execute block')
        setError(errorMessage)
      } else if (response.data) {
        setExecutionResult(response.data)
      }
    } catch (err: any) {
      const errorMessage =
        err?.response?.data?.detail?.message ||
        err?.response?.data?.detail ||
        err?.message ||
        'Failed to execute block'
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
        <div className="text-muted-foreground">Loading block details...</div>
      </div>
    )
  }

  if (error && !blockInfo) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px] gap-4">
        <div className="text-destructive">Error: {error}</div>
        <Button onClick={() => navigate('/blocks')}>Back to Blocks</Button>
      </div>
    )
  }

  return (
    <div>
      <div className="mb-6">
        <Button
          variant="ghost"
          onClick={() => navigate('/blocks')}
          className="mb-4 gap-2"
        >
          <ArrowLeft className="size-4" />
          Back to Blocks
        </Button>
        <div className="flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="text-sm text-muted-foreground">{packName}</span>
              <span className="text-muted-foreground">/</span>
              <h1 className="text-3xl font-bold">{blockInfo?.name || blockId}</h1>
            </div>
            {blockInfo?.description && (
              <p className="text-muted-foreground">{blockInfo.description}</p>
            )}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Input Form */}
        <div className="border border-border rounded-lg p-6 bg-card">
          <h2 className="text-xl font-semibold mb-4">Block Inputs</h2>
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-2">
                Inputs (JSON)
              </label>
              <textarea
                value={inputsJson}
                onChange={(e) => handleInputChange(e.target.value)}
                placeholder='{"key": "value"}'
                className="w-full min-h-[200px] p-3 border border-border rounded-lg bg-background text-foreground font-mono text-sm focus:outline-none focus:ring-2 focus:ring-ring"
              />
              {jsonError && (
                <p className="text-sm text-destructive mt-1">{jsonError}</p>
              )}
              <p className="text-xs text-muted-foreground mt-2">
                Enter the block inputs as a JSON object. For example: {"{"}"result": "test"{"}"}
              </p>
            </div>
            <Button
              onClick={handleExecute}
              disabled={executing || !!jsonError}
              className="w-full gap-2"
            >
              {executing ? (
                <>
                  <Loader2 className="size-4 animate-spin" />
                  Executing...
                </>
              ) : (
                <>
                  <Play className="size-4" />
                  Execute Block
                </>
              )}
            </Button>
          </div>
        </div>

        {/* Results */}
        <div className="border border-border rounded-lg p-6 bg-card">
          <h2 className="text-xl font-semibold mb-4">Execution Results</h2>
          
          {error && (
            <div className="mb-4 p-4 border border-destructive/50 bg-destructive/10 rounded-lg">
              <div className="flex items-center gap-2 text-destructive">
                <XCircle className="size-5" />
                <div>
                  <div className="font-semibold">Execution Error</div>
                  <div className="text-sm mt-1">{error}</div>
                </div>
              </div>
            </div>
          )}

          {executionResult ? (
            <div className="space-y-4">
              <div className="flex items-center justify-between p-3 bg-muted rounded-lg">
                <span className="text-sm font-medium">Status</span>
                <div className={`flex items-center gap-2 font-medium ${getStatusColor(executionResult.status)}`}>
                  {getStatusIcon(executionResult.status)}
                  {executionResult.status}
                </div>
              </div>

              {executionResult.total_execution_time_ms && (
                <div className="flex items-center justify-between p-3 bg-muted rounded-lg">
                  <span className="text-sm font-medium">Execution Time</span>
                  <span className="text-sm text-muted-foreground">
                    {executionResult.total_execution_time_ms}ms
                  </span>
                </div>
              )}

              {executionResult.results && Object.entries(executionResult.results).length > 0 && (
                <div>
                  <div className="text-sm font-medium mb-2">Outputs:</div>
                  {Object.entries(executionResult.results).map(([nodeId, result]) => (
                    <div key={nodeId} className="space-y-2">
                      {result.error && (
                        <div className="p-2 bg-destructive/10 border border-destructive/50 rounded text-sm text-destructive">
                          {result.error}
                        </div>
                      )}
                      {result.outputs && (
                        <pre className="text-xs bg-muted p-3 rounded overflow-auto max-h-96">
                          {JSON.stringify(result.outputs, null, 2)}
                        </pre>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <div className="text-center py-12 text-muted-foreground">
              Enter inputs and click "Execute Block" to see results
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

