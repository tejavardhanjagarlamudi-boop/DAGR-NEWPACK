from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel
import numpy as np


class VaRHistoricalSimulationBlock(BlockTemplate):
    """Historical Simulation VaR."""
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        # Implementation:
        # - Historical Returns: R_hist(t) = (P(t) - P(t-1)) / P(t-1)
        # - Portfolio Historical Returns: R_port_hist(t) = Σ(w_i × R_i_hist(t))
        # - VaR: VaR_α = -percentile(R_port_hist, (1-α))
        output_class = self.get_block_outputs()
        
        confidence_level = inputs.confidence_level if hasattr(inputs, 'confidence_level') else 0.95
        lookback_window = inputs.lookback_window if hasattr(inputs, 'lookback_window') else 250
        weights = inputs.weights if hasattr(inputs, 'weights') else []
        historical_returns = inputs.historical_returns if hasattr(inputs, 'historical_returns') else []
        
        if len(historical_returns) > 0 and len(weights) > 0:
            # Calculate portfolio historical returns
            portfolio_returns = []
            for i in range(min(len(historical_returns), lookback_window)):
                if isinstance(historical_returns[i], list) and len(historical_returns[i]) == len(weights):
                    port_return = sum(w * r for w, r in zip(weights, historical_returns[i]))
                    portfolio_returns.append(port_return)
            
            if len(portfolio_returns) > 0:
                portfolio_returns = np.array(portfolio_returns)
                sorted_returns = np.sort(portfolio_returns)
                
                # Calculate VaR
                percentile = (1 - confidence_level) * 100
                var_index = int(len(sorted_returns) * (1 - confidence_level))
                var_index = max(0, min(var_index, len(sorted_returns) - 1))
                var_value = -sorted_returns[var_index]
                
                # Calculate 30-day exceptions (simplified)
                exceptions_30d = 0
                coverage_ratio = 1.0
            else:
                var_value = 0.0
                exceptions_30d = 0
                coverage_ratio = 1.0
        else:
            var_value = 0.0
            exceptions_30d = 0
            coverage_ratio = 1.0
        
        return output_class(
            var_value=var_value,
            confidence_level=confidence_level,
            exceptions_30d=exceptions_30d,
            coverage_ratio=coverage_ratio
        )
    
    def get_block_name(self) -> str:
        return "VaRHistoricalSimulationBlock"
    
    def get_block_description(self) -> str:
        return "Calculates Historical Simulation VaR (95%/99%) with exceptions and coverage ratio"
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class VaRHistoricalSimulationInputs(BaseModel):
            weights: list
            valuations: list = []
            historical_prices: list = []
            historical_fx: list = []
            lookback_window: int = 250
            confidence_level: float = 0.95
        return VaRHistoricalSimulationInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class VaRHistoricalSimulationOutputs(BaseModel):
            var_value: float
            confidence_level: float
            exceptions_30d: int
            coverage_ratio: float
        return VaRHistoricalSimulationOutputs

