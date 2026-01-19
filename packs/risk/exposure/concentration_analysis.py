from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel
import numpy as np


class ConcentrationAnalysisBlock(BlockTemplate):
    """Calculates concentration metrics (HHI, top N holdings)."""
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        # Implementation:
        # - HHI: HHI = Σ(w_i²) × 10000
        # - Top N Concentration: C_N = Σ(w_i) for i in top N holdings
        # - Effective Number of Holdings: N_eff = 10000 / HHI
        output_class = self.get_block_outputs()
        
        positions = inputs.positions if hasattr(inputs, 'positions') else []
        weights = inputs.weights if hasattr(inputs, 'weights') else []
        
        # Calculate weights if not provided
        if not weights and positions:
            total_value = sum(p.get('value', 0) for p in positions) if positions else 1.0
            weights = [p.get('value', 0) / total_value if total_value > 0 else 0.0 for p in positions]
        
        if len(weights) > 0:
            weights_array = np.array(weights)
            
            # Calculate HHI
            hhi = float(np.sum(weights_array ** 2) * 10000)
            
            # Effective number of holdings
            n_eff = 10000 / hhi if hhi > 0 else 0.0
            
            # Top N holdings
            top_n = inputs.top_n if hasattr(inputs, 'top_n') else 10
            sorted_indices = np.argsort(weights_array)[::-1]
            top_n_indices = sorted_indices[:top_n]
            top_n_weights = weights_array[top_n_indices]
            top_n_concentration = float(np.sum(top_n_weights) * 100)
            
            # Top N holdings list
            top_holdings = []
            for idx in top_n_indices:
                if idx < len(positions):
                    position = positions[idx]
                    top_holdings.append({
                        "asset_id": position.get('asset_id', ''),
                        "weight": float(weights_array[idx] * 100),
                        "value": float(position.get('value', 0.0))
                    })
        else:
            hhi = 0.0
            n_eff = 0.0
            top_n_concentration = 0.0
            top_holdings = []
        
        return output_class(
            hhi=float(hhi),
            effective_holdings=float(n_eff),
            top_n_concentration=float(top_n_concentration),
            top_holdings=top_holdings
        )
    
    def get_block_name(self) -> str:
        return "ConcentrationAnalysisBlock"
    
    def get_block_description(self) -> str:
        return "Calculates concentration metrics (HHI, top N holdings, effective holdings)"
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class ConcentrationAnalysisInputs(BaseModel):
            positions: list
            weights: list = []
            top_n: int = 10
        return ConcentrationAnalysisInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class ConcentrationAnalysisOutputs(BaseModel):
            hhi: float
            effective_holdings: float
            top_n_concentration: float
            top_holdings: list
        return ConcentrationAnalysisOutputs

