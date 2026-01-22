import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { listBlocksInPackPacksPackNameBlocksGet, executeDagExecutePost } from '../client'
import type { BlockInfo, DagExecutionResponse, ExecutionStatus } from '../client'
import { Button } from '../components/ui/button'
import { ArrowLeft, Play, Loader2, XCircle, AlertCircle } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent, CardDescription, CardFooter } from '../components/ui/card'
import { Badge } from '../components/ui/badge'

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

  const getStatusBadge = (status: ExecutionStatus) => {
    switch (status) {
      case 'COMPLETED':
        return <Badge className="bg-green-500 hover:bg-green-600">Completed</Badge>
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


  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="flex items-center gap-2 text-muted-foreground">
          <Loader2 className="size-4 animate-spin" />
          Loading block details...
        </div>
      </div>
    )
  }

  if (error && !blockInfo) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px] gap-4">
        <div className="text-destructive font-medium">Error: {error}</div>
        <Button onClick={() => navigate('/blocks')} variant="outline">Back to Blocks</Button>
      </div>
    )
  }

  return (
    <div className="max-w-6xl mx-auto space-y-8">
      <div className="space-y-4">
        <Button
          variant="ghost"
          onClick={() => navigate('/blocks')}
          className="-ml-2 gap-2 text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="size-4" />
          Back to Blocks
        </Button>
        <div>
          <div className="flex items-center gap-2 mb-1">
            <Badge variant="secondary" className="px-2.5 py-0.5">{packName}</Badge>
            <span className="text-muted-foreground">/</span>
          </div>
          <h1 className="text-4xl font-bold tracking-tight">{blockInfo?.name || blockId}</h1>
          {blockInfo?.description && (
            <p className="text-muted-foreground mt-2 text-lg">{blockInfo.description}</p>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 items-start">
        {/* Input Form */}
        <Card className="shadow-sm">
          <CardHeader>
            <CardTitle>Block Inputs</CardTitle>
            <CardDescription>Configure the parameters for this block execution</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <label className="text-sm font-semibold tracking-tight text-muted-foreground">
                Inputs (JSON)
              </label>
              <textarea
                value={inputsJson}
                onChange={(e) => handleInputChange(e.target.value)}
                placeholder='{"key": "value"}'
                className="w-full min-h-[250px] p-4 border border-border rounded-lg bg-muted/30 text-foreground font-mono text-xs focus:outline-none focus:ring-2 focus:ring-ring transition-all"
              />
              {jsonError && (
                <p className="text-xs text-destructive font-medium flex items-center gap-1">
                   <AlertCircle className="size-3" />
                   {jsonError}
                </p>
              )}
              <p className="text-[10px] text-muted-foreground italic">
                Enter inputs as a valid JSON object. e.g. {"{"}"key": "value"{"}"}
              </p>
            </div>
          </CardContent>
          <CardFooter>
            <Button
              onClick={handleExecute}
              disabled={executing || !!jsonError}
              className="w-full gap-2 py-6 text-base"
            >
              {executing ? (
                <>
                  <Loader2 className="size-5 animate-spin" />
                  Executing...
                </>
              ) : (
                <>
                  <Play className="size-5" />
                  Execute Block
                </>
              )}
            </Button>
          </CardFooter>
        </Card>

        {/* Results */}
        <div className="space-y-6">
          <h2 className="text-2xl font-semibold tracking-tight">Execution Results</h2>
          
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

          {executionResult ? (
            <div className="space-y-4 animate-in fade-in slide-in-from-right-4 duration-500">
              <Card>
                <CardHeader className="flex flex-row items-center justify-between py-4">
                  <CardTitle className="text-base">Status</CardTitle>
                   {getStatusBadge(executionResult.status)}
                </CardHeader>
                {executionResult.total_execution_time_ms && (
                  <CardFooter className="py-2.5 bg-muted/10 border-t flex justify-between items-center">
                    <span className="text-xs text-muted-foreground font-medium">Execution Time</span>
                    <span className="text-xs font-mono">{executionResult.total_execution_time_ms}ms</span>
                  </CardFooter>
                )}
              </Card>

              {executionResult.results && Object.entries(executionResult.results).length > 0 && (
                <div className="space-y-4">
                  {Object.entries(executionResult.results).map(([nodeId, result]) => (
                    <Card key={nodeId} className="overflow-hidden">
                      <CardHeader className="py-3 bg-muted/30">
                        <CardTitle className="text-xs uppercase tracking-widest text-muted-foreground font-bold">Outputs</CardTitle>
                      </CardHeader>
                      <CardContent className="pt-4">
                        {result.error && (
                          <div className="p-3 bg-destructive/10 border border-destructive/20 rounded-md text-sm text-destructive font-medium mb-4">
                            {result.error}
                          </div>
                        )}
                        {result.outputs && (
                          <pre className="text-xs bg-muted/50 p-4 rounded-lg overflow-auto max-h-[400px] font-mono border border-border">
                            {JSON.stringify(result.outputs, null, 2)}
                          </pre>
                        )}
                      </CardContent>
                    </Card>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <Card className="flex flex-col items-center justify-center p-16 text-center border-dashed bg-muted/5">
              <Play className="size-12 text-muted mb-4 opacity-20" />
              <CardTitle className="mb-2 text-muted-foreground">Ready for Execution</CardTitle>
              <CardDescription>
                Enter inputs and click "Execute Block" to see results
              </CardDescription>
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}

