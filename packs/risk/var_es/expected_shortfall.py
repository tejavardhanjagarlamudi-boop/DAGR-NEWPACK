from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel
import numpy as np


class ExpectedShortfallBlock(BlockTemplate):
    """Expected Shortfall (CVaR)."""
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        # Implementation:
        # - Conditional Value at Risk: ES_α = -E[R | R ≤ -VaR_α]
        # - Filter returns: R_tail = {R_i : R_i ≤ -VaR_α}
        # - ES_α = -mean(R_tail)
        output_class = self.get_block_outputs()
        
        historical_returns = np.array(inputs.historical_returns) if hasattr(inputs, 'historical_returns') and inputs.historical_returns else np.array([])
        var_threshold = inputs.var_threshold if hasattr(inputs, 'var_threshold') else 0.0
        confidence_level = inputs.confidence_level if hasattr(inputs, 'confidence_level') else 0.95
        
        if len(historical_returns) > 0 and var_threshold > 0:
            # Filter returns below VaR threshold
            tail_returns = historical_returns[historical_returns <= -var_threshold]
            
            if len(tail_returns) > 0:
                es_value = -float(np.mean(tail_returns))
            else:
                es_value = var_threshold  # Fallback to VaR if no tail returns
        else:
            es_value = 0.0
        
        return output_class(
            es_value=es_value,
            cvar_value=es_value,  # CVaR is same as ES
            confidence_level=confidence_level
        )
    
    def get_block_name(self) -> str:
        return "ExpectedShortfallBlock"
    
    def get_block_description(self) -> str:
        return "Calculates Expected Shortfall (CVaR) from historical returns and VaR threshold"
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class ExpectedShortfallInputs(BaseModel):
            historical_returns: list
            var_threshold: float
            confidence_level: float = 0.95
        return ExpectedShortfallInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class ExpectedShortfallOutputs(BaseModel):
            es_value: float
            cvar_value: float
            confidence_level: float
        return ExpectedShortfallOutputs

