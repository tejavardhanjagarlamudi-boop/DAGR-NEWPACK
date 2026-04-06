from template.block_template import BlockTemplate
from typing import Type, List, Dict, cast
from pydantic import BaseModel, Field
import numpy as np
from scipy import stats

class DistributionStatsInputs(BaseModel):
    returns_series: List[float] = Field(description="Return series for distribution analysis")

class DistributionStatsConfig(BaseModel):
    enable_mean_std: bool = True
    enable_skewness_kurtosis: bool = True
    enable_percentiles: bool = True
    percentile_levels: List[int] = [1, 5, 10, 25, 50, 75, 90, 95, 99]

class DistributionStatsOutputs(BaseModel):
    mean: float = Field(description="Mean return")
    standard_deviation: float = Field(description="Standard deviation")
    skewness: float = Field(description="Distribution skewness")
    kurtosis: float = Field(description="Distribution kurtosis")
    percentiles: Dict[str, float] = Field(description="Percentile levels (e.g. 1, 5, 95, 99)")

class DistributionStatsBlock(BlockTemplate[DistributionStatsInputs, DistributionStatsOutputs, DistributionStatsConfig]):
    """
    Calculates comprehensive distribution statistics including skew, kurtosis, and percentiles.
    
    This block provides detailed statistical analysis of return distributions to assess risk characteristics
    beyond mean and volatility. It helps identify distributional properties that affect risk assessment.
    
    Distribution Statistics Calculated:
    1. Mean: μ = (1/n) × ΣR_i
       Central tendency measure
    
    2. Standard Deviation: σ = √(Σ(R_i - μ)² / (n-1))
       Dispersion measure (sample standard deviation)
    
    3. Skewness: Skew = E[((R - μ) / σ)³] = (1/n) × Σ((R_i - μ) / σ)³
       Measures asymmetry of distribution
       - Positive skew: Right tail longer (more extreme positive returns)
       - Negative skew: Left tail longer (more extreme negative returns)
       - Zero skew: Symmetric distribution
    
    4. Kurtosis (Excess): Kurt = E[((R - μ) / σ)⁴] - 3 = (1/n) × Σ((R_i - μ) / σ)⁴ - 3
       Measures tail heaviness relative to normal distribution
       - Positive kurtosis: Heavy tails (more extreme events than normal)
       - Negative kurtosis: Light tails (fewer extreme events than normal)
       - Zero kurtosis: Normal distribution tails
    
    5. Percentiles: P_p = value at which p% of observations are below
       Uses linear interpolation for percentiles between data points
       Common percentiles: 1, 5, 10, 25, 50 (median), 75, 90, 95, 99
    """
    
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[DistributionStatsConfig]:
        return DistributionStatsConfig
    
    def execute(self, *args, **kwargs) -> DistributionStatsOutputs:
        """
        Execute distribution statistics calculation.
        
        Processing steps:
        1. Load returns series
        2. Calculate mean and standard deviation
        3. Calculate skewness using standardized moments
        4. Calculate excess kurtosis
        5. Calculate percentiles with linear interpolation
        6. Return comprehensive statistics
        """
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        returns_series = inputs.returns_series
        
        if not returns_series:
            return DistributionStatsOutputs(
                mean=0.0,
                standard_deviation=0.0,
                skewness=0.0,
                kurtosis=0.0,
                percentiles={}
            )
        
        returns_array = np.array(returns_series)
        
        # Calculate mean
        mean = 0.0
        if config.enable_mean_std:
            mean = float(np.mean(returns_array))
        
        # Calculate standard deviation (sample)
        std = 0.0
        if config.enable_mean_std:
            if len(returns_array) > 1:
                std = float(np.std(returns_array, ddof=1))
            else:
                std = 0.0
        
        # Calculate skewness
        skewness = 0.0
        if config.enable_skewness_kurtosis and std > 0 and len(returns_array) > 0:
            standardized = (returns_array - mean) / std
            skewness = float(np.mean(standardized ** 3))
        
        # Calculate excess kurtosis
        kurtosis = 0.0
        if config.enable_skewness_kurtosis and std > 0 and len(returns_array) > 0:
            standardized = (returns_array - mean) / std
            kurtosis = float(np.mean(standardized ** 4) - 3)
        
        # Calculate percentiles
        percentiles = {}
        if config.enable_percentiles:
            for p in config.percentile_levels:
                percentile_value = float(np.percentile(returns_array, p, method='linear'))
                percentiles[f"p{p}"] = percentile_value
            
            # Additional statistics
            percentiles["min"] = float(np.min(returns_array))
            percentiles["max"] = float(np.max(returns_array))
            percentiles["median"] = float(np.median(returns_array))
        
        return DistributionStatsOutputs(
            mean=mean,
            standard_deviation=std,
            skewness=skewness,
            kurtosis=kurtosis,
            percentiles=percentiles
        )
    
    def get_block_name(self) -> str:
        return "Distribution Statistics"
    
    def get_block_description(self) -> str:
        return (
            "Calculates comprehensive distribution statistics including \\textbf{mean}, \\textbf{standard deviation}, \\textbf{skewness}, "
            "\\textbf{excess kurtosis}, and \\textbf{percentiles} from a returns series. Mean: $\\mu = \\frac{1}{n} \\sum_i R_i$. "
            "Sample standard deviation: "
            "$\\sigma = \\sqrt{ \\sum_i (R_i - \\mu)^2 / (n-1) }$. Skewness measures asymmetry: "
            "$\\mathrm{Skew} = \\mathbb{E}\\bigl[ ((R-\\mu)/\\sigma)^3 \\bigr]$ "
            "(positive = right tail, negative = left tail). Excess kurtosis measures tail heaviness: "
            "$\\mathrm{Kurt}_{\\mathrm{ex}} = \\mathbb{E}\\bigl[ ((R-\\mu)/\\sigma)^4 \\bigr] - 3$ (positive = heavy tails, negative = light tails). "
            "Calculates percentiles ($1$, $5$, $10$, $25$, $50$, $75$, $90$, $95$, $99$) using linear interpolation. "
            "Provides insight into distributional properties beyond mean and volatility for comprehensive risk assessment."
        )
    
    def get_block_inputs(self) -> Type[DistributionStatsInputs]:
        return DistributionStatsInputs
    
    def get_block_outputs(self) -> Type[DistributionStatsOutputs]:
        return DistributionStatsOutputs
