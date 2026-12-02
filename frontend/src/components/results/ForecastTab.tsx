import { useMemo, useState } from 'react'
import {
  Area,
  Bar,
  BarChart,
  Brush,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { AlertCircle, CheckCircle2, Info, TrendingUp } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import type { AnalyticsResultsPayload } from '@/lib/api'
import { formatNumber } from '@/lib/format'

interface ForecastTabProps {
  results: AnalyticsResultsPayload
}

interface CombinedPoint {
  month: string
  actual?: number | null
  forecast?: number | null
  lower_95?: number | null
  band_width?: number | null
}

export function ForecastTab({ results }: ForecastTabProps) {
  const forecast = results.forecast
  const monthly = useMemo(() => results.monthly_series ?? [], [results.monthly_series])
  const modelNames = Object.keys(forecast?.model_comparison ?? {})
  const bestModel = forecast?.best_model ?? modelNames[0] ?? ''
  const [selectedModel, setSelectedModel] = useState<string>(bestModel)

  const activeModel = selectedModel && forecast?.model_forecasts?.[selectedModel]
    ? selectedModel
    : bestModel

  const combinedData = useMemo<CombinedPoint[]>(() => {
    const actualPts: CombinedPoint[] = monthly.map((m) => ({
      month: m.month,
      actual: m.value,
      forecast: null,
      lower_95: null,
      band_width: null,
    }))

    const pts = forecast?.forecast_points ?? []
    const altCurve = activeModel ? forecast?.model_forecasts?.[activeModel] : undefined
    const fcPts: CombinedPoint[] = pts.map((p, idx) => {
      const pred = altCurve && altCurve[idx] !== undefined ? altCurve[idx] : p.forecast
      const isWinner = activeModel === forecast?.best_model
      const lo = isWinner ? p.lower_95 : null
      const hi = isWinner ? p.upper_95 : null
      return {
        month: p.month,
        actual: null,
        forecast: pred,
        lower_95: lo,
        band_width: lo !== null && hi !== null ? Math.max(0, hi - lo) : null,
      }
    })
    return [...actualPts, ...fcPts]
  }, [monthly, forecast, activeModel])

  const comparisonData = useMemo(() => {
    const comp = forecast?.model_comparison ?? {}
    return Object.entries(comp).map(([name, m]) => ({
      name,
      MAE: m.MAE,
      RMSE: m.RMSE,
      MAPE: m.MAPE,
      eval_points: m.eval_points,
    }))
  }, [forecast])

  if (!forecast || !forecast.forecast_points?.length) {
    return (
      <Card>
        <CardContent className="py-10 text-center text-sm text-muted-foreground">
          Forecast output was not produced for this run or insufficient monthly data exists.
        </CardContent>
      </Card>
    )
  }

  const boundaryMonth = monthly.length > 0 ? monthly[monthly.length - 1].month : undefined
  const activeMetrics = forecast.model_comparison?.[activeModel]

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <CardTitle className="text-lg flex items-center gap-2">
                <TrendingUp className="size-4 text-blue-600" />
                Observed Actuals vs. Predictive Forecast
              </CardTitle>
              <Badge variant="default">Winner (lowest MAE): {forecast.best_model}</Badge>
              <Badge variant="outline">Validation: {forecast.validation_method}</Badge>
              {forecast.empirical_coverage_pct !== null &&
                forecast.empirical_coverage_pct !== undefined && (
                  <Badge variant="secondary">
                    95% Interval Coverage: {forecast.empirical_coverage_pct}%
                  </Badge>
                )}
            </div>
            <CardDescription className="mt-1">
              Solid line represents observed historical data. Dashed curve &amp; shaded band represent statistical out-of-sample projections.
            </CardDescription>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {modelNames.map((name) => (
              <Button
                key={name}
                size="sm"
                variant={activeModel === name ? 'default' : 'outline'}
                onClick={() => setSelectedModel(name)}
                className="text-xs h-8"
              >
                {name}
                {name === forecast.best_model ? ' ★' : ''}
              </Button>
            ))}
          </div>
        </CardHeader>

        <CardContent className="space-y-4">
          <div className="h-[360px] w-full min-w-0">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={combinedData} margin={{ top: 10, right: 20, left: 10, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip
                  formatter={(value) => formatNumber(Number(value), 2)}
                />
                <Legend />
                {boundaryMonth && (
                  <ReferenceLine
                    x={boundaryMonth}
                    stroke="#64748b"
                    strokeDasharray="4 4"
                    label={{ value: 'Forecast Boundary', position: 'top', fontSize: 10 }}
                  />
                )}
                <Area
                  type="monotone"
                  dataKey="lower_95"
                  stackId="ci"
                  stroke="none"
                  fill="transparent"
                  legendType="none"
                  name="Lower 95%"
                />
                <Area
                  type="monotone"
                  dataKey="band_width"
                  stackId="ci"
                  stroke="none"
                  fill="#93c5fd"
                  fillOpacity={0.35}
                  name="95% Prediction Band"
                />
                <Line
                  type="monotone"
                  dataKey="actual"
                  stroke="#0f172a"
                  strokeWidth={2.5}
                  dot={{ r: 2.5 }}
                  name="Observed Actuals"
                  connectNulls={false}
                />
                <Line
                  type="monotone"
                  dataKey="forecast"
                  stroke="#2563eb"
                  strokeWidth={2.5}
                  strokeDasharray="6 4"
                  dot={{ r: 3 }}
                  name={`Forecast (${activeModel})`}
                  connectNulls={false}
                />
                <Brush dataKey="month" height={24} stroke="#2563eb" />
              </ComposedChart>
            </ResponsiveContainer>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border bg-muted/30 px-4 py-2.5 text-xs">
            <div className="flex items-center gap-2 text-muted-foreground">
              <Info className="size-4 text-blue-600 shrink-0" />
              <span>
                Forecast horizon: <strong>{forecast.horizon} months</strong> · Projected cumulative total ({forecast.best_model}):{' '}
                <strong>{formatNumber(forecast.forecast_total, 0)}</strong>
              </span>
            </div>
            {activeMetrics && (
              <div className="font-mono text-xs">
                MAE: {formatNumber(activeMetrics.MAE, 2)} · RMSE: {formatNumber(activeMetrics.RMSE, 2)} · MAPE: {activeMetrics.MAPE.toFixed(2)}%
              </div>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Model Comparison BarChart & Table */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Rolling-Origin Validation Error (MAE vs RMSE)</CardTitle>
            <CardDescription>Lower validation error indicates better out-of-sample generalization.</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-[260px] w-full min-w-0">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={comparisonData}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                  <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(value) => formatNumber(Number(value), 2)} />
                  <Legend />
                  <Bar dataKey="MAE" fill="#2563eb" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="RMSE" fill="#7c3aed" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Monthly Forecast Schedule &amp; Metrics</CardTitle>
            <CardDescription>Out-of-sample projections with 95% confidence bounds</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="overflow-x-auto max-h-48">
              <table className="w-full text-xs">
                <thead className="border-b text-muted-foreground">
                  <tr>
                    <th className="py-1.5 text-left">Month</th>
                    <th className="py-1.5 text-right">Point Forecast</th>
                    <th className="py-1.5 text-right">Lower 95%</th>
                    <th className="py-1.5 text-right">Upper 95%</th>
                  </tr>
                </thead>
                <tbody>
                  {forecast.forecast_points.map((pt) => (
                    <tr key={pt.month} className="border-b last:border-0">
                      <td className="py-1.5 font-mono">{pt.month}</td>
                      <td className="py-1.5 text-right font-semibold">{formatNumber(pt.forecast, 2)}</td>
                      <td className="py-1.5 text-right text-muted-foreground">{formatNumber(pt.lower_95, 2)}</td>
                      <td className="py-1.5 text-right text-muted-foreground">{formatNumber(pt.upper_95, 2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-3 flex items-start gap-2 text-[11px] text-muted-foreground">
              {forecast.validation_method === 'baseline_fallback_short_series' ? (
                <AlertCircle className="size-4 text-amber-600 shrink-0 mt-0.5" />
              ) : (
                <CheckCircle2 className="size-4 text-emerald-600 shrink-0 mt-0.5" />
              )}
              <span>{results.disclaimer}</span>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
