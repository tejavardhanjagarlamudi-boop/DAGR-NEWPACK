import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { AlertTriangle, ShieldAlert, Users } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import type { AnalyticsResultsPayload } from '@/lib/api'
import { formatNumber } from '@/lib/format'

interface RiskAndCustomersTabProps {
  results: AnalyticsResultsPayload
}

export function RiskAndCustomersTab({ results }: RiskAndCustomersTabProps) {
  const risk = results.risk
  const segments = results.customer_segments
  const retention = results.retention

  return (
    <div className="space-y-6">
      {/* Risk & Anomaly Screening */}
      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <CardTitle className="text-lg flex items-center gap-2">
                <ShieldAlert className="size-4 text-amber-600" />
                Volatility &amp; Anomaly Screening (Z-Score)
              </CardTitle>
              <CardDescription>
                Flags historical months where metric movement exceeds 2.0 standard deviations from the rolling distribution.
              </CardDescription>
            </div>
            {risk?.volatility && (
              <div className="flex flex-wrap gap-2 text-xs">
                <Badge variant="outline">
                  Coeff. of Variation: {risk.volatility.coeff_of_variation_pct ?? 0}%
                </Badge>
                <Badge variant="outline">
                  Max Drawdown: {risk.volatility.max_drawdown_pct ?? 0}%
                </Badge>
              </div>
            )}
          </div>
        </CardHeader>
        <CardContent>
          {!risk ? (
            <p className="text-sm text-muted-foreground">Risk screening node was not included in this workflow.</p>
          ) : (risk.anomalies?.length ?? 0) === 0 ? (
            <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/5 p-4 text-sm text-emerald-700 dark:text-emerald-300">
              No anomalous months detected (|z| &gt; 2.0). Series volatility stays within historical bands.
            </div>
          ) : (
            <div className="space-y-2.5">
              {risk.anomalies!.map((a) => (
                <div
                  key={`${a.month}-${a.z_score}`}
                  className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 rounded-xl border border-amber-500/30 bg-amber-500/5 p-3.5"
                >
                  <div className="flex items-start gap-2.5">
                    <AlertTriangle className="size-4 text-amber-600 shrink-0 mt-0.5" />
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs font-bold">{a.month}</span>
                        <Badge variant={a.severity === 'high' ? 'destructive' : 'secondary'} className="text-[10px] uppercase">
                          {a.severity} · {a.type}
                        </Badge>
                      </div>
                      <p className="text-xs text-muted-foreground mt-1">{a.explanation}</p>
                    </div>
                  </div>
                  <div className="font-mono text-xs font-semibold shrink-0">
                    Value: {formatNumber(a.value, 0)} (z={a.z_score > 0 ? `+${a.z_score}` : a.z_score})
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Customer Segmentation & Retention */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <Users className="size-4 text-pink-600" />
              Customer RFM / KMeans Segmentation
            </CardTitle>
            <CardDescription>
              {segments?.method
                ? `Method: ${segments.method} · ${formatNumber(segments.total_customers)} customers`
                : 'Runs when dataset maps customer_id columns'}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {!segments?.segments?.length ? (
              <p className="text-sm text-muted-foreground py-6 text-center">
                No customer segmentation data produced for this dataset shape.
              </p>
            ) : (
              <>
                <div className="h-[220px] w-full min-w-0">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={segments.segments}>
                      <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                      <XAxis dataKey="segment" tick={{ fontSize: 10 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip formatter={(val) => formatNumber(Number(val), 0)} />
                      <Bar dataKey="total_revenue" fill="#db2777" name="Segment Revenue" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead className="border-b text-muted-foreground">
                      <tr>
                        <th className="py-1.5 text-left">Segment</th>
                        <th className="py-1.5 text-right">Customers</th>
                        <th className="py-1.5 text-right">Rev Share</th>
                        <th className="py-1.5 text-right">Avg Spend</th>
                      </tr>
                    </thead>
                    <tbody>
                      {segments.segments.map((s) => (
                        <tr key={s.segment} className="border-b last:border-0">
                          <td className="py-1.5 font-medium">{s.segment}</td>
                          <td className="py-1.5 text-right">{formatNumber(s.customer_count)}</td>
                          <td className="py-1.5 text-right">{s.revenue_share_pct}%</td>
                          <td className="py-1.5 text-right">{formatNumber(s.avg_monetary, 0)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Customer Retention &amp; Cohort Analysis</CardTitle>
            <CardDescription>Observed repeat purchasing, inactivity &gt;90d, and cohort curves</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {!retention ? (
              <p className="text-sm text-muted-foreground py-6 text-center">
                No retention data computed for this dataset shape.
              </p>
            ) : (
              <>
                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-xl border p-3 bg-muted/20">
                    <div className="text-xs text-muted-foreground">Total Customers</div>
                    <div className="text-xl font-bold mt-0.5">{formatNumber(retention.total_customers)}</div>
                  </div>
                  <div className="rounded-xl border p-3 bg-muted/20">
                    <div className="text-xs text-muted-foreground">Repeat Customer Rate</div>
                    <div className="text-xl font-bold mt-0.5">
                      {retention.repeat_rate_pct !== undefined ? `${retention.repeat_rate_pct}%` : 'N/A'}
                    </div>
                  </div>
                  <div className="rounded-xl border p-3 bg-muted/20">
                    <div className="text-xs text-muted-foreground">Avg Orders / Customer</div>
                    <div className="text-xl font-bold mt-0.5">
                      {retention.avg_orders_per_customer !== undefined
                        ? retention.avg_orders_per_customer
                        : 'N/A'}
                    </div>
                  </div>
                  <div className="rounded-xl border p-3 bg-muted/20">
                    <div className="text-xs text-muted-foreground">Inactive &gt; 90 Days</div>
                    <div className="text-xl font-bold mt-0.5">
                      {formatNumber(retention.inactive_over_90d_count)}
                    </div>
                  </div>
                </div>
                {retention.cohorts && retention.cohorts.length > 0 && (
                  <div className="overflow-x-auto">
                    <table className="w-full text-xs">
                      <thead className="border-b text-muted-foreground">
                        <tr>
                          <th className="py-1.5 text-left">Cohort</th>
                          <th className="py-1.5 text-right">Size</th>
                          <th className="py-1.5 text-right">M+1</th>
                          <th className="py-1.5 text-right">M+2</th>
                          <th className="py-1.5 text-right">M+3</th>
                        </tr>
                      </thead>
                      <tbody>
                        {retention.cohorts.map((c) => (
                          <tr key={c.cohort} className="border-b last:border-0">
                            <td className="py-1.5 font-mono">{c.cohort}</td>
                            <td className="py-1.5 text-right">{c.size}</td>
                            <td className="py-1.5 text-right">
                              {c.retention_pct?.m1 !== undefined ? `${c.retention_pct.m1}%` : '—'}
                            </td>
                            <td className="py-1.5 text-right">
                              {c.retention_pct?.m2 !== undefined ? `${c.retention_pct.m2}%` : '—'}
                            </td>
                            <td className="py-1.5 text-right">
                              {c.retention_pct?.m3 !== undefined ? `${c.retention_pct.m3}%` : '—'}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
