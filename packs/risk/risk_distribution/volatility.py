from template.block_template import BlockTemplate
from typing import Type, List
from pydantic import BaseModel, Field
import numpy as np
import pandas as pd

class VolatilityInputs(BaseModel):
    returns_series: List[float] = Field(description="Return series (e.g. daily returns)")

class VolatilityOutputs(BaseModel):
    realized_volatility: float = Field(description="Realized volatility (sample std dev)")
    realized_volatility_annual: float = Field(description="Annualized realized volatility")
    rolling_volatility: List[float] = Field(description="Rolling volatility series")
    windowed_stats: dict = Field(description="Per-window volatility statistics")

class VolatilityConfig(BaseModel):
    enable_realized_volatility: bool = True
    enable_rolling_volatility: bool = True
    enable_annualization: bool = True
    window_size: int = 252
    calendar: str = "trading"  # "trading" or "calendar"
    trading_days_per_year: int = 252
    calendar_days_per_year: float = 365.25

class VolatilityBlock(BlockTemplate[VolatilityInputs, VolatilityOutputs, VolatilityConfig]):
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
    
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[VolatilityConfig]:
        return VolatilityConfig
    
    def execute(self, *args, **kwargs) -> VolatilityOutputs:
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
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        returns_series = inputs.returns_series
        window_size = config.window_size
        calendar = config.calendar
        
        if not returns_series:
            return VolatilityOutputs(
                realized_volatility=0.0,
                realized_volatility_annual=0.0,
                rolling_volatility=[],
                windowed_stats={}
            )
        
        returns_array = np.array(returns_series)
        
        # Calculate mean return
        mean_return = np.mean(returns_array)
        
        # Calculate realized volatility (sample standard deviation)
        if config.enable_realized_volatility and len(returns_array) > 1:
            variance = np.sum((returns_array - mean_return) ** 2) / (len(returns_array) - 1)
            realized_vol = np.sqrt(variance)
        else:
            realized_vol = 0.0
        
        # Annualize based on calendar
        if config.enable_annualization:
            if calendar == "trading":
                annualization_factor = np.sqrt(float(config.trading_days_per_year))
            elif calendar == "calendar":
                annualization_factor = np.sqrt(config.calendar_days_per_year)
            else:
                annualization_factor = np.sqrt(float(config.trading_days_per_year))  # Default to trading
        else:
            annualization_factor = 1.0
        
        realized_vol_annual = realized_vol * annualization_factor if config.enable_annualization else realized_vol
        
        # Calculate rolling volatility
        rolling_vol = []
        if config.enable_rolling_volatility and len(returns_array) >= window_size:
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
        
        return VolatilityOutputs(
            realized_volatility=float(realized_vol),
            realized_volatility_annual=float(realized_vol_annual),
            rolling_volatility=rolling_vol,
            windowed_stats=windowed_stats
        )
    
    def get_block_name(self) -> str:
        return "Volatility"
    
    def get_block_description(self) -> str:
        return (
            "Calculates \\textbf{realized} and \\textbf{rolling} volatility from a returns series with annualization. "
            "Realized volatility uses the sample standard deviation: "
            "$\\sigma = \\sqrt{ \\sum_i (R_i - \\bar{R})^2 / (n-1) }$ where $\\bar{R}$ is the mean return. "
            "Rolling volatility computes time-varying volatility over a specified window (default $252$ days). "
            "Annualizes volatility using the square-root-of-time rule: "
            "$\\sigma_{\\mathrm{annual}} = \\sigma_{\\mathrm{daily}} \\times \\sqrt{252}$ for trading days "
            "or $\\times \\sqrt{365.25}$ for calendar days. Supports both trading-day and calendar-day bases. "
            "Provides volatility time series for trend analysis and windowed statistics including mean, std, min, max. "
            "Higher volatility indicates greater price dispersion and risk."
        )
    
    def get_block_inputs(self) -> Type[VolatilityInputs]:
        return VolatilityInputs
    
    def get_block_outputs(self) -> Type[VolatilityOutputs]:
        return VolatilityOutputs
