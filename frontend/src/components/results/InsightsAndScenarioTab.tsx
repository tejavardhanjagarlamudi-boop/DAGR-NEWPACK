import { useEffect, useState, type FormEvent } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Lightbulb, MessageSquare, Send, ShieldCheck, SlidersHorizontal } from 'lucide-react'
import type { AskQuestionResponse } from '@/client'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { api, ApiError, type AnalyticsResultsPayload, type ScenarioResult } from '@/lib/api'
import { formatNumber } from '@/lib/format'
import { useAppStore } from '@/store/useAppStore'

interface InsightsAndScenarioTabProps {
  runId: string
  results: AnalyticsResultsPayload
}

export function InsightsAndScenarioTab({ runId, results }: InsightsAndScenarioTabProps) {
  const addToast = useAppStore((s) => s.addToast)
  const recs = results.recommendations ?? []

  // Grounded Q&A State
  const [question, setQuestion] = useState('')
  const [qaHistory, setQaHistory] = useState<AskQuestionResponse[]>([])

  const askMut = useMutation({
    mutationFn: (q: string) => api.askRunQuestion(runId, q),
    onSuccess: (res) => {
      setQaHistory((prev) => [res, ...prev])
      setQuestion('')
    },
    onError: (err) => {
      addToast({
        title: 'Q&A unavailable',
        description: err instanceof ApiError ? err.message : 'Unable to answer question.',
        variant: 'error',
      })
    },
  })

  // What-If Scenario Simulator State
  const [revDelta, setRevDelta] = useState(10)
  const [expDelta, setExpDelta] = useState(-5)
  const [scenario, setScenario] = useState<ScenarioResult | null>(null)

  const scenMut = useMutation({
    mutationFn: () =>
      api.simulateScenario(runId, {
        revenue_change_pct: revDelta,
        expense_change_pct: expDelta,
      }),
    onSuccess: (res) => setScenario(res),
  })

  useEffect(() => {
    if (runId) {
      scenMut.mutate()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [runId])

  const handleAsk = (e: FormEvent) => {
    e.preventDefault()
    if (!question.trim()) return
    askMut.mutate(question.trim())
  }

  return (
    <div className="space-y-6">
      {/* Recommendations */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg flex items-center gap-2">
            <Lightbulb className="size-4 text-amber-500" /> Prescriptive Business Recommendations
          </CardTitle>
          <CardDescription>
            Every recommendation cites an observed metric or validated model result.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {recs.length === 0 ? (
            <p className="text-sm text-muted-foreground">No recommendations generated.</p>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {recs.map((r, i) => (
                <div key={i} className="rounded-xl border p-4 space-y-2 bg-muted/15">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-sm">{r.title}</span>
                    <Badge
                      variant={r.priority === 'high' ? 'destructive' : 'secondary'}
                      className="uppercase text-[10px]"
                    >
                      {r.priority}
                    </Badge>
                  </div>
                  <p className="text-xs text-muted-foreground leading-relaxed">{r.detail}</p>
                  <div className="text-[11px] font-mono text-blue-600 dark:text-blue-400">
                    Cited metric: {r.metric_cited}
                  </div>
                </div>
              ))}
            </div>
          )}
          {results.disclaimer && (
            <p className="text-xs text-muted-foreground border-l-2 border-blue-600 pl-3 pt-1">
              {results.disclaimer}
            </p>
          )}
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Grounded Q&A */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <MessageSquare className="size-4 text-blue-600" /> Grounded Run Q&amp;A
            </CardTitle>
            <CardDescription className="flex items-center gap-1.5">
              <ShieldCheck className="size-3.5 text-emerald-600" />
              Answers strictly from computed results JSON (rate-limited, zero invented figures).
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={handleAsk} className="flex gap-2">
              <input
                type="text"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Ask: What is the best forecast model, profit margin, or top category?"
                className="flex-1 rounded-lg border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <Button type="submit" size="sm" disabled={askMut.isPending} className="gap-1.5">
                <Send className="size-3.5" />
                Ask
              </Button>
            </form>

            <div className="flex flex-wrap gap-1.5">
              {[
                'What is the best forecast model?',
                'Summarize total revenue and profit margin',
                'Which product leads revenue?',
                'Were any risk anomalies flagged?',
              ].map((preset) => (
                <button
                  key={preset}
                  type="button"
                  onClick={() => askMut.mutate(preset)}
                  className="text-[11px] rounded-full border px-2.5 py-1 hover:bg-muted transition-colors"
                >
                  {preset}
                </button>
              ))}
            </div>

            <div className="space-y-3 max-h-72 overflow-y-auto">
              {qaHistory.map((item, idx) => (
                <div key={idx} className="rounded-xl border p-3.5 space-y-2 bg-muted/20">
                  <p className="text-xs font-semibold text-blue-600 dark:text-blue-400">Q: {item.question}</p>
                  <p className="text-xs leading-relaxed">{item.answer}</p>
                  <div className="flex items-center gap-2 text-[10px] text-muted-foreground">
                    <Badge variant="outline" className="text-[10px] text-emerald-600">
                      Grounded Only
                    </Badge>
                    <span>Cited keys: {Object.keys(item.cited_metrics ?? {}).join(', ') || 'summary'}</span>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Explicit Formula Scenario Simulator */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <SlidersHorizontal className="size-4 text-indigo-600" /> What-If Scenario Simulator
            </CardTitle>
            <CardDescription>
              Deterministic percentage adjustment over observed revenue and expenses.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-1">
                <div className="flex justify-between text-xs font-semibold">
                  <span>Revenue Shift</span>
                  <span>{revDelta > 0 ? `+${revDelta}%` : `${revDelta}%`}</span>
                </div>
                <input
                  aria-label="Revenue change percentage"
                  type="range"
                  min={-50}
                  max={100}
                  step={5}
                  value={revDelta}
                  onChange={(e) => setRevDelta(Number(e.target.value))}
                  className="w-full accent-blue-600"
                />
              </div>
              <div className="space-y-1">
                <div className="flex justify-between text-xs font-semibold">
                  <span>Expense Shift</span>
                  <span>{expDelta > 0 ? `+${expDelta}%` : `${expDelta}%`}</span>
                </div>
                <input
                  aria-label="Expense change percentage"
                  type="range"
                  min={-50}
                  max={100}
                  step={5}
                  value={expDelta}
                  onChange={(e) => setExpDelta(Number(e.target.value))}
                  className="w-full accent-indigo-600"
                />
              </div>
            </div>

            <Button size="sm" variant="outline" onClick={() => scenMut.mutate()} disabled={scenMut.isPending}>
              {scenMut.isPending ? 'Computing...' : 'Recalculate Scenario Impact'}
            </Button>

            {scenario && (
              <div className="space-y-3">
                <div className="grid grid-cols-3 gap-2 text-xs">
                  <div className="rounded-lg border p-2.5">
                    <div className="text-muted-foreground">Projected Revenue</div>
                    <div className="font-bold text-sm mt-0.5">{formatNumber(scenario.projected.revenue, 0)}</div>
                    <div className="text-[11px] text-blue-600">
                      {scenario.deltas.revenue_delta >= 0 ? '+' : ''}
                      {formatNumber(scenario.deltas.revenue_delta, 0)}
                    </div>
                  </div>
                  <div className="rounded-lg border p-2.5">
                    <div className="text-muted-foreground">Projected Profit</div>
                    <div className="font-bold text-sm mt-0.5">{formatNumber(scenario.projected.profit, 0)}</div>
                    <div className="text-[11px] text-emerald-600">
                      {scenario.deltas.profit_delta >= 0 ? '+' : ''}
                      {formatNumber(scenario.deltas.profit_delta, 0)}
                    </div>
                  </div>
                  <div className="rounded-lg border p-2.5">
                    <div className="text-muted-foreground">Projected Margin</div>
                    <div className="font-bold text-sm mt-0.5">
                      {(scenario.projected?.margin_pct ?? 0).toFixed(1)}%
                    </div>
                    <div className="text-[11px] text-muted-foreground">
                      Base: {(scenario.baseline?.margin_pct ?? 0).toFixed(1)}%
                    </div>
                  </div>
                </div>

                {scenario.forecast_series.length > 0 && (
                  <div className="h-[180px] w-full min-w-0">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={scenario.forecast_series}>
                        <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                        <XAxis dataKey="month" tick={{ fontSize: 10 }} />
                        <YAxis tick={{ fontSize: 10 }} />
                        <Tooltip formatter={(val) => formatNumber(Number(val), 0)} />
                        <Legend />
                        <Bar dataKey="baseline_forecast" fill="#94a3b8" name="Baseline Forecast" />
                        <Bar dataKey="scenario_forecast" fill="#2563eb" name="Scenario Forecast" />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                )}

                <p className="text-[11px] text-muted-foreground">{scenario.formula_note}</p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
