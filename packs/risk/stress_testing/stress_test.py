from template.block_template import BlockTemplate
from typing import Type, List, Dict, Any
from pydantic import BaseModel, Field
import numpy as np
import pandas as pd

class StressTestInputs(BaseModel):
    positions: List[Dict[str, Any]] = Field(description="Current portfolio positions")
    scenario_data: Dict[str, Any] = Field(description="Stress scenario returns by asset or portfolio")

class StressTestOutputs(BaseModel):
    current_value: float = Field(description="Current portfolio value")
    stress_results: Dict[str, Dict[str, float]] = Field(description="Loss/value under each scenario")

class StressTestConfig(BaseModel):
    enable_multi_asset_stress: bool = True
    enable_portfolio_level_stress: bool = True

class StressTestBlock(BlockTemplate[StressTestInputs, StressTestOutputs, StressTestConfig]):
    """
    Applies historical stress scenarios to current portfolio to assess potential losses.
    
    Stress testing evaluates portfolio performance under extreme but plausible market conditions.
    This block applies actual historical market movements (stress scenarios) to current portfolio
    positions to estimate potential losses and assess portfolio resilience.
    
    Stress Scenario Application:
    1. Scenario Returns: R_scenario = historical returns from stress period
       Uses actual market movements from past crisis periods
    
    2. Stressed Portfolio Value: V_stressed = V_current × (1 + R_scenario)
       For single portfolio-level scenario
    
    3. Multi-Asset Stress: V_stressed = Σ(w_i × V_i × (1 + R_i_scenario))
       where R_i_scenario = scenario return for asset i
       Applies asset-specific returns from stress period
    
    4. P&L Impact: P&L = V_stressed - V_current
       Measures dollar impact of stress scenario
    
    5. Percentage Impact: %_impact = (V_stressed - V_current) / V_current × 100
       Measures percentage loss/gain
    
    Historical Scenarios (Canned):
    - 2008 Financial Crisis: September-October 2008 market crash
    - COVID-19 March 2020: March 2020 market crash
    - Dot-com Bubble: 2000-2002 tech crash
    - Additional scenarios as configured
    
    Use Cases:
    - Risk assessment: Understand worst-case losses
    - Capital adequacy: Ensure sufficient capital for stress scenarios
    - Risk limits: Set limits based on stress test results
    - Regulatory compliance: Meet stress testing requirements
    """
    
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[StressTestConfig]:
        return StressTestConfig
    
    def execute(self, *args, **kwargs) -> StressTestOutputs:
        """
        Execute stress test by applying historical scenarios to current portfolio.
        
        Processing steps:
        1. Load current positions and scenario data
        2. Calculate current portfolio value
        3. For each scenario:
           a. Apply scenario returns to positions
           b. Calculate stressed portfolio value
           c. Calculate P&L impact
           d. Calculate percentage impact
        4. Return stress test results for all scenarios
        """
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        positions = inputs.positions
        scenario_data = inputs.scenario_data
        
        # Calculate current portfolio value
        current_value = sum(p.get('value', p.get('base_currency_value', 0)) for p in positions) if positions else 0.0
        
        # Apply stress scenarios
        stress_results = {}
        
        for scenario_name, scenario_returns in scenario_data.items():
            if config.enable_multi_asset_stress and isinstance(scenario_returns, dict):
                # Multi-asset stress: V_stressed = Σ(w_i × V_i × (1 + R_i_scenario))
                stressed_value = 0.0
                
                for position in positions:
                    asset_id = position.get('symbol', position.get('asset_id', ''))
                    asset_value = position.get('value', position.get('base_currency_value', 0))
                    
                    # Get scenario return for this asset
                    asset_return = scenario_returns.get(asset_id, 0.0)
                    
                    # Apply stress: V_stressed = V × (1 + R_scenario)
                    stressed_asset_value = asset_value * (1 + asset_return)
                    stressed_value += stressed_asset_value
            
            elif config.enable_portfolio_level_stress and isinstance(scenario_returns, (int, float)):
                # Single portfolio-level return
                # V_stressed = V_current × (1 + R_scenario)
                stressed_value = current_value * (1 + scenario_returns)
            
            elif isinstance(scenario_returns, list):
                # List of returns (apply weighted average)
                if len(scenario_returns) > 0:
                    avg_return = float(np.mean(scenario_returns))  # Convert numpy float to Python float for scalar
                    stressed_value = current_value * (1 + avg_return)
                else:
                    stressed_value = current_value
            else:
                stressed_value = current_value
            
            # Calculate P&L impact
            pnl = stressed_value - current_value
            
            # Percentage impact
            pct_impact = (pnl / current_value * 100) if current_value > 0 else 0.0
            
            stress_results[scenario_name] = {
                "stressed_value": float(stressed_value),
                "pnl_impact": float(pnl),
                "percentage_impact": float(pct_impact),
                "scenario_return": float((stressed_value / current_value - 1) * 100) if current_value > 0 else 0.0
            }
        
        return StressTestOutputs(
            current_value=float(current_value),
            stress_results=stress_results
        )
    
    def get_block_name(self) -> str:
        return "Stress Test"
    
    def get_block_description(self) -> str:
        return (
            "Applies historical stress scenarios ($3$--$5$ canned scenarios) to the current portfolio to assess potential losses. "
            "Uses actual historical market movements from past crisis periods (e.g., \\textbf{2008 financial crisis}, "
            "\\textbf{COVID-19 March 2020}, \\textbf{dot-com bubble}). For single portfolio-level scenarios: "
            "$V_{\\mathrm{stressed}} = V_{\\mathrm{current}} \\,(1 + R_{\\mathrm{scenario}})$. "
            "For multi-asset stress: "
            "$V_{\\mathrm{stressed}} = \\sum_i w_i \\, V_i \\, (1 + R_{i,\\mathrm{scenario}})$ where $R_{i,\\mathrm{scenario}}$ is the asset-specific "
            "return from the stress period. Calculates P\\&L impact as $\\mathrm{P\\&L} = V_{\\mathrm{stressed}} - V_{\\mathrm{current}}$ and percentage impact "
            "as $\\%\\,\\mathrm{impact} = \\frac{V_{\\mathrm{stressed}} - V_{\\mathrm{current}}}{V_{\\mathrm{current}}} \\times 100$. "
            "Evaluates portfolio resilience under extreme but plausible market conditions. Used for risk assessment, capital adequacy, risk limits, and regulatory compliance."
        )
    
    def get_block_inputs(self) -> Type[StressTestInputs]:
        return StressTestInputs
    
    def get_block_outputs(self) -> Type[StressTestOutputs]:
        return StressTestOutputs
