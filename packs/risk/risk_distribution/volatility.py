from template.block_template import BlockTemplate
from typing import Type, List
from pydantic import BaseModel
import numpy as np
import pandas as pd


class VolatilityBlock(BlockTemplate):
    """
    Calculates realized and rolling volatility from returns series with annualization.
    
    Volatility is a measure of the dispersion of returns for a given security or market index.
    It represents the degree of variation of trading prices over time, typically measured by the
    standard deviation of returns. Higher volatility indicates higher risk.
    
    Volatility Calculation Methods:
    1. Realized Volatility (Sample Standard Deviation):
       σ = √(Σ(R_i - R̄)² / (n-1))
       where R̄ = (1/n) × ΣR_i (mean return)
       Uses sample standard deviation (n-1 denominator) for unbiased estimation
    
    2. Rolling Volatility:
       σ_rolling(t) = √(Σ(R_i - R̄_window)² / (window-1))
       Calculated over a rolling window (e.g., 20, 60, 252 days)
       Provides time-varying volatility measure
    
    3. Annualized Volatility:
       σ_annual = σ_daily × √252
       Converts daily volatility to annual basis (assuming 252 trading days)
       Uses square root of time rule for scaling
    
    Calendar Handling:
    - Trading days: Uses 252 trading days per year
    - Calendar days: Uses 365.25 days per year
    - Custom calendars: Supports user-defined trading calendars
    """
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        """
        Execute volatility calculation with realized and rolling methods.
        
        Processing steps:
        1. Load returns series and configuration
        2. Calculate mean return
        3. Calculate realized volatility (sample standard deviation)
        4. Calculate rolling volatility over specified window
        5. Annualize volatility based on calendar type
        6. Calculate windowed statistics
        7. Return volatility time-series and statistics
        """
        output_class = self.get_block_outputs()
        
        returns_series = inputs.returns_series if hasattr(inputs, 'returns_series') and inputs.returns_series else []
        window_size = inputs.window_size if hasattr(inputs, 'window_size') else 252
        calendar = inputs.calendar if hasattr(inputs, 'calendar') else "trading"
        
        if not returns_series:
            return output_class(
                realized_volatility=0.0,
                realized_volatility_annual=0.0,
                rolling_volatility=[],
                windowed_stats={}
            )
        
        returns_array = np.array(returns_series)
        
        # Calculate mean return
        mean_return = np.mean(returns_array)
        
        # Calculate realized volatility (sample standard deviation)
        if len(returns_array) > 1:
            variance = np.sum((returns_array - mean_return) ** 2) / (len(returns_array) - 1)
            realized_vol = np.sqrt(variance)
        else:
            realized_vol = 0.0
        
        # Annualize based on calendar
        if calendar == "trading":
            annualization_factor = np.sqrt(252)
        elif calendar == "calendar":
            annualization_factor = np.sqrt(365.25)
        else:
            annualization_factor = np.sqrt(252)  # Default to trading
        
        realized_vol_annual = realized_vol * annualization_factor
        
        # Calculate rolling volatility
        rolling_vol = []
        if len(returns_array) >= window_size:
            for i in range(window_size - 1, len(returns_array)):
                window_returns = returns_array[i - window_size + 1:i + 1]
                window_mean = np.mean(window_returns)
                
                if len(window_returns) > 1:
                    window_variance = np.sum((window_returns - window_mean) ** 2) / (window_size - 1)
                    window_vol = np.sqrt(window_variance) * annualization_factor
                else:
                    window_vol = 0.0
                
                rolling_vol.append(float(window_vol))
        else:
            # If not enough data, use realized volatility
            rolling_vol = [float(realized_vol_annual)]
        
        # Calculate windowed statistics
        windowed_stats = {
            "mean": float(mean_return),
            "std": float(realized_vol),
            "min": float(np.min(returns_array)) if len(returns_array) > 0 else 0.0,
            "max": float(np.max(returns_array)) if len(returns_array) > 0 else 0.0,
            "count": len(returns_array),
            "window_size": window_size,
            "calendar": calendar
        }
        
        return output_class(
            realized_volatility=float(realized_vol),
            realized_volatility_annual=float(realized_vol_annual),
            rolling_volatility=rolling_vol,
            windowed_stats=windowed_stats
        )
    
    def get_block_name(self) -> str:
        return "VolatilityBlock"
    
    def get_block_description(self) -> str:
        return (
            "Calculates realized and rolling volatility from returns series with annualization. "
            "Realized volatility uses sample standard deviation: σ = √(Σ(R_i - R̄)² / (n-1)) where R̄ is mean return. "
            "Rolling volatility calculates time-varying volatility over a specified window (default 252 days). "
            "Annualizes volatility using square root of time rule: σ_annual = σ_daily × √252 for trading days "
            "or √365.25 for calendar days. Supports both trading day and calendar day calendars. "
            "Provides volatility time-series for trend analysis and windowed statistics including mean, std, min, max. "
            "Higher volatility indicates greater price dispersion and risk."
        )
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class VolatilityInputs(BaseModel):
            returns_series: List[float]
            window_size: int = 252
            calendar: str = "trading"
        return VolatilityInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class VolatilityOutputs(BaseModel):
            realized_volatility: float
            realized_volatility_annual: float
            rolling_volatility: List[float]
            windowed_stats: dict
        return VolatilityOutputs
