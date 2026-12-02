import { client } from '@/client/client.gen'
import * as sdk from '@/client/sdk.gen'
import type {
  AskQuestionResponse,
  AuditLogOut,
  DatasetDetailOut,
  DatasetOut,
  DatasetPreviewOut,
  DatasetProfileOut,
  PlanRequest,
  PlanResponse,
  RegistryNodeOut,
  RunResultsOut,
  RuntimeSettingsOut,
  RuntimeSettingsUpdate,
  ScenarioRequest,
  ShareLinkResponse,
  TokenResponse,
  UserOut,
  UserRoleUpdate,
  WorkflowRunOut,
  WorkflowSpecInput,
  WorkflowValidateResponse,
} from '@/client/types.gen'
import { useAppStore } from '@/store/useAppStore'

export const API_BASE = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, '') || ''

client.setConfig({
  baseUrl: API_BASE,
  auth: () => useAppStore.getState().accessToken ?? '',
})

export class ApiError extends Error {
  status: number
  detail: unknown

  constructor(message: string, status: number, detail?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

function extractErrorMessage(err: unknown, fallback = 'Request failed'): string {
  if (!err || typeof err !== 'object') return fallback
  const e = err as Record<string, unknown>
  if (typeof e.detail === 'string') return e.detail
  if (e.detail && typeof e.detail === 'object') {
    const d = e.detail as Record<string, unknown>
    if (typeof d.message === 'string') {
      if (Array.isArray(d.errors)) {
        return `${d.message}: ${d.errors.join('; ')}`
      }
      return d.message
    }
  }
  if (Array.isArray(e.detail) && e.detail.length > 0) {
    const first = e.detail[0] as Record<string, unknown>
    if (typeof first?.msg === 'string') return first.msg
  }
  if (typeof e.message === 'string') return e.message
  return fallback
}

let refreshPromise: Promise<string | null> | null = null

async function tryRefreshAccessToken(): Promise<string | null> {
  if (refreshPromise) return refreshPromise
  refreshPromise = (async () => {
    const { refreshToken, setTokens, logout } = useAppStore.getState()
    if (!refreshToken) return null
    try {
      const res = await sdk.refreshTokenApiAuthRefreshPost({
        body: { refresh_token: refreshToken },
      })
      if (res.data) {
        setTokens(res.data.access_token, res.data.refresh_token)
        return res.data.access_token
      }
      logout()
      return null
    } catch {
      logout()
      return null
    } finally {
      refreshPromise = null
    }
  })()
  return refreshPromise
}

async function callWithAuth<T>(
  fn: () => Promise<{ data?: T; error?: unknown; response: Response }>,
  allowRefresh = true,
): Promise<T> {
  const res = await fn()
  if (res.data !== undefined) return res.data

  if (res.response?.status === 401 && allowRefresh && useAppStore.getState().refreshToken) {
    const newToken = await tryRefreshAccessToken()
    if (newToken) {
      return callWithAuth(fn, false)
    }
  }
  throw new ApiError(
    extractErrorMessage(res.error, `HTTP ${res.response?.status ?? 500}`),
    res.response?.status ?? 500,
    res.error,
  )
}

export interface AnalyticsResultsPayload {
  kpis?: Record<string, string | number | undefined>
  monthly_series?: Array<{
    month: string
    date: string
    value: number
    cumulative?: number
    orders?: number
  }>
  product_breakdown?: Array<{
    name: string
    revenue: number
    cost: number
    profit: number
    orders: number
    revenue_share_pct: number
  }>
  region_breakdown?: Array<{
    name: string
    revenue: number
    cost: number
    profit: number
    orders: number
    revenue_share_pct: number
  }>
  product_column?: string
  region_column?: string
  scatter_points?: Array<{
    x: number
    y: number
    label?: string
  }>
  scatter_axes?: { x_label: string; y_label: string }
  correlations?: {
    columns: string[]
    matrix: Record<string, Record<string, number>>
  }
  trends?: {
    linear_slope_per_month?: number
    yoy_growth_pct?: number | null
    recent_3m_momentum_pct?: number
    best_calendar_month?: string | null
    worst_calendar_month?: string | null
    seasonality_index?: Record<string, number>
  }
  forecast?: {
    validation_method?: string
    origins?: number
    horizon?: number
    best_model?: string
    residual_rmse?: number
    empirical_coverage_pct?: number | null
    model_comparison?: Record<
      string,
      { MAE: number; RMSE: number; MAPE: number; eval_points: number }
    >
    forecast_points?: Array<{
      month: string
      date: string
      forecast: number
      lower_95: number
      upper_95: number
    }>
    model_forecasts?: Record<string, number[]>
    forecast_total?: number
  }
  risk?: {
    anomaly_count?: number
    anomalies?: Array<{
      month: string
      value: number
      z_score: number
      type: string
      severity: string
      explanation: string
    }>
    volatility?: {
      std_dev?: number
      coeff_of_variation_pct?: number
      max_drawdown_pct?: number
    }
  }
  customer_segments?: {
    method?: string
    customer_count?: number
    segments?: Array<{
      segment: string
      customers: number
      customer_share_pct: number
      avg_recency_days: number
      avg_frequency: number
      avg_monetary: number
      total_revenue: number
      revenue_share_pct: number
    }>
  }
  retention?: {
    total_customers?: number
    churn_rate_pct?: number | null
    active_rate_pct?: number | null
    avg_tenure_months?: number | null
    repeat_customer_rate_pct?: number | null
    cohort_retention?: Array<{ cohort: string; count: number; rate_pct: number }>
  }
  recommendations?: Array<{
    title: string
    detail: string
    metric_cited: string
    priority: string
  }>
  charts_config?: Array<{ id: string; title: string; path?: string }>
  execution_log?: string[]
  warnings?: string[]
  disclaimer?: string
  applied_filters?: Record<string, string | null | undefined>
}

export interface ScenarioResult {
  inputs: { revenue_change_pct: number; expense_change_pct: number }
  baseline: {
    revenue: number
    cost: number
    profit: number
    profit_margin_pct: number
    forecast_total: number
  }
  projected: {
    revenue: number
    cost: number
    profit: number
    profit_margin_pct: number
    forecast_total: number
  }
  deltas: {
    revenue_delta: number
    cost_delta: number
    profit_delta: number
    forecast_delta: number
  }
  forecast_series: Array<{
    month: string
    baseline_forecast: number
    projected_forecast: number
  }>
  formula_note: string
}

export interface SharedSnapshot {
  run_id: string
  dataset_name: string
  planner_used: string
  spec: { nodes: string[]; edges: string[][] }
  status: string
  completed_at?: string | null
  results: AnalyticsResultsPayload
}

export const api = {
  async login(email: string, password: string): Promise<{ tokens: TokenResponse; user: UserOut }> {
    const tokens = await callWithAuth(
      () => sdk.loginApiAuthLoginPost({ body: { email, password } }),
      false,
    )
    useAppStore.getState().setTokens(tokens.access_token, tokens.refresh_token)
    const user = await callWithAuth(() => sdk.getMeApiMeGet(), false)
    useAppStore.getState().setAuth(tokens.access_token, tokens.refresh_token, user)
    return { tokens, user }
  },

  async register(email: string, fullName: string, password: string): Promise<UserOut> {
    return callWithAuth(
      () =>
        sdk.registerApiAuthRegisterPost({
          body: { email, full_name: fullName, password },
        }),
      false,
    )
  },

  async getMe(): Promise<UserOut> {
    return callWithAuth(() => sdk.getMeApiMeGet())
  },

  async listDatasets(search?: string): Promise<DatasetOut[]> {
    return callWithAuth(() =>
      sdk.listDatasetsApiDatasetsGet({ query: search ? { search } : undefined }),
    )
  },

  async getDataset(id: string): Promise<DatasetDetailOut> {
    return callWithAuth(() => sdk.getDatasetApiDatasetsDatasetIdGet({ path: { dataset_id: id } }))
  },

  async uploadDataset(
    file: File,
    name?: string,
    description?: string,
    isSynthetic = false,
  ): Promise<DatasetDetailOut> {
    return callWithAuth(() =>
      sdk.uploadDatasetApiDatasetsPost({
        body: {
          file,
          name: name || null,
          description: description || null,
          is_synthetic: isSynthetic,
        },
      }),
    )
  },

  async deleteDataset(id: string): Promise<void> {
    const res = await sdk.deleteDatasetApiDatasetsDatasetIdDelete({ path: { dataset_id: id } })
    if (res.error) {
      throw new ApiError(extractErrorMessage(res.error, 'Delete failed'), res.response?.status ?? 500)
    }
  },

  async previewDataset(id: string, offset = 0, limit = 50): Promise<DatasetPreviewOut> {
    return callWithAuth(() =>
      sdk.previewDatasetApiDatasetsDatasetIdPreviewGet({
        path: { dataset_id: id },
        query: { offset, limit },
      }),
    )
  },

  async updateColumnMapping(
    id: string,
    columnMapping: Record<string, string>,
  ): Promise<DatasetProfileOut> {
    return callWithAuth(() =>
      sdk.updateColumnMappingApiDatasetsDatasetIdColumnMappingPut({
        path: { dataset_id: id },
        body: { column_mapping: columnMapping },
      }),
    )
  },

  async planWorkflow(id: string, body: PlanRequest): Promise<PlanResponse> {
    return callWithAuth(() =>
      sdk.planDatasetWorkflowApiDatasetsDatasetIdPlanPost({
        path: { dataset_id: id },
        body,
      }),
    )
  },

  async getWorkflowRegistry(): Promise<RegistryNodeOut[]> {
    return callWithAuth(() => sdk.getWorkflowRegistryApiWorkflowsRegistryGet())
  },

  async validateWorkflow(spec: WorkflowSpecInput): Promise<WorkflowValidateResponse> {
    return callWithAuth(() =>
      sdk.validateWorkflowSpecApiWorkflowsValidatePost({ body: spec }),
    )
  },

  async startRun(body: {
    dataset_id: string
    spec: WorkflowSpecInput
    horizon: number
    planner_used: string
  }): Promise<WorkflowRunOut> {
    return callWithAuth(() => sdk.startRunApiRunsPost({ body }))
  },

  async listRuns(): Promise<WorkflowRunOut[]> {
    return callWithAuth(() => sdk.listRunsApiRunsGet())
  },

  async getRun(runId: string): Promise<WorkflowRunOut> {
    return callWithAuth(() => sdk.getRunApiRunsRunIdGet({ path: { run_id: runId } }))
  },

  async cancelRun(runId: string): Promise<WorkflowRunOut> {
    return callWithAuth(() => sdk.cancelRunApiRunsRunIdCancelPost({ path: { run_id: runId } }))
  },

  async getRunResults(
    runId: string,
    filters?: { start_date?: string; end_date?: string; product?: string; region?: string },
  ): Promise<RunResultsOut> {
    return callWithAuth(() =>
      sdk.getRunResultsApiRunsRunIdResultsGet({
        path: { run_id: runId },
        query: filters,
      }),
    )
  },

  async askRunQuestion(runId: string, question: string): Promise<AskQuestionResponse> {
    return callWithAuth(() =>
      sdk.askRunQuestionApiRunsRunIdAskPost({
        path: { run_id: runId },
        body: { question },
      }),
    )
  },

  async simulateScenario(runId: string, payload: ScenarioRequest): Promise<ScenarioResult> {
    const raw = await callWithAuth(() =>
      sdk.runScenarioSimulationApiRunsRunIdScenarioPost({
        path: { run_id: runId },
        body: payload,
      }),
    )
    return raw as unknown as ScenarioResult
  },

  async createShareLink(runId: string): Promise<ShareLinkResponse> {
    return callWithAuth(() => sdk.createShareLinkApiRunsRunIdSharePost({ path: { run_id: runId } }))
  },

  async getSharedSnapshot(token: string): Promise<SharedSnapshot> {
    const raw = await callWithAuth(
      () => sdk.getSharedRunSnapshotApiShareTokenGet({ path: { token } }),
      false,
    )
    return raw as unknown as SharedSnapshot
  },

  async getSettings(): Promise<RuntimeSettingsOut> {
    return callWithAuth(() => sdk.getRuntimeSettingsApiAdminSettingsGet())
  },

  async updateSettings(payload: RuntimeSettingsUpdate): Promise<RuntimeSettingsOut> {
    return callWithAuth(() =>
      sdk.updateRuntimeSettingsApiAdminSettingsPut({ body: payload }),
    )
  },

  async listUsers(): Promise<UserOut[]> {
    return callWithAuth(() => sdk.listUsersApiAdminUsersGet())
  },

  async updateUserRole(userId: string, payload: UserRoleUpdate): Promise<UserOut> {
    return callWithAuth(() =>
      sdk.updateUserRoleApiAdminUsersUserIdPatch({
        path: { user_id: userId },
        body: payload,
      }),
    )
  },

  async listAuditLogs(limit = 100): Promise<AuditLogOut[]> {
    return callWithAuth(() =>
      sdk.listAuditLogsApiAdminAuditLogsGet({ query: { limit } }),
    )
  },

  getSseUrl(runId: string): string {
    const token = encodeURIComponent(useAppStore.getState().accessToken ?? '')
    return `${API_BASE}/api/runs/${encodeURIComponent(runId)}/events?token=${token}`
  },

  getChartUrl(runId: string, chartId: string): string {
    const token = encodeURIComponent(useAppStore.getState().accessToken ?? '')
    return `${API_BASE}/api/runs/${encodeURIComponent(runId)}/charts/${encodeURIComponent(chartId)}?token=${token}`
  },

  getReportUrl(runId: string, format: 'pdf' | 'xlsx' | 'html'): string {
    const token = encodeURIComponent(useAppStore.getState().accessToken ?? '')
    return `${API_BASE}/api/runs/${encodeURIComponent(runId)}/report?format=${format}&token=${token}`
  },
}
