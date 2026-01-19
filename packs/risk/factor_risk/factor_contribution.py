from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel
import numpy as np


class FactorContributionBlock(BlockTemplate):
    """Calculates factor contribution to risk."""
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        # Implementation:
        # - Factor Return Contribution: R_factor_j = E_j × R_factor_j
        # - Total Factor Return: R_factor_total = ΣR_factor_j
        # - Factor Contribution to Portfolio Return: %_contribution_j = R_factor_j / R_portfolio × 100
        output_class = self.get_block_outputs()
        
        factor_exposures = inputs.factor_exposures if hasattr(inputs, 'factor_exposures') else {}
        factor_returns = inputs.factor_returns if hasattr(inputs, 'factor_returns') else {}
        portfolio_return = inputs.portfolio_return if hasattr(inputs, 'portfolio_return') else 0.0
        
        # Calculate factor return contributions
        factor_contributions = {}
        total_factor_return = 0.0
        
        for factor_name in factor_exposures:
            exposure = factor_exposures.get(factor_name, 0.0)
            factor_return = factor_returns.get(factor_name, 0.0)
            contribution = exposure * factor_return
            factor_contributions[factor_name] = {
                "return_contribution": float(contribution),
                "percentage_contribution": float((contribution / portfolio_return * 100) if portfolio_return != 0 else 0.0)
            }
            total_factor_return += contribution
        
        return output_class(
            factor_contributions=factor_contributions,
            total_factor_return=float(total_factor_return),
            portfolio_return=float(portfolio_return)
        )
    
    def get_block_name(self) -> str:
        return "FactorContributionBlock"
    
    def get_block_description(self) -> str:
        return "Calculates factor contribution to portfolio return and risk"
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class FactorContributionInputs(BaseModel):
            factor_exposures: dict
            factor_returns: dict
            portfolio_return: float
        return FactorContributionInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class FactorContributionOutputs(BaseModel):
            factor_contributions: dict
            total_factor_return: float
            portfolio_return: float
        return FactorContributionOutputs

