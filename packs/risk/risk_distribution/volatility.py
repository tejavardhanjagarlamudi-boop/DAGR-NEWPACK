from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel
import numpy as np
import pandas as pd


class VolatilityBlock(BlockTemplate):
    """Calculates realized/rolling volatility."""
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        # Implementation:
        # - Realized Volatility: σ = √(Σ(R_i - R̄)² / (n-1))
        # - Rolling Volatility: σ_rolling(t) = √(Σ(R_i - R̄_window)² / (window-1))
        # - Annualized: σ_annual = σ_daily × √252
        output_class = self.get_block_outputs()
        
        returns = np.array(inputs.returns_series) if hasattr(inputs, 'returns_series') and inputs.returns_series else np.array([])
        window_size = inputs.window_size if hasattr(inputs, 'window_size') else 252
        
        if len(returns) > 0:
            # Realized volatility (sample standard deviation)
            mean_return = np.mean(returns)
            variance = np.sum((returns - mean_return) ** 2) / (len(returns) - 1) if len(returns) > 1 else 0.0
            realized_vol = np.sqrt(variance)
            realized_vol_annual = realized_vol * np.sqrt(252)
            
            # Rolling volatility
            rolling_vol = []
            if len(returns) >= window_size:
                for i in range(window_size - 1, len(returns)):
                    window_returns = returns[i - window_size + 1:i + 1]
                    window_mean = np.mean(window_returns)
                    window_var = np.sum((window_returns - window_mean) ** 2) / (window_size - 1)
                    rolling_vol.append(np.sqrt(window_var) * np.sqrt(252))
            else:
                rolling_vol = [realized_vol_annual]
        else:
            realized_vol = 0.0
            realized_vol_annual = 0.0
            rolling_vol = []
        
        return output_class(
            realized_volatility=realized_vol,
            realized_volatility_annual=realized_vol_annual,
            rolling_volatility=rolling_vol,
            windowed_stats={"mean": float(np.mean(returns)) if len(returns) > 0 else 0.0}
        )
    
    def get_block_name(self) -> str:
        return "VolatilityBlock"
    
    def get_block_description(self) -> str:
        return "Calculates realized and rolling volatility (annualized)"
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class VolatilityInputs(BaseModel):
            returns_series: list
            window_size: int = 252
            calendar: str = "trading"
        return VolatilityInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class VolatilityOutputs(BaseModel):
            realized_volatility: float
            realized_volatility_annual: float
            rolling_volatility: list
            windowed_stats: dict
        return VolatilityOutputs

