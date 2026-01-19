from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel
import numpy as np


class DurationConvexityBlock(BlockTemplate):
    """Calculates duration and convexity."""
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        # Implementation:
        # - Portfolio Duration: D_portfolio = Σ(w_i × D_i)
        # - Portfolio Convexity: C_portfolio = Σ(w_i × C_i)
        # - DV01: DV01 = D_portfolio × V_portfolio × 0.0001
        output_class = self.get_block_outputs()
        
        positions = inputs.positions if hasattr(inputs, 'positions') else []
        security_master = inputs.security_master if hasattr(inputs, 'security_master') else {}
        
        # Calculate portfolio value and weights
        portfolio_value = sum(p.get('value', 0) for p in positions) if positions else 0.0
        weights = [p.get('value', 0) / portfolio_value if portfolio_value > 0 else 0.0 for p in positions]
        
        # Calculate weighted duration and convexity
        portfolio_duration = 0.0
        portfolio_convexity = 0.0
        
        for i, position in enumerate(positions):
            security_id = position.get('security_id', '')
            security_data = security_master.get(security_id, {})
            duration = security_data.get('duration', 0.0)
            convexity = security_data.get('convexity', 0.0)
            weight = weights[i] if i < len(weights) else 0.0
            
            portfolio_duration += weight * duration
            portfolio_convexity += weight * convexity
        
        # Calculate DV01
        dv01 = portfolio_duration * portfolio_value * 0.0001
        
        return output_class(
            portfolio_duration=float(portfolio_duration),
            portfolio_convexity=float(portfolio_convexity),
            dv01=float(dv01),
            portfolio_value=float(portfolio_value)
        )
    
    def get_block_name(self) -> str:
        return "DurationConvexityBlock"
    
    def get_block_description(self) -> str:
        return "Calculates portfolio duration, convexity, and DV01 from security master data"
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class DurationConvexityInputs(BaseModel):
            security_master: dict  # {security_id: {duration: float, convexity: float}}
            positions: list
            yield_curves: dict = {}
        return DurationConvexityInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class DurationConvexityOutputs(BaseModel):
            portfolio_duration: float
            portfolio_convexity: float
            dv01: float
            portfolio_value: float
        return DurationConvexityOutputs

