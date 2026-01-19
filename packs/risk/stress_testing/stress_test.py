from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel
import numpy as np


class StressTestBlock(BlockTemplate):
    """Applies historical stress scenarios."""
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        # Implementation:
        # - Scenario Returns: R_scenario = historical returns from stress period
        # - Stressed Portfolio Value: V_stressed = V_current × (1 + R_scenario)
        # - P&L Impact: P&L = V_stressed - V_current
        output_class = self.get_block_outputs()
        
        positions = inputs.positions if hasattr(inputs, 'positions') else []
        scenario_data = inputs.scenario_data if hasattr(inputs, 'scenario_data') else {}
        
        # Calculate current portfolio value
        current_value = sum(p.get('value', 0) for p in positions) if positions else 0.0
        
        # Apply stress scenarios
        stress_results = {}
        for scenario_name, scenario_returns in scenario_data.items():
            if isinstance(scenario_returns, dict):
                # Multi-asset stress
                stressed_value = 0.0
                for position in positions:
                    asset_id = position.get('asset_id', '')
                    asset_return = scenario_returns.get(asset_id, 0.0)
                    asset_value = position.get('value', 0.0)
                    stressed_value += asset_value * (1 + asset_return)
            elif isinstance(scenario_returns, (int, float)):
                # Single portfolio-level return
                stressed_value = current_value * (1 + scenario_returns)
            else:
                stressed_value = current_value
            
            pnl = stressed_value - current_value
            pct_impact = (pnl / current_value * 100) if current_value > 0 else 0.0
            
            stress_results[scenario_name] = {
                "stressed_value": float(stressed_value),
                "pnl_impact": float(pnl),
                "percentage_impact": float(pct_impact)
            }
        
        return output_class(
            current_value=float(current_value),
            stress_results=stress_results
        )
    
    def get_block_name(self) -> str:
        return "StressTestBlock"
    
    def get_block_description(self) -> str:
        return "Applies historical stress scenarios (3-5 canned scenarios) to current portfolio"
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class StressTestInputs(BaseModel):
            positions: list
            scenario_data: dict  # {scenario_name: {asset_id: return} or portfolio_return}
        return StressTestInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class StressTestOutputs(BaseModel):
            current_value: float
            stress_results: dict
        return StressTestOutputs

