from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel
import numpy as np
from scipy import stats


class DistributionStatsBlock(BlockTemplate):
    """Calculates skew, kurtosis, percentiles."""
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        # Implementation:
        # - Skewness: Skew = E[((R - μ) / σ)³]
        # - Kurtosis (excess): Kurt = E[((R - μ) / σ)⁴] - 3
        # - Percentiles: P_p = value at which p% of observations are below
        output_class = self.get_block_outputs()
        
        returns = np.array(inputs.returns_series) if hasattr(inputs, 'returns_series') and inputs.returns_series else np.array([])
        
        if len(returns) > 0:
            mean = float(np.mean(returns))
            std = float(np.std(returns, ddof=1))  # Sample standard deviation
            
            # Skewness
            if std > 0:
                skew = float(np.mean(((returns - mean) / std) ** 3))
            else:
                skew = 0.0
            
            # Kurtosis (excess)
            if std > 0:
                kurt = float(np.mean(((returns - mean) / std) ** 4) - 3)
            else:
                kurt = 0.0
            
            # Percentiles
            percentiles = {}
            for p in [1, 5, 10, 25, 50, 75, 90, 95, 99]:
                percentiles[f"p{p}"] = float(np.percentile(returns, p))
        else:
            mean = 0.0
            std = 0.0
            skew = 0.0
            kurt = 0.0
            percentiles = {}
        
        return output_class(
            mean=mean,
            standard_deviation=std,
            skewness=skew,
            kurtosis=kurt,
            percentiles=percentiles
        )
    
    def get_block_name(self) -> str:
        return "DistributionStatsBlock"
    
    def get_block_description(self) -> str:
        return "Calculates distribution statistics: skew, kurtosis, percentiles"
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class DistributionStatsInputs(BaseModel):
            returns_series: list
        return DistributionStatsInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class DistributionStatsOutputs(BaseModel):
            mean: float
            standard_deviation: float
            skewness: float
            kurtosis: float
            percentiles: dict
        return DistributionStatsOutputs

