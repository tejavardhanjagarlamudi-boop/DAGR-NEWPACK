import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import * as Tabs from '@radix-ui/react-tabs'
import { BarChart3, Lock, Mail, ShieldCheck, User as UserIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { api, ApiError } from '@/lib/api'
import { useAppStore } from '@/store/useAppStore'

export function AuthPage() {
  const navigate = useNavigate()
  const addToast = useAppStore((s) => s.addToast)
  const [tab, setTab] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [loading, setLoading] = useState(false)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)

  const handleLogin = async (e: FormEvent) => {
    e.preventDefault()
    setErrorMsg(null)
    setLoading(true)
    try {
      const { user } = await api.login(email.trim(), password)
      addToast({
        title: `Welcome back, ${user.full_name}`,
        description: `Signed in as ${user.role}`,
        variant: 'success',
      })
      navigate('/')
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : 'Unable to sign in.')
    } finally {
      setLoading(false)
    }
  }

  const handleRegister = async (e: FormEvent) => {
    e.preventDefault()
    setErrorMsg(null)
    setLoading(true)
    try {
      await api.register(email.trim(), fullName.trim(), password)
      const { user } = await api.login(email.trim(), password)
      addToast({
        title: 'Account created',
        description: `Signed in with role: ${user.role}`,
        variant: 'success',
      })
      navigate('/')
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : 'Unable to register account.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-50 via-blue-50/40 to-indigo-50/50 dark:from-slate-950 dark:via-slate-900 dark:to-slate-950 p-4">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center space-y-2">
          <div className="mx-auto size-12 rounded-2xl bg-gradient-to-br from-blue-600 to-indigo-600 text-white flex items-center justify-center shadow-md">
            <BarChart3 className="size-6" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight">Aetheris BI Platform</h1>
          <p className="text-sm text-muted-foreground">
            Intelligent Business Analytics &amp; LangGraph Predictive Workflows
          </p>
        </div>

        <Card className="shadow-xl border-border/70">
          <CardHeader className="pb-4">
            <CardTitle className="text-lg">Workspace Access</CardTitle>
            <CardDescription>
              Sign in or register to upload datasets, plan DAG pipelines, and explore forecasts.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Tabs.Root value={tab} onValueChange={(v) => { setErrorMsg(null); setTab(v as 'login' | 'register') }}>
              <Tabs.List className="grid grid-cols-2 rounded-lg bg-muted p-1 mb-5">
                <Tabs.Trigger
                  value="login"
                  className="rounded-md py-1.5 text-sm font-medium text-muted-foreground hover:text-foreground transition-all data-[state=active]:bg-background data-[state=active]:text-foreground data-[state=active]:shadow-sm"
                >
                  Sign In
                </Tabs.Trigger>
                <Tabs.Trigger
                  value="register"
                  className="rounded-md py-1.5 text-sm font-medium text-muted-foreground hover:text-foreground transition-all data-[state=active]:bg-background data-[state=active]:text-foreground data-[state=active]:shadow-sm"
                >
                  Create Account
                </Tabs.Trigger>
              </Tabs.List>

              {errorMsg && (
                <div className="mb-4 rounded-lg border border-destructive/40 bg-destructive/10 px-3 py-2 text-xs text-destructive font-medium">
                  {errorMsg}
                </div>
              )}

              <Tabs.Content value="login">
                <form onSubmit={handleLogin} className="space-y-4">
                  <div className="space-y-1.5">
                    <label htmlFor="login-email" className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                      Email
                    </label>
                    <div className="relative">
                      <Mail className="size-4 text-muted-foreground absolute left-3 top-3" />
                      <input
                        id="login-email"
                        type="email"
                        required
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        placeholder="analyst@company.com"
                        className="w-full rounded-lg border bg-background pl-9 pr-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                      />
                    </div>
                  </div>
                  <div className="space-y-1.5">
                    <label htmlFor="login-password" className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                      Password
                    </label>
                    <div className="relative">
                      <Lock className="size-4 text-muted-foreground absolute left-3 top-3" />
                      <input
                        id="login-password"
                        type="password"
                        required
                        minLength={8}
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        placeholder="••••••••"
                        className="w-full rounded-lg border bg-background pl-9 pr-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                      />
                    </div>
                  </div>
                  <Button type="submit" variant="brand" className="w-full" disabled={loading}>
                    {loading ? 'Signing in...' : 'Sign In'}
                  </Button>
                </form>
              </Tabs.Content>

              <Tabs.Content value="register">
                <form onSubmit={handleRegister} className="space-y-4">
                  <div className="space-y-1.5">
                    <label htmlFor="reg-name" className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                      Full Name
                    </label>
                    <div className="relative">
                      <UserIcon className="size-4 text-muted-foreground absolute left-3 top-3" />
                      <input
                        id="reg-name"
                        type="text"
                        required
                        minLength={2}
                        value={fullName}
                        onChange={(e) => setFullName(e.target.value)}
                        placeholder="Priya Nair"
                        className="w-full rounded-lg border bg-background pl-9 pr-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                      />
                    </div>
                  </div>
                  <div className="space-y-1.5">
                    <label htmlFor="reg-email" className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                      Work Email
                    </label>
                    <div className="relative">
                      <Mail className="size-4 text-muted-foreground absolute left-3 top-3" />
                      <input
                        id="reg-email"
                        type="email"
                        required
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        placeholder="priya@company.com"
                        className="w-full rounded-lg border bg-background pl-9 pr-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                      />
                    </div>
                  </div>
                  <div className="space-y-1.5">
                    <label htmlFor="reg-password" className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                      Password (min 8 chars)
                    </label>
                    <div className="relative">
                      <Lock className="size-4 text-muted-foreground absolute left-3 top-3" />
                      <input
                        id="reg-password"
                        type="password"
                        required
                        minLength={8}
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        placeholder="••••••••"
                        className="w-full rounded-lg border bg-background pl-9 pr-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                      />
                    </div>
                  </div>
                  <Button type="submit" variant="brand" className="w-full" disabled={loading}>
                    {loading ? 'Creating account...' : 'Create Account'}
                  </Button>
                </form>
              </Tabs.Content>
            </Tabs.Root>

            <div className="mt-5 pt-4 border-t flex items-start gap-2 text-xs text-muted-foreground">
              <ShieldCheck className="size-4 text-blue-600 shrink-0 mt-0.5" />
              <span>
                Metadata-only AI planning: raw rows stay inside the verified Python analytics engine and never leave in LLM prompts.
              </span>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
