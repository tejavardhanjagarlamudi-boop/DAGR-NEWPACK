from template.block_template import BlockTemplate
from typing import Type, List, Dict, Any
from pydantic import BaseModel, Field
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

class VaRHistoricalSimulationInputs(BaseModel):
    weights: List[Dict[str, Any]] = Field(description="Portfolio weights by asset")
    valuations: List[Dict[str, Any]] = Field(default_factory=list, description="Position valuations")
    historical_prices: List[Dict[str, Any]] = Field(description="Historical price series by asset")
    historical_fx: List[Dict[str, Any]] = Field(default_factory=list, description="Historical FX rates")

class VaRHistoricalSimulationOutputs(BaseModel):
    var_value: float = Field(description="Value at Risk (loss at confidence level)")
    confidence_level: float = Field(description="Confidence level (e.g. 0.95)")
    exceptions_30d: int = Field(description="Backtest exceptions in last 30 days")
    coverage_ratio: float = Field(description="Actual vs expected exception ratio")
    lookback_days: int = Field(description="Number of days in lookback window")

class VaRHistoricalSimulationConfig(BaseModel):
    lookback_window: int = 250
    confidence_level: float = 0.95
    min_lookback_days: int = 100
    max_lookback_days: int = 1000
    enable_backtesting: bool = True
    backtesting_window_days: int = 30

