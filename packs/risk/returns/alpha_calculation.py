from template.block_template import BlockTemplate
from typing import Type, List
from pydantic import BaseModel, Field
import numpy as np
import pandas as pd

class AlphaCalculationInputs(BaseModel):
    portfolio_returns: List[float] = Field(description="Portfolio return series")
    benchmark_returns: List[float] = Field(description="Benchmark return series")
    risk_free_rate: float = Field(default=0.0, description="Risk-free rate (e.g. T-bill)")
    beta_window: int = Field(default=252, description="Window for beta estimation (trading days)")

class AlphaCalculationOutputs(BaseModel):
    alpha_value: float = Field(description="Jensen alpha (annualized)")
    alpha_daily: float = Field(description="Daily alpha")
    active_return: float = Field(description="Portfolio minus benchmark return")
    beta: float = Field(description="Portfolio beta vs benchmark")

class AlphaCalculationConfig(BaseModel):
    beta_window: int = 252
    annualization_factor: int = 252

class AlphaCalculationBlock(BlockTemplate[AlphaCalculationInputs, AlphaCalculationOutputs, AlphaCalculationConfig]):
    """
    Calculates Jensen alpha vs benchmark using portfolio and benchmark returns with risk-free rate adjustment.
    
    Jensen's alpha measures the excess return of a portfolio over its expected return based on the Capital Asset
    Pricing Model (CAPM). It represents the portfolio manager's ability to generate returns above what would be
    expected given the portfolio's beta (market risk exposure).
    
    Calculation Formulas:
    1. Active Return: R_active = R_portfolio - R_benchmark
       Measures the simple difference between portfolio and benchmark returns
    
    2. Beta Calculation: β = Cov(R_portfolio, R_benchmark) / Var(R_benchmark)
       Measures the portfolio's sensitivity to benchmark movements
       Calculated over a specified window (e.g., 60, 120, 252 trading days)
    
    3. Jensen Alpha: α = R_portfolio - (R_f + β × (R_benchmark - R_f))
       where R_f = risk-free rate
       Measures risk-adjusted excess return
    
    4. Annualized Alpha: α_annual = α_daily × 252
       Converts daily alpha to annualized basis (assuming 252 trading days)
    
    Interpretation:
    - Positive alpha: Portfolio outperformed on a risk-adjusted basis
    - Negative alpha: Portfolio underperformed on a risk-adjusted basis
    - Alpha of zero: Portfolio performed as expected given its beta
    """
    
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[AlphaCalculationConfig]:
        return AlphaCalculationConfig
    
    def execute(self, *args, **kwargs) -> AlphaCalculationOutputs:
        """
        Execute Jensen alpha calculation with beta estimation.
        
        Processing steps:
        1. Load portfolio returns, benchmark returns, and risk-free rate
        2. Align return series by date
        3. Apply beta window if specified
        4. Calculate beta using covariance/variance method
        5. Calculate active return
        6. Calculate Jensen alpha
        7. Annualize alpha
        8. Return alpha, active return, and beta
        """
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        portfolio_returns = np.array(inputs.portfolio_returns) if inputs.portfolio_returns else np.array([])
        benchmark_returns = np.array(inputs.benchmark_returns) if inputs.benchmark_returns else np.array([])
        risk_free_rate = inputs.risk_free_rate
        beta_window = config.beta_window if inputs.beta_window == 252 else inputs.beta_window  # Use input if different from default
        
        # Ensure arrays are aligned and same length
        min_length = min(len(portfolio_returns), len(benchmark_returns))
        if min_length == 0:
            return AlphaCalculationOutputs(
                alpha_value=0.0,
                alpha_daily=0.0,
                active_return=0.0,
                beta=0.0
            )
        
        portfolio_returns = portfolio_returns[:min_length]
        benchmark_returns = benchmark_returns[:min_length]
        
        # Apply beta window
        if len(portfolio_returns) > beta_window:
            portfolio_returns = portfolio_returns[-beta_window:]
            benchmark_returns = benchmark_returns[-beta_window:]
        
        if len(portfolio_returns) < 2:
            return AlphaCalculationOutputs(
                alpha_value=0.0,
                alpha_daily=0.0,
                active_return=0.0,
                beta=0.0
            )
        
        # Calculate beta using covariance/variance
        covariance = np.cov(portfolio_returns, benchmark_returns)[0, 1]
        benchmark_variance = np.var(benchmark_returns, ddof=1)
        beta = covariance / benchmark_variance if benchmark_variance > 0 else 0.0
        
        # Calculate mean returns
        portfolio_mean = np.mean(portfolio_returns)
        benchmark_mean = np.mean(benchmark_returns)
        
        # Calculate active return
        active_return = portfolio_mean - benchmark_mean
        
        # Calculate Jensen alpha
        # α = R_portfolio - (R_f + β × (R_benchmark - R_f))
        alpha_daily = portfolio_mean - (risk_free_rate + beta * (benchmark_mean - risk_free_rate))
        
        # Annualize alpha (using config annualization factor)
        alpha_annual = alpha_daily * config.annualization_factor
        
        return AlphaCalculationOutputs(
            alpha_value=float(alpha_annual),
            alpha_daily=float(alpha_daily),
            active_return=float(active_return),
            beta=float(beta)
        )
    
    def get_block_name(self) -> str:
        return "Alpha Calculation"
    
    def get_block_description(self) -> str:
        return (
            "Calculates \\textbf{Jensen's alpha} versus a benchmark using portfolio and benchmark returns with a risk-free adjustment. "
            "Active return: $R_{\\mathrm{active}} = R_{\\mathrm{portfolio}} - R_{\\mathrm{benchmark}}$. Beta over the window: "
            "$\\beta = \\mathrm{Cov}(R_{\\mathrm{portfolio}}, R_{\\mathrm{benchmark}}) / \\mathrm{Var}(R_{\\mathrm{benchmark}})$. "
            "Jensen alpha: "
            "$\\alpha = R_{\\mathrm{portfolio}} - \\bigl( R_f + \\beta \\, (R_{\\mathrm{benchmark}} - R_f) \\bigr)$ where $R_f$ is the risk-free rate. "
            "Annualizes alpha by multiplying daily $\\alpha$ by $252$ trading days. Beta uses a "
            "configurable window (default $252$ days) for recent market sensitivity. Positive $\\alpha$ indicates "
            "risk-adjusted outperformance; negative $\\alpha$ indicates underperformance."
        )
    
    def get_block_inputs(self) -> Type[AlphaCalculationInputs]:
        return AlphaCalculationInputs
    
    def get_block_outputs(self) -> Type[AlphaCalculationOutputs]:
        return AlphaCalculationOutputs
