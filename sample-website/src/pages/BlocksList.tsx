import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listPacksPacksGet, listBlocksInPackPacksPackNameBlocksGet } from '../client'
import type { PackInfo, BlockInfo } from '../client'
import { Button } from '../components/ui/button'
import { Package, ArrowRight, Loader2 } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from '../components/ui/card'

interface PackWithBlocks extends PackInfo {
  blocks: BlockInfo[]
  loading?: boolean
}

export default function BlocksList() {
  const [packsWithBlocks, setPacksWithBlocks] = useState<PackWithBlocks[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    loadBlocks()
  }, [])

  const loadBlocks = async () => {
    try {
      setLoading(true)
      setError(null)

      // Get all packs
      const packsResponse = await listPacksPacksGet({})
      
      if (packsResponse.error) {
        const errorDetail = packsResponse.error as any
        const errorMessage =
          errorDetail?.detail?.message ||
          errorDetail?.detail ||
          (typeof errorDetail === 'string' ? errorDetail : 'Failed to load packs')
        setError(errorMessage)
        return
      }

      if (!packsResponse.data) {
        setError('No packs found')
        return
      }

      // Initialize packs with empty blocks array
      const packs: PackWithBlocks[] = packsResponse.data.map(pack => ({
        ...pack,
        blocks: [],
        loading: true,
      }))
      setPacksWithBlocks(packs)

      // Load blocks for each pack in parallel
      const blockPromises = packsResponse.data.map(async (pack) => {
        try {
          const blocksResponse = await listBlocksInPackPacksPackNameBlocksGet({
            path: { pack_name: pack.name },
          })

          if (blocksResponse.error) {
            console.error(`Error loading blocks for pack ${pack.name}:`, blocksResponse.error)
            return { packName: pack.name, blocks: [] }
          }

          return {
            packName: pack.name,
            blocks: blocksResponse.data || [],
          }
        } catch (err) {
          console.error(`Error loading blocks for pack ${pack.name}:`, err)
          return { packName: pack.name, blocks: [] }
        }
      })

      const blockResults = await Promise.all(blockPromises)

      // Update packs with their blocks
      setPacksWithBlocks((prev) =>
        prev.map((pack) => {
          const result = blockResults.find((r) => r.packName === pack.name)
          return {
            ...pack,
            blocks: result?.blocks || [],
            loading: false,
          }
        })
      )
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load blocks')
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="flex items-center gap-2 text-muted-foreground">
          <Loader2 className="size-4 animate-spin" />
          Loading blocks...
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px] gap-4">
        <div className="text-destructive">Error: {error}</div>
        <Button onClick={loadBlocks}>Retry</Button>
      </div>
    )
  }

  const totalBlocks = packsWithBlocks.reduce((sum, pack) => sum + pack.blocks.length, 0)

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight mb-2">Blocks</h1>
        <p className="text-muted-foreground">
          Browse and execute blocks from all available packs ({totalBlocks} blocks across {packsWithBlocks.length} packs)
        </p>
      </div>

      {packsWithBlocks.length === 0 ? (
        <Card className="flex items-center justify-center p-12 text-muted-foreground">
          No packs found
        </Card>
      ) : (
        <div className="space-y-12">
          {packsWithBlocks.map((pack) => (
            <div key={pack.name} className="space-y-4">
              <div className="flex items-center justify-between pb-2 border-b border-border">
                <div className="flex items-center gap-2">
                  <Package className="size-5 text-primary" />
                  <h2 className="text-2xl font-semibold tracking-tight">{pack.name}</h2>
                  <span className="text-sm font-medium px-2 py-0.5 rounded-full bg-secondary text-secondary-foreground">
                    {pack.blocks.length} {pack.blocks.length === 1 ? 'block' : 'blocks'}
                  </span>
                </div>
              </div>

              {pack.loading ? (
                <div className="flex items-center gap-2 text-muted-foreground py-8 justify-center">
                  <Loader2 className="size-4 animate-spin" />
                  Loading blocks for {pack.name}...
                </div>
              ) : pack.blocks.length === 0 ? (
                <Card className="flex items-center justify-center p-8 text-muted-foreground border-dashed">
                  No blocks found in this pack
                </Card>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                  {pack.blocks.map((block) => (
                    <Card key={block.id} className="flex flex-col hover:border-primary/50 transition-colors">
                      <CardHeader>
                        <CardTitle className="text-lg">{block.name}</CardTitle>
                      </CardHeader>
                      <CardContent className="flex-1">
                        <p className="text-sm text-muted-foreground line-clamp-3">
                          {block.description || 'No description provided.'}
                        </p>
                      </CardContent>
                      <CardFooter>
                        <Link to={`/blocks/${pack.name}/${block.id}`} className="w-full">
                          <Button variant="outline" size="sm" className="w-full gap-2 font-medium">
                            Execute Block
                            <ArrowRight className="size-3" />
                          </Button>
                        </Link>
                      </CardFooter>
                    </Card>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

