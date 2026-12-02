import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { api, type AnalyticsResultsPayload } from '@/lib/api'
import { formatNumber } from '@/lib/format'

interface BreakdownsTabProps {
  runId: string
  results: AnalyticsResultsPayload
  chartsConfig?: Array<{ [key: string]: unknown }>
}

const COLORS = ['#2563eb', '#0d9488', '#7c3aed', '#d97706', '#db2777', '#059669']

export function BreakdownsTab({ runId, results, chartsConfig }: BreakdownsTabProps) {
  const monthly = results.monthly_series ?? []
  const products = results.product_breakdown ?? []
  const regions = results.region_breakdown ?? []
  const scatter = results.scatter_points
  const scatterPts = scatter?.points ?? []
  const corr = results.correlation_matrix
  const charts = (chartsConfig as Array<{ id: string; title: string }> | undefined) ?? results.charts_config ?? []

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Product / Category Revenue & Profit */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">
              Top {results.product_column ?? 'Products / Categories'}
            </CardTitle>
            <CardDescription>Observed revenue and profit contribution</CardDescription>
          </CardHeader>
          <CardContent>
            {products.length === 0 ? (
              <p className="text-sm text-muted-foreground py-8 text-center">No category breakdown available.</p>
            ) : (
              <div className="h-[280px] w-full min-w-0">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={products.slice(0, 8)} layout="vertical" margin={{ left: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                    <XAxis type="number" tick={{ fontSize: 11 }} />
                    <YAxis dataKey="name" type="category" width={100} tick={{ fontSize: 11 }} />
                    <Tooltip formatter={(val) => formatNumber(Number(val), 0)} />
                    <Legend />
                    <Bar dataKey="revenue" fill="#2563eb" name="Revenue" radius={[0, 4, 4, 0]} />
                    <Bar dataKey="profit" fill="#10b981" name="Profit" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Regional Share Donut */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">
              {results.region_column ?? 'Regional'} Revenue Share
            </CardTitle>
            <CardDescription>Proportion of observed revenue across segments</CardDescription>
          </CardHeader>
          <CardContent>
            {regions.length === 0 ? (
              <p className="text-sm text-muted-foreground py-8 text-center">No region breakdown available.</p>
            ) : (
              <div className="h-[280px] w-full min-w-0">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={regions}
                      dataKey="revenue"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      innerRadius={60}
                      outerRadius={95}
                      paddingAngle={3}
                    >
                      {regions.map((r, i) => (
                        <Cell key={r.name} fill={COLORS[i % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip formatter={(val) => formatNumber(Number(val), 0)} />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Cumulative Trajectory Area Chart */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Cumulative vs Monthly Performance</CardTitle>
            <CardDescription>Cumulative trajectory across observed historical periods</CardDescription>
          </CardHeader>
          <CardContent>
            {monthly.length === 0 ? (
              <p className="text-sm text-muted-foreground py-8 text-center">No monthly series available.</p>
            ) : (
              <div className="h-[260px] w-full min-w-0">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={monthly}>
                    <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                    <XAxis dataKey="month" tick={{ fontSize: 10 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip formatter={(val) => formatNumber(Number(val), 0)} />
                    <Legend />
                    <Area
                      type="monotone"
                      dataKey="cumulative"
                      stroke="#7c3aed"
                      fill="#7c3aed"
                      fillOpacity={0.2}
                      name="Cumulative Total"
                    />
                    <Area
                      type="monotone"
                      dataKey="value"
                      stroke="#0d9488"
                      fill="#0d9488"
                      fillOpacity={0.25}
                      name="Monthly Value"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Scatter & Correlation Matrix */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Feature Relationship &amp; Scatter Diagnostics</CardTitle>
            <CardDescription>
              {scatter ? `${scatter.x_label} vs ${scatter.y_label}` : 'Numeric metric dispersion'}
            </CardDescription>
          </CardHeader>
          <CardContent>
            {scatterPts.length === 0 ? (
              <p className="text-sm text-muted-foreground py-8 text-center">No numeric scatter pair detected.</p>
            ) : (
              <div className="h-[260px] w-full min-w-0">
                <ResponsiveContainer width="100%" height="100%">
                  <ScatterChart>
                    <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                    <XAxis type="number" dataKey="x" name={scatter?.x_label ?? 'X'} tick={{ fontSize: 11 }} />
                    <YAxis type="number" dataKey="y" name={scatter?.y_label ?? 'Y'} tick={{ fontSize: 11 }} />
                    <Tooltip formatter={(val) => formatNumber(Number(val), 2)} />
                    <Scatter data={scatterPts.slice(0, 150)} fill="#2563eb" name="Observations" />
                  </ScatterChart>
                </ResponsiveContainer>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Correlation Heatmap Table */}
      {corr && corr.columns?.length > 1 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Pearson Correlation Matrix</CardTitle>
            <CardDescription>Pairwise correlations across detected numeric columns</CardDescription>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b">
                  <th className="py-2 pr-3 text-left">Feature</th>
                  {corr.columns.map((c) => (
                    <th key={c} className="py-2 px-2 text-right font-semibold">
                      {c}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {corr.columns.map((rowCol, rIdx) => (
                  <tr key={rowCol} className="border-b last:border-0">
                    <td className="py-2 pr-3 font-medium">{rowCol}</td>
                    {corr.columns.map((colCol, cIdx) => {
                      const v = corr.values?.[rIdx]?.[cIdx] ?? 0
                      const alpha = Math.min(0.45, Math.abs(v) * 0.4)
                      const bg =
                        v >= 0
                          ? `rgba(37, 99, 235, ${alpha.toFixed(2)})`
                          : `rgba(220, 38, 38, ${alpha.toFixed(2)})`
                      return (
                        <td
                          key={colCol}
                          className="py-2 px-2 text-right font-mono rounded-sm"
                          style={{ backgroundColor: bg }}
                        >
                          {v.toFixed(2)}
                        </td>
                      )
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </CardContent>
        </Card>
      )}

      {/* Server-rendered Static High-Res Charts Preview */}
      {charts.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Publication-Ready Matplotlib PNG Charts (Embedded in PDF)</CardTitle>
            <CardDescription>High-resolution server-rendered visuals matching downloadable reports</CardDescription>
          </CardHeader>
          <CardContent className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {charts.map((ch) => (
              <div key={String(ch.id)} className="rounded-xl border p-3 space-y-2 bg-muted/20">
                <p className="text-xs font-semibold">{String(ch.title ?? ch.id)}</p>
                <img
                  src={api.getChartUrl(runId, String(ch.id))}
                  alt={String(ch.title ?? ch.id)}
                  loading="lazy"
                  className="w-full rounded-lg border bg-white"
                />
              </div>
            ))}
          </CardContent>
        </Card>
      )}
    </div>
  )
}
