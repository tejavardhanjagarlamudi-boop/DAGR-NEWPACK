from template.block_template import BlockTemplate
from typing import Type, List
from pydantic import BaseModel
import numpy as np
import pandas as pd


class DrawdownBlock(BlockTemplate):
    """
    Calculates maximum drawdown and drawdown series from returns or cumulative returns.
    
    Drawdown measures the peak-to-trough decline during a specific period of investment. It represents
    the largest percentage drop from a peak value to a subsequent trough. Maximum drawdown is a key
    risk metric that shows the worst-case loss an investor would have experienced.
    
    Drawdown Calculation:
    1. Cumulative Return: V_cum(t) = V_0 × ∏(1 + R_i) for i = 1 to t
       Builds cumulative value series from returns
    
    2. Running Maximum: V_peak(t) = max(V_cum(1), V_cum(2), ..., V_cum(t))
       Tracks the highest cumulative value reached up to time t
    
    3. Drawdown: DD(t) = (V_cum(t) - V_peak(t)) / V_peak(t)
       Measures current decline from peak (negative value)
    
    4. Maximum Drawdown: MDD = min(DD(t)) over all t
       The worst drawdown experienced
    
    5. Drawdown Duration: Time from peak to recovery
       Measures how long it took to recover from the maximum drawdown
    
    Interpretation:
    - Drawdown is always ≤ 0 (negative values indicate decline)
    - Maximum drawdown is the most negative value
    - Larger (more negative) drawdowns indicate higher risk
    - Longer drawdown durations indicate slower recovery
    """
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        """
        Execute drawdown calculation from returns or cumulative returns.
        
        Processing steps:
        1. Determine input type (returns series or cumulative returns)
        2. Calculate cumulative returns if needed
        3. Calculate running maximum (peak values)
        4. Calculate drawdown series
        5. Identify maximum drawdown
        6. Calculate drawdown duration
        7. Return drawdown metrics
        """
        output_class = self.get_block_outputs()
        
        # Determine input type and calculate cumulative returns
        if hasattr(inputs, 'returns_series') and inputs.returns_series:
            returns = np.array(inputs.returns_series)
            initial_value = inputs.initial_value if hasattr(inputs, 'initial_value') else 1.0
            
            # Calculate cumulative returns
            cumulative = [initial_value]
            for r in returns:
                cumulative.append(cumulative[-1] * (1 + r))
            cumulative = np.array(cumulative[1:])  # Remove initial value
        
        elif hasattr(inputs, 'cumulative_returns') and inputs.cumulative_returns:
            cumulative = np.array(inputs.cumulative_returns)
            if len(cumulative) == 0:
                cumulative = np.array([1.0])
        else:
            cumulative = np.array([1.0])
        
        if len(cumulative) == 0:
            return output_class(
                max_drawdown=0.0,
                drawdown_series=[],
                drawdown_duration=0,
                peak_value=0.0,
                trough_value=0.0
            )
        
        # Calculate running maximum (peak values)
        running_max = np.maximum.accumulate(cumulative)
        
        # Calculate drawdown series
        # DD(t) = (V_cum(t) - V_peak(t)) / V_peak(t)
        drawdown = (cumulative - running_max) / running_max
        
        # Maximum drawdown (most negative value)
        max_drawdown = float(np.min(drawdown))
        
        # Find peak and trough values
        max_dd_idx = np.argmin(drawdown)
        peak_value = float(running_max[max_dd_idx])
        trough_value = float(cumulative[max_dd_idx])
        
        # Calculate drawdown duration
        # Find when recovery occurs (drawdown returns to 0 or above)
        drawdown_duration = 0
        if max_dd_idx < len(drawdown):
            # Look forward from max drawdown point
            recovery_idx = None
            for i in range(max_dd_idx + 1, len(drawdown)):
                if drawdown[i] >= 0:
                    recovery_idx = i
                    break
            
            if recovery_idx is not None:
                drawdown_duration = recovery_idx - max_dd_idx
            else:
                # No recovery found in data
                drawdown_duration = len(drawdown) - max_dd_idx
        
        return output_class(
            max_drawdown=float(max_drawdown),
            drawdown_series=[float(d) for d in drawdown],
            drawdown_duration=int(drawdown_duration),
            peak_value=float(peak_value),
            trough_value=float(trough_value)
        )
    
    def get_block_name(self) -> str:
        return "DrawdownBlock"
    
    def get_block_description(self) -> str:
        return (
            "Calculates maximum drawdown and drawdown series from returns or cumulative returns. "
            "Builds cumulative returns as V_cum(t) = V_0 × ∏(1 + R_i) and tracks running maximum "
            "V_peak(t) = max(V_cum(1), ..., V_cum(t)). Calculates drawdown as DD(t) = (V_cum(t) - V_peak(t)) / V_peak(t), "
            "which measures current decline from peak (always ≤ 0). Maximum drawdown is the worst drawdown "
            "experienced: MDD = min(DD(t)). Calculates drawdown duration as time from peak to recovery. "
            "Larger (more negative) drawdowns indicate higher risk, and longer durations indicate slower recovery. "
            "Key risk metric showing worst-case loss an investor would have experienced."
        )
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class DrawdownInputs(BaseModel):
            returns_series: List[float] = []
            cumulative_returns: List[float] = []
            initial_value: float = 1.0
        return DrawdownInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class DrawdownOutputs(BaseModel):
            max_drawdown: float
            drawdown_series: List[float]
            drawdown_duration: int
            peak_value: float
            trough_value: float
        return DrawdownOutputs
