import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listPredefinedDagsDagsGet } from '../client'
import type { PredefinedDagInfo } from '../client'
import { Button } from '../components/ui/button'
import { Workflow, ArrowRight } from 'lucide-react'

export default function DAGsList() {
  const [dags, setDags] = useState<PredefinedDagInfo[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    loadDAGs()
  }, [])

  const loadDAGs = async () => {
    try {
      setLoading(true)
      setError(null)
      const response = await listPredefinedDagsDagsGet({})
      
      if (response.error) {
        // Handle error response from the client
        const errorDetail = response.error as any
        const errorMessage =
          errorDetail?.detail?.message ||
          errorDetail?.detail ||
          (typeof errorDetail === 'string' ? errorDetail : 'Failed to load DAGs')
        setError(errorMessage)
      } else if (response.data) {
        setDags(response.data)
      }
    } catch (err) {
      // Handle thrown errors (when throwOnError is true or network errors)
      setError(err instanceof Error ? err.message : 'Failed to load DAGs')
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-muted-foreground">Loading DAGs...</div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px] gap-4">
        <div className="text-destructive">Error: {error}</div>
        <Button onClick={loadDAGs}>Retry</Button>
      </div>
    )
  }

  return (
    <div>
      <div className="mb-8">
        <h1 className="text-3xl font-bold mb-2">Predefined DAGs</h1>
        <p className="text-muted-foreground">
          Browse and execute predefined DAGs from the library
        </p>
      </div>

      {dags.length === 0 ? (
        <div className="text-center py-12 text-muted-foreground">
          No predefined DAGs found
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {dags.map((dag) => (
            <Link
              key={dag.dag_id}
              to={`/dags/${dag.dag_id}`}
              className="block"
            >
              <div className="border border-border rounded-lg p-6 hover:bg-accent transition-colors cursor-pointer h-full">
                <div className="flex items-start justify-between mb-4">
                  <div className="flex items-center gap-2">
                    <Workflow className="size-5 text-primary" />
                    <h2 className="text-xl font-semibold">{dag.dag_id}</h2>
                  </div>
                </div>
                <div className="space-y-2 text-sm text-muted-foreground mb-4">
                  <div className="flex items-center gap-2">
                    <span className="font-medium">Nodes:</span>
                    <span>{dag.node_count}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="font-medium">Edges:</span>
                    <span>{dag.edge_count}</span>
                  </div>
                </div>
                <Button variant="outline" className="w-full gap-2">
                  View & Execute
                  <ArrowRight className="size-4" />
                </Button>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}

