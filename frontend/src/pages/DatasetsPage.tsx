import { useState, type DragEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import * as Dialog from '@radix-ui/react-dialog'
import {
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  Eye,
  FileSpreadsheet,
  Search,
  Trash2,
  UploadCloud,
  X,
} from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { TableSkeleton } from '@/components/Skeletons'
import { api, ApiError } from '@/lib/api'
import { formatBytes, formatDateTime, formatNumber } from '@/lib/format'
import { useAppStore } from '@/store/useAppStore'

type SortField = 'created_at' | 'quality_score' | 'row_count' | 'name'

export function DatasetsPage() {
  const navigate = useNavigate()
  const qc = useQueryClient()
  const { user, addToast, setSelectedDatasetId } = useAppStore()
  const isViewer = user?.role === 'viewer'

  const [search, setSearch] = useState('')
  const [sortBy, setSortBy] = useState<SortField>('created_at')
  const [dragActive, setDragActive] = useState(false)
  const [customName, setCustomName] = useState('')
  const [description, setDescription] = useState('')
  const [previewDatasetId, setPreviewDatasetId] = useState<string | null>(null)
  const [previewOffset, setPreviewOffset] = useState(0)
  const previewLimit = 25

  const { data: datasets = [], isLoading } = useQuery({
    queryKey: ['datasets', search],
    queryFn: () => api.listDatasets(search || undefined),
  })

  const { data: preview, isFetching: loadingPreview } = useQuery({
    queryKey: ['dataset-preview', previewDatasetId, previewOffset],
    queryFn: () => api.previewDataset(previewDatasetId!, previewOffset, previewLimit),
    enabled: Boolean(previewDatasetId),
  })

  const uploadMut = useMutation({
    mutationFn: (file: File) =>
      api.uploadDataset(file, customName.trim() || undefined, description.trim() || undefined),
    onSuccess: (ds) => {
      qc.invalidateQueries({ queryKey: ['datasets'] })
      setSelectedDatasetId(ds.id)
      setCustomName('')
      setDescription('')
      addToast({
        title: `Uploaded ${ds.name}`,
        description: `${formatNumber(ds.row_count)} rows, quality ${ds.quality_score.toFixed(1)}/100`,
        variant: 'success',
      })
      navigate(`/datasets/${ds.id}`)
    },
    onError: (err) => {
      addToast({
        title: 'Upload rejected',
        description: err instanceof ApiError ? err.message : 'Could not parse file.',
        variant: 'error',
      })
    },
  })

  const deleteMut = useMutation({
    mutationFn: (id: string) => api.deleteDataset(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['datasets'] })
      addToast({ title: 'Dataset removed', variant: 'info' })
    },
    onError: (err) => {
      addToast({
        title: 'Delete failed',
        description: err instanceof ApiError ? err.message : 'Insufficient permissions.',
        variant: 'error',
      })
    },
  })

  const handleFiles = (files: FileList | null) => {
    if (!files || files.length === 0 || isViewer) return
    uploadMut.mutate(files[0])
  }

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    setDragActive(false)
    handleFiles(e.dataTransfer.files)
  }

  const sortedDatasets = [...datasets].sort((a, b) => {
    if (sortBy === 'quality_score') return b.quality_score - a.quality_score
    if (sortBy === 'row_count') return b.row_count - a.row_count
    if (sortBy === 'name') return a.name.localeCompare(b.name)
    return new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
  })

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">Datasets Library</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Upload CSV, Excel (XLSX), or JSON tables to automatically inspect columns, types, and quality.
        </p>
      </div>

      {/* Upload Card */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">Upload Tabular Dataset</CardTitle>
          <CardDescription>
            Max 25 MB per file. Supported formats: .csv, .xlsx, .json
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <input
              type="text"
              placeholder="Optional display name (defaults to filename)"
              value={customName}
              onChange={(e) => setCustomName(e.target.value)}
              disabled={isViewer}
              className="rounded-lg border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <input
              type="text"
              placeholder="Optional business context / notes"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              disabled={isViewer}
              className="rounded-lg border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div
            onDragOver={(e) => {
              e.preventDefault()
              if (!isViewer) setDragActive(true)
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={handleDrop}
            className={`rounded-2xl border-2 border-dashed p-8 text-center transition-colors ${
              dragActive
                ? 'border-blue-500 bg-blue-500/10'
                : 'border-border hover:border-blue-500/50 bg-muted/20'
            } ${isViewer ? 'opacity-60 cursor-not-allowed' : ''}`}
          >
            <UploadCloud className="size-8 mx-auto text-blue-600 mb-3" />
            <p className="text-sm font-medium">
              {isViewer
                ? 'Viewer accounts are read-only and cannot upload new datasets'
                : uploadMut.isPending
                  ? 'Scanning schema & profiling columns...'
                  : 'Drag & drop a dataset file here, or click below to browse'}
            </p>
            <div className="mt-4">
              <label className="inline-block">
                <input
                  type="file"
                  accept=".csv,.xlsx,.json"
                  className="hidden"
                  disabled={isViewer || uploadMut.isPending}
                  onChange={(e) => handleFiles(e.target.files)}
                />
                <span
                  className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium ${
                    isViewer
                      ? 'bg-muted text-muted-foreground'
                      : 'bg-blue-600 text-white hover:bg-blue-700 cursor-pointer'
                  }`}
                >
                  Select CSV / XLSX / JSON
                </span>
              </label>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Filter & Search Bar */}
      <div className="flex flex-col sm:flex-row gap-3 items-stretch sm:items-center justify-between">
        <div className="relative flex-1 max-w-md">
          <Search className="size-4 text-muted-foreground absolute left-3 top-2.5" />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter datasets by name or filename..."
            className="w-full rounded-lg border bg-background pl-9 pr-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-muted-foreground">Sort by:</span>
          <select
            aria-label="Sort datasets"
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as SortField)}
            className="rounded-lg border bg-background px-3 py-2 text-sm"
          >
            <option value="created_at">Newest</option>
            <option value="quality_score">Quality Score</option>
            <option value="row_count">Row Count</option>
            <option value="name">Name (A-Z)</option>
          </select>
        </div>
      </div>

      {/* Datasets List */}
      {isLoading ? (
        <TableSkeleton rows={4} />
      ) : sortedDatasets.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center text-sm text-muted-foreground">
            No matching datasets found.
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 gap-3">
          {sortedDatasets.map((ds) => (
            <Card key={ds.id} className="hover:border-blue-500/40 transition-colors">
              <CardContent className="p-4 sm:p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                <div className="flex items-start gap-3.5 min-w-0">
                  <div className="size-10 rounded-xl bg-blue-500/10 text-blue-600 flex items-center justify-center shrink-0">
                    <FileSpreadsheet className="size-5" />
                  </div>
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <Link
                        to={`/datasets/${ds.id}`}
                        className="font-semibold text-base hover:underline truncate"
                      >
                        {ds.name}
                      </Link>
                      <Badge variant="outline" className="uppercase text-[10px]">
                        {ds.file_format}
                      </Badge>
                      {ds.is_synthetic && (
                        <Badge variant="secondary" className="text-[10px]">
                          Sample / Synthetic
                        </Badge>
                      )}
                      <Badge
                        variant={ds.quality_score >= 85 ? 'default' : 'secondary'}
                        className="text-[10px]"
                      >
                        Quality {ds.quality_score.toFixed(1)}/100
                      </Badge>
                    </div>
                    <p className="text-xs text-muted-foreground mt-1">
                      {ds.original_filename} · {formatNumber(ds.row_count)} rows · {ds.column_count} columns ·{' '}
                      {formatBytes(ds.file_size_bytes)} · Uploaded {formatDateTime(ds.created_at)}
                    </p>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2 shrink-0">
                  <Button
                    variant="outline"
                    size="sm"
                    className="gap-1.5"
                    onClick={() => {
                      setPreviewDatasetId(ds.id)
                      setPreviewOffset(0)
                    }}
                  >
                    <Eye className="size-3.5" />
                    Preview
                  </Button>
                  <Link to={`/datasets/${ds.id}`}>
                    <Button variant="outline" size="sm" className="gap-1.5">
                      Profile &amp; Map
                    </Button>
                  </Link>
                  <Link
                    to={`/workflows?dataset=${ds.id}`}
                    onClick={() => setSelectedDatasetId(ds.id)}
                  >
                    <Button size="sm" className="gap-1.5 bg-blue-600 hover:bg-blue-700 text-white">
                      Plan Workflow
                      <ArrowRight className="size-3.5" />
                    </Button>
                  </Link>
                  {!isViewer && (
                    <Button
                      variant="ghost"
                      size="icon"
                      aria-label={`Delete ${ds.name}`}
                      className="text-destructive hover:text-destructive hover:bg-destructive/10"
                      onClick={() => deleteMut.mutate(ds.id)}
                      disabled={deleteMut.isPending}
                    >
                      <Trash2 className="size-4" />
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Paginated Preview Dialog */}
      <Dialog.Root
        open={Boolean(previewDatasetId)}
        onOpenChange={(open) => {
          if (!open) setPreviewDatasetId(null)
        }}
      >
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs" />
          <Dialog.Content className="fixed left-1/2 top-1/2 z-50 w-[95vw] max-w-5xl -translate-x-1/2 -translate-y-1/2 rounded-2xl border bg-card p-6 shadow-2xl max-h-[85vh] flex flex-col">
            <div className="flex items-center justify-between pb-3 border-b">
              <div>
                <Dialog.Title className="text-lg font-semibold">Paginated Data Preview</Dialog.Title>
                <Dialog.Description className="text-xs text-muted-foreground">
                  {preview
                    ? `Showing rows ${preview.offset + 1}–${Math.min(preview.offset + preview.rows.length, preview.total_rows)} of ${formatNumber(preview.total_rows)}`
                    : 'Loading dataset rows...'}
                </Dialog.Description>
              </div>
              <Dialog.Close asChild>
                <Button variant="ghost" size="icon" aria-label="Close preview">
                  <X className="size-4" />
                </Button>
              </Dialog.Close>
            </div>

            <div className="flex-1 overflow-auto mt-4 border rounded-xl">
              {loadingPreview || !preview ? (
                <div className="p-4">
                  <TableSkeleton rows={6} />
                </div>
              ) : (
                <table className="w-full text-xs">
                  <thead className="bg-muted/70 sticky top-0">
                    <tr>
                      {preview.columns.map((col) => (
                        <th key={col} className="px-3 py-2 text-left font-semibold whitespace-nowrap border-b">
                          {col}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {preview.rows.map((row, idx) => (
                      <tr key={idx} className="border-b last:border-0 hover:bg-muted/30">
                        {preview.columns.map((col) => (
                          <td key={col} className="px-3 py-1.5 whitespace-nowrap">
                            {row[col] === null || row[col] === undefined ? '—' : String(row[col])}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>

            {preview && (
              <div className="flex items-center justify-between pt-4">
                <Button
                  variant="outline"
                  size="sm"
                  className="gap-1"
                  disabled={previewOffset === 0}
                  onClick={() => setPreviewOffset(Math.max(0, previewOffset - previewLimit))}
                >
                  <ChevronLeft className="size-4" /> Previous
                </Button>
                <span className="text-xs text-muted-foreground">
                  Page {Math.floor(previewOffset / previewLimit) + 1} of{' '}
                  {Math.max(1, Math.ceil(preview.total_rows / previewLimit))}
                </span>
                <Button
                  variant="outline"
                  size="sm"
                  className="gap-1"
                  disabled={previewOffset + previewLimit >= preview.total_rows}
                  onClick={() => setPreviewOffset(previewOffset + previewLimit)}
                >
                  Next <ChevronRight className="size-4" />
                </Button>
              </div>
            )}
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  )
}
