import { describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter } from 'react-router-dom'
import type { ReactElement } from 'react'
import { ForecastTab } from '@/components/results/ForecastTab'
import { InsightsAndScenarioTab } from '@/components/results/InsightsAndScenarioTab'
import { AuthPage } from '@/pages/AuthPage'
import { DatasetsPage } from '@/pages/DatasetsPage'
import { DashboardHome } from '@/pages/DashboardHome'
import { api } from '@/lib/api'
import { useAppStore } from '@/store/useAppStore'

function wrap(ui: ReactElement) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('Analytics UI Components', () => {
  it('renders auth form and toggles between sign in and create account', () => {
    useAppStore.getState().logout()
    wrap(<AuthPage />)
    expect(screen.getByText('Workspace Access')).toBeInTheDocument()
    const createTab = screen.getByRole('tab', { name: 'Create Account' })
    fireEvent.mouseDown(createTab, { button: 0 })
    fireEvent.click(createTab)
    expect(screen.getByLabelText(/Full Name/i)).toBeInTheDocument()
  })

  it('renders ForecastTab with winner badge, model switcher, and disclaimer', () => {
    const sampleResults = {
      monthly_series: [
        { month: '2025-01', date: '2025-01-31', value: 120000 },
        { month: '2025-02', date: '2025-02-28', value: 132000 },
      ],
      forecast: {
        validation_method: 'rolling_origin',
        horizon: 2,
        best_model: 'HoltWinters',
        empirical_coverage_pct: 91.5,
        forecast_total: 280000,
        model_comparison: {
          HoltWinters: { MAE: 4100, RMSE: 5200, MAPE: 3.1, eval_points: 12 },
          RandomForest: { MAE: 5400, RMSE: 6300, MAPE: 4.2, eval_points: 12 },
        },
        forecast_points: [
          { month: '2025-03', date: '2025-03-31', forecast: 138000, lower_95: 127808, upper_95: 148192 },
          { month: '2025-04', date: '2025-04-30', forecast: 142000, lower_95: 131808, upper_95: 152192 },
        ],
        model_forecasts: {
          HoltWinters: [138000, 142000],
          RandomForest: [135000, 139000],
        },
      },
      disclaimer: 'Decision support only: forecasts are statistical estimates.',
    }

    wrap(<ForecastTab results={sampleResults} />)
    expect(screen.getByText(/Winner \(lowest MAE\): HoltWinters/i)).toBeInTheDocument()
    expect(screen.getByText(/95% Interval Coverage: 91\.5%/i)).toBeInTheDocument()
    expect(screen.getByText(/Decision support only/i)).toBeInTheDocument()

    const rfButton = screen.getByRole('button', { name: 'RandomForest' })
    fireEvent.click(rfButton)
    expect(screen.getByText(/MAE: 5,400\.00/i)).toBeInTheDocument()
  })

  it('submits grounded Q&A question and renders cited metrics badge', async () => {
    vi.spyOn(api, 'askRunQuestion').mockResolvedValueOnce({
      run_id: 'run-123',
      question: 'What is the best forecast model?',
      answer: 'Selected model: HoltWinters with MAE 4,100.',
      cited_metrics: { best_model: 'HoltWinters' },
      grounded_only: true,
    })
    vi.spyOn(api, 'simulateScenario').mockResolvedValue({
      inputs: { revenue_change_pct: 10, expense_change_pct: -5 },
      baseline: { revenue: 100000, cost: 60000, profit: 40000, margin_pct: 40, forecast_total: 50000 },
      projected: { revenue: 110000, cost: 57000, profit: 53000, margin_pct: 48.2, forecast_total: 55000 },
      deltas: { revenue_delta: 10000, cost_delta: -3000, profit_delta: 13000, margin_delta_pts: 8.2, forecast_delta: 5000 },
      forecast_series: [],
      formula_note: 'Exact arithmetic formula applied.',
    })

    wrap(
      <InsightsAndScenarioTab
        runId="run-123"
        results={{
          recommendations: [
            { title: 'Focus Top Segment', detail: 'Cloud leads at 44%.', metric_cited: '44%', priority: 'medium' },
          ],
          disclaimer: 'Statistical estimate.',
        }}
      />,
    )

    expect(screen.getByText('Focus Top Segment')).toBeInTheDocument()
    const input = screen.getByPlaceholderText(/Ask: What is the best forecast model/i)
    fireEvent.change(input, { target: { value: 'What is the best forecast model?' } })
    fireEvent.submit(input.closest('form')!)

    await waitFor(() => {
      expect(screen.getByText(/Selected model: HoltWinters with MAE 4,100\./i)).toBeInTheDocument()
      expect(screen.getByText('Grounded Only')).toBeInTheDocument()
    })
  })

  it('enforces read-only state for viewer role in DatasetsPage and lists datasets', async () => {
    useAppStore.getState().setAuth('tok', 'ref', {
      id: 'u-1',
      email: 'viewer@acme.test',
      full_name: 'Viewer One',
      role: 'viewer',
      org_id: 'default-org',
      is_active: true,
      created_at: new Date().toISOString(),
    })

    vi.spyOn(api, 'listDatasets').mockResolvedValue([
      {
        id: 'ds-1',
        owner_id: 'u-2',
        org_id: 'default-org',
        name: 'Company Sales 2025',
        description: null,
        original_filename: 'Company_Sales.csv',
        file_format: 'csv',
        file_size_bytes: 120000,
        row_count: 1500,
        column_count: 8,
        quality_score: 96.4,
        is_synthetic: true,
        status: 'ready',
        created_at: new Date().toISOString(),
      },
    ])

    wrap(<DatasetsPage />)
    expect(screen.getByText(/Viewer accounts are read-only/i)).toBeInTheDocument()
    await waitFor(() => {
      expect(screen.getByText('Company Sales 2025')).toBeInTheDocument()
      expect(screen.getByText(/Quality 96\.4\/100/i)).toBeInTheDocument()
    })
  })

  it('renders DashboardHome KPI summary from datasets and runs', async () => {
    vi.spyOn(api, 'listDatasets').mockResolvedValue([
      {
        id: 'ds-1',
        owner_id: 'u-1',
        org_id: 'default-org',
        name: 'Company Finance',
        description: null,
        original_filename: 'Company_Finance.csv',
        file_format: 'csv',
        file_size_bytes: 9500,
        row_count: 36,
        column_count: 6,
        quality_score: 99.0,
        is_synthetic: true,
        status: 'ready',
        created_at: new Date().toISOString(),
      },
    ])
    vi.spyOn(api, 'listRuns').mockResolvedValue([
      {
        id: 'run-abcdef12',
        dataset_id: 'ds-1',
        workflow_spec_id: null,
        owner_id: 'u-1',
        org_id: 'default-org',
        thread_id: 't-1',
        status: 'completed',
        horizon_months: 6,
        planner_used: 'rule_based',
        spec: { nodes: ['validate', 'clean', 'forecast'], edges: [] },
        options: {},
        error_message: null,
        started_at: new Date().toISOString(),
        completed_at: new Date().toISOString(),
        created_at: new Date().toISOString(),
        events: [],
      },
    ])

    wrap(<DashboardHome />)
    await waitFor(() => {
      expect(screen.getByText('Analytics Workspace')).toBeInTheDocument()
      expect(screen.getByText('Company Finance')).toBeInTheDocument()
      expect(screen.getByText(/6 mo/i)).toBeInTheDocument()
    })
  })
})
