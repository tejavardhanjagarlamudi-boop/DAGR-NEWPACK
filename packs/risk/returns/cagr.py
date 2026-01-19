from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel
import numpy as np


class CAGRBlock(BlockTemplate):
    """Calculates Compound Annual Growth Rate."""
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        # Implementation: CAGR = ((V_end / V_start)^(1/n) - 1) × 100
        # Or from returns: CAGR = ((1 + R_total)^(1/n) - 1) × 100
        output_class = self.get_block_outputs()
        
        if hasattr(inputs, 'returns_series') and inputs.returns_series:
            # Calculate from returns
            r_total = np.prod([1 + r for r in inputs.returns_series]) - 1
            n_years = len(inputs.returns_series) / 252.0  # Assuming daily returns
            cagr = ((1 + r_total) ** (1 / n_years) - 1) * 100 if n_years > 0 else 0.0
        else:
            cagr = 0.0
        
        return output_class(cagr_value=cagr)
    
    def get_block_name(self) -> str:
        return "CAGRBlock"
    
    def get_block_description(self) -> str:
        return "Calculates Compound Annual Growth Rate from returns series or values"
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class CAGRInputs(BaseModel):
            returns_series: list = []
            period: float = 1.0  # Number of years
        return CAGRInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class CAGROutputs(BaseModel):
            cagr_value: float
        return CAGROutputs

