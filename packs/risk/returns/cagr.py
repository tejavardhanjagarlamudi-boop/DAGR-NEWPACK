from template.block_template import BlockTemplate
from typing import Type, List
from pydantic import BaseModel, Field
import numpy as np
import pandas as pd

class CAGRInputs(BaseModel):
    returns_series: List[float] = Field(default_factory=list, description="Return series for period")
    start_value: float = Field(default=0.0, description="Starting value (for value-endpoint CAGR)")
    end_value: float = Field(default=0.0, description="Ending value (for value-endpoint CAGR)")
    values: List[float] = Field(default_factory=list, description="Value series over time")
    dates: List[str] = Field(default_factory=list, description="Dates for value series")
    period: float = Field(default=1.0, description="Number of years for annualization")

class CAGROutputs(BaseModel):
    cagr_value: float = Field(description="Compound annual growth rate")

class CAGRConfig(BaseModel):
    trading_days_per_year: int = 252
    calendar_days_per_year: float = 365.25

class CAGRBlock(BlockTemplate[CAGRInputs, CAGROutputs, CAGRConfig]):
    """
    Calculates Compound Annual Growth Rate (CAGR) from returns series or value endpoints.
    
    CAGR is a measure of the mean annual growth rate of an investment over a specified time period
    longer than one year. It represents one of the most accurate ways to calculate and determine returns
    for individual assets, investment portfolios, and anything that can rise or fall in value over time.
    
    CAGR Formulas:
    1. From Value Endpoints: CAGR = ((V_end / V_start)^(1/n) - 1) × 100
       where V_end = ending value, V_start = starting value, n = number of years
    
    2. From Returns Series: CAGR = ((1 + R_total)^(1/n) - 1) × 100
       where R_total = ∏(1 + R_i) - 1 (total return over period), n = number of years
    
    Calculation Details:
    - Converts period returns to annualized rate
    - Handles both daily and periodic return series
    - Assumes 252 trading days per year for daily returns
    - Uses actual calendar days for irregular return series
    - Returns percentage value (e.g., 10.5 for 10.5% CAGR)
    """
    
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[CAGRConfig]:
        return CAGRConfig
    
    def execute(self, *args, **kwargs) -> CAGROutputs:
        """
        Execute CAGR calculation from returns or values.
        
        Processing steps:
        1. Determine input type (returns series or value endpoints)
        2. If returns series:
           a. Calculate total return: R_total = ∏(1 + R_i) - 1
           b. Determine number of years from period or return count
           c. Calculate CAGR: ((1 + R_total)^(1/n) - 1) × 100
        3. If value endpoints:
           a. Extract start and end values
           b. Determine number of years
           c. Calculate CAGR: ((V_end / V_start)^(1/n) - 1) × 100
        4. Return CAGR value
        """
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        # Method 1: From returns series
        if inputs.returns_series:
            returns_array = np.array(inputs.returns_series)
            
            # Calculate total return
            r_total = np.prod(1 + returns_array) - 1
            
            # Determine number of years
            period = inputs.period
            
            # If period not provided, estimate from return count (assuming daily)
            if period == 1.0 and len(returns_array) > 0:
                # Assume daily returns, use config trading days per year
                n_years = len(returns_array) / float(config.trading_days_per_year)
            else:
                n_years = period
            
            # Calculate CAGR
            if n_years > 0 and r_total > -1:  # Ensure valid calculation
                cagr = ((1 + r_total) ** (1 / n_years) - 1) * 100
            else:
                cagr = 0.0
        
        # Method 2: From value endpoints
        elif inputs.start_value != 0.0 or inputs.end_value != 0.0:
            start_value = inputs.start_value
            end_value = inputs.end_value
            period = inputs.period
            
            if start_value > 0 and period > 0:
                cagr = ((end_value / start_value) ** (1 / period) - 1) * 100
            else:
                cagr = 0.0
        
        # Method 3: From dates and values
        elif inputs.values and inputs.dates:
            values = inputs.values
            dates = inputs.dates
            
            if len(values) >= 2 and len(dates) >= 2:
                start_value = values[0]
                end_value = values[-1]
                
                # Calculate period in years
                try:
                    start_date = pd.to_datetime(dates[0])
                    end_date = pd.to_datetime(dates[-1])
                    days_diff = (end_date - start_date).days
                    n_years = days_diff / config.calendar_days_per_year
                except:
                    n_years = inputs.period
                
                if start_value > 0 and n_years > 0:
                    cagr = ((end_value / start_value) ** (1 / n_years) - 1) * 100
                else:
                    cagr = 0.0
            else:
                cagr = 0.0
        else:
            cagr = 0.0
        
        return CAGROutputs(cagr_value=float(cagr))
    
    def get_block_name(self) -> str:
        return "CAGR"
    
    def get_block_description(self) -> str:
        return (
            "Calculates \\textbf{Compound Annual Growth Rate (CAGR)} from a returns series or from value endpoints. "
            "From values: $\\mathrm{CAGR} = \\bigl( (V_{\\mathrm{end}} / V_{\\mathrm{start}})^{1/n} - 1 \\bigr) \\times 100$ where $n$ is years. "
            "From returns: $\\mathrm{CAGR} = \\bigl( (1 + R_{\\mathrm{total}})^{1/n} - 1 \\bigr) \\times 100$ where "
            "$R_{\\mathrm{total}} = \\prod_i (1 + R_i) - 1$. "
            "Converts period returns to an annualized rate, handling both daily ($252$ trading days per year) and "
            "irregular series. Uses actual calendar span for date-based $n$. "
            "Returns a percentage representing the mean annual growth rate over the specified horizon."
        )
    
    def get_block_inputs(self) -> Type[CAGRInputs]:
        return CAGRInputs
    
    def get_block_outputs(self) -> Type[CAGROutputs]:
        return CAGROutputs
