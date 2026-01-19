from template.block_template import BlockTemplate
from typing import Type, List
from pydantic import BaseModel
import numpy as np
from scipy import stats


class BetaCalculationBlock(BlockTemplate):
    """
    Calculates portfolio beta via regression/covariance with market returns.
    
    Beta measures the sensitivity of a portfolio's returns to market returns. It is a key measure
    of systematic risk in the Capital Asset Pricing Model (CAPM). Beta indicates how much the
    portfolio is expected to move relative to the market.
    
    Beta Calculation Methods:
    1. Covariance/Variance Method: β = Cov(R_portfolio, R_market) / Var(R_market)
       Most common method using sample covariance and variance
    
    2. Correlation Method: β = ρ × (σ_portfolio / σ_market)
       Alternative formula using correlation coefficient
       where ρ = correlation, σ = standard deviation
    
    3. OLS Regression: R_portfolio = α + β × R_market + ε
       Beta is the slope coefficient from linear regression
       Also provides alpha (intercept) and R-squared
    
    4. Rolling Beta: Calculate beta over rolling window (e.g., 60, 120, 252 days)
       Provides time-varying beta measure
       Useful for tracking changes in market sensitivity
    
    Interpretation:
    - β = 1.0: Portfolio moves in line with market
    - β > 1.0: Portfolio more volatile than market (aggressive)
    - β < 1.0: Portfolio less volatile than market (defensive)
    - β < 0: Portfolio moves opposite to market (rare, typically hedge funds)
    
    Annualization:
    - Beta is typically already in annualized terms if using annualized returns
    - Daily returns → daily beta (can be annualized if needed)
    - Beta is scale-independent (ratio measure)
    """
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        """
        Execute beta calculation using covariance/variance method.
        
        Processing steps:
        1. Load portfolio returns and market returns
        2. Align return series by date
        3. Apply rolling window if specified
        4. Calculate covariance and market variance
        5. Calculate beta: β = Cov / Var
        6. Calculate alpha from regression
        7. Calculate correlation
        8. Return beta, alpha, and correlation
        """
        output_class = self.get_block_outputs()
        
        portfolio_returns = np.array(inputs.portfolio_returns) if hasattr(inputs, 'portfolio_returns') and inputs.portfolio_returns else np.array([])
        market_returns = np.array(inputs.market_returns) if hasattr(inputs, 'market_returns') and inputs.market_returns else np.array([])
        window = inputs.window if hasattr(inputs, 'window') else len(portfolio_returns) if len(portfolio_returns) > 0 else 252
        
        # Ensure arrays are aligned and same length
        min_length = min(len(portfolio_returns), len(market_returns))
        if min_length == 0:
            return output_class(
                beta=0.0,
                alpha=0.0,
                correlation=0.0,
                r_squared=0.0
            )
        
        portfolio_returns = portfolio_returns[:min_length]
        market_returns = market_returns[:min_length]
        
        # Apply rolling window
        if len(portfolio_returns) > window:
            portfolio_returns = portfolio_returns[-window:]
            market_returns = market_returns[-window:]
        
        if len(portfolio_returns) < 2:
            return output_class(
                beta=0.0,
                alpha=0.0,
                correlation=0.0,
                r_squared=0.0
            )
        
        # Calculate beta using covariance/variance
        # β = Cov(R_portfolio, R_market) / Var(R_market)
        covariance = np.cov(portfolio_returns, market_returns)[0, 1]
        market_variance = np.var(market_returns, ddof=1)
        beta = covariance / market_variance if market_variance > 0 else 0.0
        
        # Calculate mean returns
        portfolio_mean = np.mean(portfolio_returns)
        market_mean = np.mean(market_returns)
        
        # Calculate alpha from regression: R_portfolio = α + β × R_market + ε
        # α = R_portfolio_mean - β × R_market_mean
        alpha = portfolio_mean - beta * market_mean
        
        # Calculate correlation
        if len(portfolio_returns) > 1:
            correlation_matrix = np.corrcoef(portfolio_returns, market_returns)
            correlation = correlation_matrix[0, 1] if correlation_matrix.shape == (2, 2) else 0.0
        else:
            correlation = 0.0
        
        # Calculate R-squared (coefficient of determination)
        # R² = correlation²
        r_squared = correlation ** 2 if not np.isnan(correlation) else 0.0
        
        return output_class(
            beta=float(beta),
            alpha=float(alpha),
            correlation=float(correlation),
            r_squared=float(r_squared)
        )
    
    def get_block_name(self) -> str:
        return "BetaCalculationBlock"
    
    def get_block_description(self) -> str:
        return (
            "Calculates portfolio beta via regression/covariance with market returns. Beta measures sensitivity "
            "of portfolio returns to market returns: β = Cov(R_portfolio, R_market) / Var(R_market). "
            "Alternative formula: β = ρ × (σ_portfolio / σ_market) using correlation. Also performs OLS regression "
            "R_portfolio = α + β × R_market + ε to obtain beta (slope), alpha (intercept), and R-squared. "
            "Supports rolling beta calculation over specified window (e.g., 60, 120, 252 days) for time-varying "
            "market sensitivity. Beta = 1.0 means portfolio moves with market, β > 1.0 is aggressive (more volatile), "
            "β < 1.0 is defensive (less volatile). Key measure of systematic risk in CAPM framework."
        )
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class BetaCalculationInputs(BaseModel):
            portfolio_returns: List[float]
            market_returns: List[float]
            window: int = 252
        return BetaCalculationInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class BetaCalculationOutputs(BaseModel):
            beta: float
            alpha: float
            correlation: float
            r_squared: float
        return BetaCalculationOutputs
