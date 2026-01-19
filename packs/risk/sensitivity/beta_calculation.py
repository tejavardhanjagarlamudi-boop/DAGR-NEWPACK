from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel
import numpy as np
from scipy import stats


class BetaCalculationBlock(BlockTemplate):
    """Calculates portfolio beta."""
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        # Implementation:
        # - Beta: β = Cov(R_portfolio, R_market) / Var(R_market)
        # - Alternative: β = ρ × (σ_portfolio / σ_market)
        # - OLS Regression: R_portfolio = α + β × R_market + ε
        output_class = self.get_block_outputs()
        
        portfolio_returns = np.array(inputs.portfolio_returns) if hasattr(inputs, 'portfolio_returns') and inputs.portfolio_returns else np.array([])
        market_returns = np.array(inputs.market_returns) if hasattr(inputs, 'market_returns') and inputs.market_returns else np.array([])
        window = inputs.window if hasattr(inputs, 'window') else len(portfolio_returns) if len(portfolio_returns) > 0 else 252
        
        if len(portfolio_returns) > 0 and len(market_returns) > 0 and len(portfolio_returns) == len(market_returns):
            # Use rolling window if specified
            if window < len(portfolio_returns):
                portfolio_returns = portfolio_returns[-window:]
                market_returns = market_returns[-window:]
            
            # Calculate beta using covariance/variance
            covariance = np.cov(portfolio_returns, market_returns)[0, 1]
            market_variance = np.var(market_returns, ddof=1)
            beta = covariance / market_variance if market_variance > 0 else 0.0
            
            # Calculate alpha from regression
            market_mean = np.mean(market_returns)
            portfolio_mean = np.mean(portfolio_returns)
            alpha = portfolio_mean - beta * market_mean
            
            # Calculate correlation
            correlation = np.corrcoef(portfolio_returns, market_returns)[0, 1] if len(portfolio_returns) > 1 else 0.0
        else:
            beta = 0.0
            alpha = 0.0
            correlation = 0.0
        
        return output_class(
            beta=float(beta),
            alpha=float(alpha),
            correlation=float(correlation)
        )
    
    def get_block_name(self) -> str:
        return "BetaCalculationBlock"
    
    def get_block_description(self) -> str:
        return "Calculates portfolio beta via regression/covariance with market returns"
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class BetaCalculationInputs(BaseModel):
            portfolio_returns: list
            market_returns: list
            window: int = 252
        return BetaCalculationInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class BetaCalculationOutputs(BaseModel):
            beta: float
            alpha: float
            correlation: float
        return BetaCalculationOutputs

