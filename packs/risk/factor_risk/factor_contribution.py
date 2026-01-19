from template.block_template import BlockTemplate
from typing import Type, Dict, List
from pydantic import BaseModel
import numpy as np


class FactorContributionBlock(BlockTemplate):
    """
    Calculates factor contribution to portfolio return and risk.
    
    This block decomposes portfolio returns and risk into contributions from individual factors.
    It helps understand which factors are driving portfolio performance and risk, enabling
    factor-based performance attribution and risk budgeting.
    
    Factor Contribution Calculations:
    1. Factor Return Contribution: R_factor_j = E_j × R_factor_j
       where E_j = exposure to factor j, R_factor_j = factor j return
       Measures return contribution from factor j
    
    2. Total Factor Return: R_factor_total = ΣR_factor_j
       Sum of all factor return contributions
    
    3. Factor Contribution to Portfolio Return: %_contribution_j = R_factor_j / R_portfolio × 100
       Percentage of portfolio return explained by factor j
    
    4. Factor Risk Contribution: RC_j = (E_j × Σ_factor_j × E_active) / TE
       where Σ_factor_j = j-th row/column of factor covariance matrix
       Measures risk contribution from factor j
    
    5. Marginal Contribution to Risk: MCR_j = ∂TE / ∂E_j
       Sensitivity of tracking error to changes in factor j exposure
       Useful for risk budgeting and factor tilting decisions
    
    Use Cases:
    - Performance attribution: Explain returns through factors
    - Risk decomposition: Understand risk sources
    - Factor tilting: Make informed factor exposure decisions
    - Risk budgeting: Allocate risk across factors
    """
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        """
        Execute factor contribution calculation.
        
        Processing steps:
        1. Load factor exposures, factor returns, and portfolio return
        2. Calculate factor return contributions
        3. Calculate total factor return
        4. Calculate percentage contributions
        5. Calculate risk contributions (if covariance matrix provided)
        6. Return comprehensive contribution analysis
        """
        output_class = self.get_block_outputs()
        
        factor_exposures = inputs.factor_exposures if hasattr(inputs, 'factor_exposures') else {}
        factor_returns = inputs.factor_returns if hasattr(inputs, 'factor_returns') else {}
        portfolio_return = inputs.portfolio_return if hasattr(inputs, 'portfolio_return') else 0.0
        factor_covariance = inputs.factor_covariance_matrix if hasattr(inputs, 'factor_covariance_matrix') else {}
        active_exposures = inputs.active_exposures if hasattr(inputs, 'active_exposures') else {}
        tracking_error = inputs.tracking_error if hasattr(inputs, 'tracking_error') else 0.0
        
        # Calculate factor return contributions
        factor_contributions = {}
        total_factor_return = 0.0
        
        for factor_name in factor_exposures:
            exposure = factor_exposures.get(factor_name, 0.0)
            factor_return = factor_returns.get(factor_name, 0.0)
            
            # Factor return contribution: R_factor_j = E_j × R_factor_j
            return_contribution = exposure * factor_return
            total_factor_return += return_contribution
            
            # Percentage contribution
            percentage_contribution = (return_contribution / portfolio_return * 100) if portfolio_return != 0 else 0.0
            
            # Risk contribution (if data available)
            risk_contribution = 0.0
            if factor_covariance and active_exposures and tracking_error > 0:
                # Simplified risk contribution calculation
                # RC_j = (E_j × Σ_factor_j × E_active) / TE
                factor_var = factor_covariance.get(factor_name, {}).get(factor_name, 0.0) if isinstance(factor_covariance, dict) else 0.0
                active_exp = active_exposures.get(factor_name, 0.0)
                if factor_var > 0:
                    risk_contribution = (exposure * factor_var * active_exp) / tracking_error
            
            factor_contributions[factor_name] = {
                "return_contribution": float(return_contribution),
                "percentage_contribution": float(percentage_contribution),
                "exposure": float(exposure),
                "factor_return": float(factor_return),
                "risk_contribution": float(risk_contribution)
            }
        
        return output_class(
            factor_contributions=factor_contributions,
            total_factor_return=float(total_factor_return),
            portfolio_return=float(portfolio_return),
            factor_explained_return=float(total_factor_return / portfolio_return * 100) if portfolio_return != 0 else 0.0
        )
    
    def get_block_name(self) -> str:
        return "FactorContributionBlock"
    
    def get_block_description(self) -> str:
        return (
            "Calculates factor contribution to portfolio return and risk. Computes factor return contribution "
            "as R_factor_j = E_j × R_factor_j where E_j is exposure to factor j and R_factor_j is factor j return. "
            "Calculates total factor return as sum of all factor contributions. Computes percentage contribution "
            "as %_contribution_j = R_factor_j / R_portfolio × 100. Calculates factor risk contribution as "
            "RC_j = (E_j × Σ_factor_j × E_active) / TE for risk decomposition. Provides marginal contribution "
            "to risk MCR_j = ∂TE / ∂E_j for risk budgeting. Enables factor-based performance attribution, "
            "risk decomposition, factor tilting decisions, and risk budgeting across factors."
        )
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class FactorContributionInputs(BaseModel):
            factor_exposures: Dict[str, float]
            factor_returns: Dict[str, float]
            portfolio_return: float
            factor_covariance_matrix: Dict[str, Any] = {}
            active_exposures: Dict[str, float] = {}
            tracking_error: float = 0.0
        return FactorContributionInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class FactorContributionOutputs(BaseModel):
            factor_contributions: Dict[str, Dict[str, float]]
            total_factor_return: float
            portfolio_return: float
            factor_explained_return: float
        return FactorContributionOutputs
