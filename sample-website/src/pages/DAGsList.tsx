import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listPredefinedDagsDagsGet } from '../client'
import type { PredefinedDagInfo } from '../client'
import { Button } from '../components/ui/button'
import { Workflow, ArrowRight, Loader2 } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from '../components/ui/card'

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
        <div className="flex items-center gap-2 text-muted-foreground">
          <Loader2 className="size-4 animate-spin" />
          Loading DAGs...
        </div>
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
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight mb-2">Predefined DAGs</h1>
        <p className="text-muted-foreground">
          Browse and execute predefined DAGs from the library
        </p>
      </div>

      {dags.length === 0 ? (
        <Card className="flex items-center justify-center p-12 text-muted-foreground">
          No predefined DAGs found
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {dags.map((dag) => (
            <Card key={dag.dag_id} className="flex flex-col hover:border-primary/50 transition-colors">
              <CardHeader>
                <div className="flex items-center gap-2">
                  <Workflow className="size-5 text-primary" />
                  <CardTitle className="text-xl">{dag.dag_id}</CardTitle>
                </div>
              </CardHeader>
              <CardContent className="flex-1">
                <div className="space-y-2 text-sm text-muted-foreground">
                  <div className="flex items-center justify-between">
                    <span className="font-medium">Nodes:</span>
                    <span>{dag.node_count}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="font-medium">Edges:</span>
                    <span>{dag.edge_count}</span>
                  </div>
                </div>
              </CardContent>
              <CardFooter>
                <Link to={`/dags/${dag.dag_id}`} className="w-full">
                  <Button variant="outline" className="w-full gap-2">
                    View & Execute
                    <ArrowRight className="size-4" />
                  </Button>
                </Link>
              </CardFooter>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}

