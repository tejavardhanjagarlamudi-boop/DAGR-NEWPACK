from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel
import numpy as np


class AlphaCalculationBlock(BlockTemplate):
    """Calculates Jensen alpha vs benchmark."""
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        # Implementation:
        # - Active Return: R_active = R_portfolio - R_benchmark
        # - Beta: β = Cov(R_portfolio, R_benchmark) / Var(R_benchmark)
        # - Jensen Alpha: α = R_portfolio - (R_f + β × (R_benchmark - R_f))
        # - Annualized: α_annual = α_daily × 252
        output_class = self.get_block_outputs()
        
        portfolio_returns = np.array(inputs.portfolio_returns) if hasattr(inputs, 'portfolio_returns') else np.array([])
        benchmark_returns = np.array(inputs.benchmark_returns) if hasattr(inputs, 'benchmark_returns') else np.array([])
        risk_free_rate = inputs.risk_free_rate if hasattr(inputs, 'risk_free_rate') else 0.0
        
        if len(portfolio_returns) > 0 and len(benchmark_returns) > 0:
            # Calculate beta
            covariance = np.cov(portfolio_returns, benchmark_returns)[0, 1]
            benchmark_variance = np.var(benchmark_returns)
            beta = covariance / benchmark_variance if benchmark_variance > 0 else 0.0
            
            # Calculate alpha
            portfolio_mean = np.mean(portfolio_returns)
            benchmark_mean = np.mean(benchmark_returns)
            alpha_daily = portfolio_mean - (risk_free_rate + beta * (benchmark_mean - risk_free_rate))
            alpha_annual = alpha_daily * 252
            
            active_return = portfolio_mean - benchmark_mean
        else:
            beta = 0.0
            alpha_daily = 0.0
            alpha_annual = 0.0
            active_return = 0.0
        
        return output_class(
            alpha_value=alpha_annual,
            alpha_daily=alpha_daily,
            active_return=active_return,
            beta=beta
        )
    
    def get_block_name(self) -> str:
        return "AlphaCalculationBlock"
    
    def get_block_description(self) -> str:
        return "Calculates Jensen alpha vs benchmark with beta calculation"
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class AlphaCalculationInputs(BaseModel):
            portfolio_returns: list
            benchmark_returns: list
            risk_free_rate: float = 0.0
            beta_window: int = 252
        return AlphaCalculationInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class AlphaCalculationOutputs(BaseModel):
            alpha_value: float
            alpha_daily: float
            active_return: float
            beta: float
        return AlphaCalculationOutputs

