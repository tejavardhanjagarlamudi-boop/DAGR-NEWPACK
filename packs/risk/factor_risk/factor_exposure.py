from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel
import numpy as np


class FactorExposureBlock(BlockTemplate):
    """Calculates factor exposures."""
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        # Implementation:
        # - Factor Loading: β_i,j = exposure of asset i to factor j
        # - Portfolio Factor Exposure: E_j = Σ(w_i × β_i,j)
        output_class = self.get_block_outputs()
        
        positions = inputs.positions if hasattr(inputs, 'positions') else []
        factor_loadings = inputs.factor_loadings if hasattr(inputs, 'factor_loadings') else {}
        
        # Calculate portfolio weights
        total_value = sum(p.get('value', 0) for p in positions) if positions else 1.0
        weights = [p.get('value', 0) / total_value if total_value > 0 else 0.0 for p in positions]
        
        # Calculate factor exposures
        factor_exposures = {}
        if factor_loadings and len(weights) > 0:
            for factor_name, loadings in factor_loadings.items():
                if isinstance(loadings, list) and len(loadings) == len(weights):
                    exposure = sum(w * l for w, l in zip(weights, loadings))
                    factor_exposures[factor_name] = float(exposure)
        
        return output_class(
            factor_exposure_matrix=factor_exposures,
            portfolio_weights=weights
        )
    
    def get_block_name(self) -> str:
        return "FactorExposureBlock"
    
    def get_block_description(self) -> str:
        return "Calculates portfolio factor exposures from uploaded betas/factor loadings and positions"
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class FactorExposureInputs(BaseModel):
            factor_loadings: dict  # {factor_name: [loading1, loading2, ...]}
            positions: list
        return FactorExposureInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class FactorExposureOutputs(BaseModel):
            factor_exposure_matrix: dict
            portfolio_weights: list
        return FactorExposureOutputs

