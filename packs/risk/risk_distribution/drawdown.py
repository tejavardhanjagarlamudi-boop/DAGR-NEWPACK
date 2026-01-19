from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel
import numpy as np


class DrawdownBlock(BlockTemplate):
    """Calculates max drawdown and drawdown series."""
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        # Implementation:
        # - Cumulative Return: V_cum(t) = V_0 × ∏(1 + R_i)
        # - Running Maximum: V_peak(t) = max(V_cum(1), V_cum(2), ..., V_cum(t))
        # - Drawdown: DD(t) = (V_cum(t) - V_peak(t)) / V_peak(t)
        # - Maximum Drawdown: MDD = min(DD(t))
        output_class = self.get_block_outputs()
        
        if hasattr(inputs, 'returns_series') and inputs.returns_series:
            returns = np.array(inputs.returns_series)
            initial_value = inputs.initial_value if hasattr(inputs, 'initial_value') else 1.0
        elif hasattr(inputs, 'cumulative_returns') and inputs.cumulative_returns:
            cumulative = np.array(inputs.cumulative_returns)
            returns = np.diff(cumulative) / cumulative[:-1] if len(cumulative) > 1 else np.array([])
            initial_value = cumulative[0] if len(cumulative) > 0 else 1.0
        else:
            returns = np.array([])
            initial_value = 1.0
        
        if len(returns) > 0:
            # Calculate cumulative returns
            cumulative = [initial_value]
            for r in returns:
                cumulative.append(cumulative[-1] * (1 + r))
            cumulative = np.array(cumulative[1:])  # Remove initial value
            
            # Calculate running maximum
            running_max = np.maximum.accumulate(cumulative)
            
            # Calculate drawdown
            drawdown = (cumulative - running_max) / running_max
            
            # Maximum drawdown
            max_drawdown = float(np.min(drawdown))
            
            # Drawdown duration (simplified - time from peak to recovery)
            drawdown_duration = 0
            if max_drawdown < 0:
                # Find the period of maximum drawdown
                mdd_index = np.argmin(drawdown)
                # Count days until recovery (simplified)
                drawdown_duration = len(drawdown) - mdd_index
        else:
            drawdown = []
            max_drawdown = 0.0
            drawdown_duration = 0
        
        return output_class(
            max_drawdown=max_drawdown,
            drawdown_series=drawdown.tolist() if isinstance(drawdown, np.ndarray) else drawdown,
            drawdown_duration=drawdown_duration
        )
    
    def get_block_name(self) -> str:
        return "DrawdownBlock"
    
    def get_block_description(self) -> str:
        return "Calculates max drawdown and drawdown series from returns or cumulative returns"
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class DrawdownInputs(BaseModel):
            returns_series: list = []
            cumulative_returns: list = []
            initial_value: float = 1.0
        return DrawdownInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class DrawdownOutputs(BaseModel):
            max_drawdown: float
            drawdown_series: list
            drawdown_duration: int
        return DrawdownOutputs

