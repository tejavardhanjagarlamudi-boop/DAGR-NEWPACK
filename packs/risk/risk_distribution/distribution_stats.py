from template.block_template import BlockTemplate
from typing import Type, List, Dict
from pydantic import BaseModel
import numpy as np
from scipy import stats


class DistributionStatsBlock(BlockTemplate):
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
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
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
        output_class = self.get_block_outputs()
        
        returns_series = inputs.returns_series if hasattr(inputs, 'returns_series') and inputs.returns_series else []
        
        if not returns_series:
            return output_class(
                mean=0.0,
                standard_deviation=0.0,
                skewness=0.0,
                kurtosis=0.0,
                percentiles={}
            )
        
        returns_array = np.array(returns_series)
        
        # Calculate mean
        mean = float(np.mean(returns_array))
        
        # Calculate standard deviation (sample)
        if len(returns_array) > 1:
            std = float(np.std(returns_array, ddof=1))
        else:
            std = 0.0
        
        # Calculate skewness
        if std > 0 and len(returns_array) > 0:
            standardized = (returns_array - mean) / std
            skewness = float(np.mean(standardized ** 3))
        else:
            skewness = 0.0
        
        # Calculate excess kurtosis
        if std > 0 and len(returns_array) > 0:
            standardized = (returns_array - mean) / std
            kurtosis = float(np.mean(standardized ** 4) - 3)
        else:
            kurtosis = 0.0
        
        # Calculate percentiles
        percentiles = {}
        percentile_levels = [1, 5, 10, 25, 50, 75, 90, 95, 99]
        
        for p in percentile_levels:
            percentile_value = float(np.percentile(returns_array, p, method='linear'))
            percentiles[f"p{p}"] = percentile_value
        
        # Additional statistics
        percentiles["min"] = float(np.min(returns_array))
        percentiles["max"] = float(np.max(returns_array))
        percentiles["median"] = float(np.median(returns_array))
        
        return output_class(
            mean=mean,
            standard_deviation=std,
            skewness=skewness,
            kurtosis=kurtosis,
            percentiles=percentiles
        )
    
    def get_block_name(self) -> str:
        return "DistributionStatsBlock"
    
    def get_block_description(self) -> str:
        return (
            "Calculates comprehensive distribution statistics including mean, standard deviation, skewness, "
            "kurtosis, and percentiles from returns series. Mean: μ = (1/n) × ΣR_i. Standard deviation uses "
            "sample formula: σ = √(Σ(R_i - μ)² / (n-1)). Skewness measures asymmetry: Skew = E[((R - μ) / σ)³] "
            "(positive = right tail, negative = left tail). Excess kurtosis measures tail heaviness: "
            "Kurt = E[((R - μ) / σ)⁴] - 3 (positive = heavy tails, negative = light tails). "
            "Calculates percentiles (1, 5, 10, 25, 50, 75, 90, 95, 99) using linear interpolation. "
            "Provides insights into distributional properties beyond mean and volatility for comprehensive risk assessment."
        )
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class DistributionStatsInputs(BaseModel):
            returns_series: List[float]
        return DistributionStatsInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class DistributionStatsOutputs(BaseModel):
            mean: float
            standard_deviation: float
            skewness: float
            kurtosis: float
            percentiles: Dict[str, float]
        return DistributionStatsOutputs
