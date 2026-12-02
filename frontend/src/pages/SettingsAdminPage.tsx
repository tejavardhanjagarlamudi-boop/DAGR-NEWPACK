import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Moon, Save, Shield, Sun, Users } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { api, ApiError } from '@/lib/api'
import { formatDateTime } from '@/lib/format'
import { useAppStore } from '@/store/useAppStore'

export function SettingsAdminPage() {
  const qc = useQueryClient()
  const { user, theme, toggleTheme, addToast } = useAppStore()
  const isAdmin = user?.role === 'admin'

  const { data: settings } = useQuery({
    queryKey: ['admin-settings'],
    queryFn: () => api.getSettings(),
  })

  const { data: users = [] } = useQuery({
    queryKey: ['admin-users'],
    queryFn: () => api.listUsers(),
    enabled: isAdmin,
  })

  const { data: auditLogs = [] } = useQuery({
    queryKey: ['admin-audit-logs'],
    queryFn: () => api.listAuditLogs(50),
    enabled: isAdmin,
  })

  const [draftProvider, setProvider] = useState<string | null>(null)
  const [draftHorizon, setHorizon] = useState<number | null>(null)
  const provider = draftProvider ?? settings?.llm_provider ?? 'rule_based'
  const horizon = draftHorizon ?? settings?.default_forecast_horizon ?? 6

  const saveSettingsMut = useMutation({
    mutationFn: () =>
      api.updateSettings({
        llm_provider: provider,
        default_forecast_horizon: horizon,
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['admin-settings'] })
      addToast({ title: 'Platform settings saved', variant: 'success' })
    },
    onError: (err) => {
      addToast({
        title: 'Save failed',
        description: err instanceof ApiError ? err.message : 'Admin permission required.',
        variant: 'error',
      })
    },
  })

  const updateUserMut = useMutation({
    mutationFn: (payload: { id: string; role?: 'admin' | 'analyst' | 'viewer'; is_active?: boolean }) =>
      api.updateUserRole(payload.id, { role: payload.role, is_active: payload.is_active }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['admin-users'] })
      qc.invalidateQueries({ queryKey: ['admin-audit-logs'] })
      addToast({ title: 'User role updated', variant: 'success' })
    },
    onError: (err) => {
      addToast({
        title: 'Update failed',
        description: err instanceof ApiError ? err.message : 'Unable to update user.',
        variant: 'error',
      })
    },
  })

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">Settings &amp; Governance</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Configure UI theme, default planner provider &amp; forecast horizon, user RBAC roles, and security audit logs.
        </p>
      </div>

      {/* Appearance & Account Profile */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Appearance &amp; Account</CardTitle>
            <CardDescription>Signed in as {user?.email}</CardDescription>
          </CardHeader>
          <CardContent className="flex items-center justify-between">
            <div className="space-y-1">
              <div className="text-sm font-medium">Interface Theme</div>
              <div className="text-xs text-muted-foreground">
                Current mode: <strong className="capitalize">{theme}</strong> · Role:{' '}
                <Badge variant="outline" className="uppercase text-[10px]">{user?.role}</Badge>
              </div>
            </div>
            <Button variant="outline" size="sm" onClick={toggleTheme} className="gap-2">
              {theme === 'dark' ? <Sun className="size-4" /> : <Moon className="size-4" />}
              Switch to {theme === 'dark' ? 'Light' : 'Dark'}
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Runtime AI &amp; Forecast Defaults</CardTitle>
            <CardDescription>
              Active model: {settings?.llm_model ?? 'deterministic-metadata-planner'} · Max upload:{' '}
              {settings?.max_upload_size_mb ?? 25} MB
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div className="space-y-1">
                <label htmlFor="cfg-provider" className="text-xs font-semibold text-muted-foreground">
                  Default LLM Provider
                </label>
                <select
                  id="cfg-provider"
                  disabled={!isAdmin}
                  value={provider}
                  onChange={(e) => setProvider(e.target.value)}
                  className="w-full rounded-lg border bg-background px-3 py-2 text-sm"
                >
                  {(settings?.available_providers ?? ['rule_based', 'gemini', 'openai', 'anthropic', 'local']).map(
                    (p) => (
                      <option key={p} value={p}>
                        {p}
                      </option>
                    ),
                  )}
                </select>
              </div>
              <div className="space-y-1">
                <label htmlFor="cfg-horizon" className="text-xs font-semibold text-muted-foreground">
                  Default Horizon (Months)
                </label>
                <input
                  id="cfg-horizon"
                  type="number"
                  min={1}
                  max={24}
                  disabled={!isAdmin}
                  value={horizon}
                  onChange={(e) => setHorizon(Number(e.target.value))}
                  className="w-full rounded-lg border bg-background px-3 py-2 text-sm"
                />
              </div>
            </div>
            {isAdmin && (
              <Button
                size="sm"
                className="gap-1.5"
                onClick={() => saveSettingsMut.mutate()}
                disabled={saveSettingsMut.isPending}
              >
                <Save className="size-4" /> Save Runtime Settings
              </Button>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Admin User Management & Audit Logs */}
      {!isAdmin ? (
        <Card>
          <CardContent className="py-8 text-center text-sm text-muted-foreground">
            User role administration and organization audit logs are restricted to <strong>admin</strong> accounts.
          </CardContent>
        </Card>
      ) : (
        <>
          <Card>
            <CardHeader>
              <CardTitle className="text-base flex items-center gap-2">
                <Users className="size-4 text-blue-600" /> Organization Users &amp; RBAC ({users.length})
              </CardTitle>
              <CardDescription>Assign admin, analyst, or read-only viewer roles.</CardDescription>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b text-xs uppercase text-muted-foreground">
                    <th className="py-2 text-left">Name</th>
                    <th className="py-2 text-left">Email</th>
                    <th className="py-2 text-left">Role</th>
                    <th className="py-2 text-left">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u) => (
                    <tr key={u.id} className="border-b last:border-0">
                      <td className="py-2.5 font-medium">{u.full_name}</td>
                      <td className="py-2.5 text-xs text-muted-foreground">{u.email}</td>
                      <td className="py-2.5">
                        <select
                          aria-label={`Role for ${u.email}`}
                          value={u.role}
                          onChange={(e) =>
                            updateUserMut.mutate({ id: u.id, role: e.target.value as 'admin' | 'analyst' | 'viewer' })
                          }
                          className="rounded-lg border bg-background px-2 py-1 text-xs"
                        >
                          <option value="admin">admin</option>
                          <option value="analyst">analyst</option>
                          <option value="viewer">viewer</option>
                        </select>
                      </td>
                      <td className="py-2.5">
                        <Button
                          size="sm"
                          variant={u.is_active ? 'outline' : 'destructive'}
                          onClick={() => updateUserMut.mutate({ id: u.id, is_active: !u.is_active })}
                        >
                          {u.is_active ? 'Active' : 'Disabled'}
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base flex items-center gap-2">
                <Shield className="size-4 text-emerald-600" /> Security &amp; Execution Audit Trail
              </CardTitle>
              <CardDescription>Tamper-evident SHA-256 hashed action records</CardDescription>
            </CardHeader>
            <CardContent className="overflow-x-auto max-h-96">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b text-muted-foreground">
                    <th className="py-2 text-left">Action</th>
                    <th className="py-2 text-left">Actor</th>
                    <th className="py-2 text-left">Resource</th>
                    <th className="py-2 text-left">Payload Hash</th>
                    <th className="py-2 text-left">Timestamp</th>
                  </tr>
                </thead>
                <tbody>
                  {auditLogs.map((log) => (
                    <tr key={log.id} className="border-b last:border-0">
                      <td className="py-2 font-mono font-semibold">{log.action}</td>
                      <td className="py-2 text-muted-foreground">{log.user_email ?? 'system'}</td>
                      <td className="py-2">
                        {log.resource_type} {log.resource_id ? log.resource_id.slice(0, 8) : ''}
                      </td>
                      <td className="py-2 font-mono text-muted-foreground">
                        {log.payload_hash.slice(0, 12)}…
                      </td>
                      <td className="py-2 text-muted-foreground">{formatDateTime(log.created_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  )
}