class VaRHistoricalSimulationBlock(BlockTemplate[VaRHistoricalSimulationInputs, VaRHistoricalSimulationOutputs, VaRHistoricalSimulationConfig]):
    """
    Calculates Value at Risk (VaR) using Historical Simulation method.
    
    Historical Simulation VaR is a non-parametric method that uses historical price movements to estimate
    potential losses. It applies current portfolio weights to historical returns to simulate what the
    portfolio would have earned/lost in the past, then uses the distribution of these simulated returns
    to estimate VaR.
    
    VaR Calculation Method:
    1. Historical Returns: R_hist(t) = (P(t) - P(t-1)) / P(t-1) for t in lookback window
       Calculates daily returns for each asset over historical period
    
    2. Portfolio Historical Returns: R_port_hist(t) = Σ(w_i × R_i_hist(t))
       Applies current portfolio weights to historical asset returns
       where w_i = current portfolio weight of asset i
    
    3. Sorted Returns: Sort R_port_hist in ascending order
    
    4. VaR (one-day): VaR_α = -percentile(R_port_hist, (1-α))
       where α = confidence level (0.95 for 95% VaR, 0.99 for 99% VaR)
       Example: For 95% VaR, take 5th percentile of sorted returns
    
    Lookback Window:
    - Default: 250 trading days (approximately 1 year)
    - Configurable: 100-1000 days
    - Longer windows provide more data but may be less relevant
    - Shorter windows are more responsive but less stable
    
    Backtesting Metrics:
    - Exceptions (30-day): Count of days where actual return < -VaR
    - Coverage Ratio: coverage = exceptions_30d / (30 × (1-α))
    - Ideal coverage ratio = 1.0 (exactly as expected)
    """
    
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[VaRHistoricalSimulationConfig]:
        return VaRHistoricalSimulationConfig
    
    def execute(self, *args, **kwargs) -> VaRHistoricalSimulationOutputs:
        """
        Execute Historical Simulation VaR calculation.
        
        Processing steps:
        1. Load current portfolio weights and historical prices/FX
        2. Calculate historical returns for each asset
        3. Apply current weights to get portfolio historical returns
        4. Sort portfolio returns in ascending order
        5. Calculate VaR at specified confidence level
        6. Calculate 30-day exceptions and coverage ratio
        7. Return VaR value and backtesting metrics
        """
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        weights = inputs.weights
        historical_prices = inputs.historical_prices
        historical_fx = inputs.historical_fx
        lookback_window = max(config.min_lookback_days, min(config.max_lookback_days, config.lookback_window))
        confidence_level = config.confidence_level
        
        if not weights or not historical_prices:
            return VaRHistoricalSimulationOutputs(
                var_value=0.0,
                confidence_level=confidence_level,
                exceptions_30d=0,
                coverage_ratio=1.0,
                lookback_days=0
            )
        
        # Convert historical prices to DataFrame
        prices_df = pd.DataFrame(historical_prices)
        if 'date' in prices_df.columns:
            prices_df['date'] = pd.to_datetime(prices_df['date'])
            prices_df = prices_df.sort_values(['symbol', 'date'])
        
        # Calculate historical returns for each asset
        asset_returns = {}
        for symbol, symbol_prices in prices_df.groupby('symbol'):
            symbol_prices = symbol_prices.sort_values('date')
            
            if 'adj_close' in symbol_prices.columns and len(symbol_prices) > 1:
                prices = symbol_prices['adj_close'].values
                dates = symbol_prices['date'].values
                
                # Calculate returns
                returns = []
                for i in range(1, len(prices)):
                    if prices[i-1] > 0:
                        ret = (prices[i] - prices[i-1]) / prices[i-1]
                        returns.append({
                            "date": dates[i],
                            "return": ret
                        })
                
                asset_returns[symbol] = returns
        
        # Apply current portfolio weights to historical returns
        portfolio_historical_returns = []
        
        # Align returns by date across all assets
        all_dates_set: set[str] = set()
        for symbol, returns in asset_returns.items():
            for ret_data in returns:
                all_dates_set.add(ret_data['date'])
        
        all_dates: list[str] = sorted(list(all_dates_set))
        
        # Limit to lookback window
        if len(all_dates) > lookback_window:
            all_dates = all_dates[-lookback_window:]
        
        # Calculate portfolio return for each date
        for date in all_dates:
            portfolio_return = 0.0
            total_weight = 0.0
            
            for i, weight_data in enumerate(weights):
                symbol = weight_data.get('symbol', '')
                weight = weight_data.get('weight', 0.0)
                
                if symbol in asset_returns:
                    # Find return for this date
                    date_return = next((r['return'] for r in asset_returns[symbol] if r['date'] == date), 0.0)
                    portfolio_return += weight * date_return
                    total_weight += weight
            
            if total_weight > 0:
                portfolio_historical_returns.append({
                    "date": date,
                    "return": portfolio_return
                })
        
        if not portfolio_historical_returns:
            return VaRHistoricalSimulationOutputs(
                var_value=0.0,
                confidence_level=confidence_level,
                exceptions_30d=0,
                coverage_ratio=1.0,
                lookback_days=0
            )
        
        # Extract returns and sort
        returns_array = np.array([r['return'] for r in portfolio_historical_returns])
        sorted_returns = np.sort(returns_array)
        
        # Calculate VaR
        percentile = (1 - confidence_level) * 100
        var_index = int(len(sorted_returns) * (1 - confidence_level))
        var_index = max(0, min(var_index, len(sorted_returns) - 1))
        var_value = -sorted_returns[var_index]
        
        # Calculate 30-day exceptions (simplified - would need actual returns)
        # For now, use historical data to estimate
        exceptions_30d = 0
        if len(portfolio_historical_returns) >= 30:
            recent_returns = returns_array[-30:]
            exceptions_30d = int(np.sum(recent_returns < -var_value))
        
        # Coverage ratio
        expected_exceptions = config.backtesting_window_days * (1 - confidence_level) if config.enable_backtesting else 0
        coverage_ratio = exceptions_30d / expected_exceptions if expected_exceptions > 0 else 1.0
        
        return VaRHistoricalSimulationOutputs(
            var_value=float(var_value),
            confidence_level=confidence_level,
            exceptions_30d=int(exceptions_30d),
            coverage_ratio=float(coverage_ratio),
            lookback_days=len(portfolio_historical_returns)
        )
    
    def get_block_name(self) -> str:
        return "VaR Historical Simulation"
    
    def get_block_description(self) -> str:
        return (
            "Calculates \\textbf{Value at Risk (VaR)} using the \\textbf{Historical Simulation} method. Applies current portfolio weights "
            "to historical asset returns to simulate portfolio returns: "
            "$R_{\\mathrm{port,hist}}(t) = \\sum_i w_i \\, R_{i,\\mathrm{hist}}(t)$. "
            "Sorts simulated portfolio returns and calculates VaR as the negative of the empirical quantile: "
            "$\\mathrm{VaR}_\\alpha = -\\mathrm{percentile}\\bigl(R_{\\mathrm{port,hist}},\\, 1-\\alpha\\bigr)$ where "
            "$\\alpha$ is the confidence level (e.g.\\ $0.95$ or $0.99$). "
            "Uses a configurable lookback window (default $250$ days, range $100$--$1000$). Calculates $30$-day \\textbf{exceptions} "
            "(count of days where actual return $< -\\mathrm{VaR}$) and \\textbf{coverage ratio} "
            "$\\text{coverage} = \\text{exceptions} / \\mathbb{E}[\\text{exceptions}]$. "
            "Non-parametric method that captures fat tails and non-normal distributions without distributional assumptions."
        )
    
    def get_block_inputs(self) -> Type[VaRHistoricalSimulationInputs]:
        return VaRHistoricalSimulationInputs
    
    def get_block_outputs(self) -> Type[VaRHistoricalSimulationOutputs]:
        return VaRHistoricalSimulationOutputs
