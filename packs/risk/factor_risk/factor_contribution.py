from template.block_template import BlockTemplate
from typing import Type, Dict, List, Any
from pydantic import BaseModel, Field
import numpy as np

class FactorContributionInputs(BaseModel):
    factor_exposures: Dict[str, float] = Field(description="Portfolio factor exposures")
    factor_returns: Dict[str, float] = Field(description="Factor return series")
    portfolio_return: float = Field(description="Actual portfolio return")
    factor_covariance_matrix: Dict[str, Any] = Field(default_factory=dict, description="Factor covariance matrix")
    active_exposures: Dict[str, float] = Field(default_factory=dict, description="Active factor exposures")
    tracking_error: float = Field(default=0.0, description="Portfolio tracking error")

class FactorContributionOutputs(BaseModel):
    factor_contributions: Dict[str, Dict[str, float]] = Field(description="Per-factor return and risk contribution")
    total_factor_return: float = Field(description="Total return from factors")
    portfolio_return: float = Field(description="Portfolio return")
    factor_explained_return: float = Field(description="Return explained by factors")

class FactorContributionConfig(BaseModel):
    enable_return_contribution: bool = True
    enable_risk_contribution: bool = True
    enable_marginal_contribution: bool = False

class FactorContributionBlock(BlockTemplate[FactorContributionInputs, FactorContributionOutputs, FactorContributionConfig]):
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
    
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[FactorContributionConfig]:
        return FactorContributionConfig
    
    def execute(self, *args, **kwargs) -> FactorContributionOutputs:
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
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        factor_exposures = inputs.factor_exposures
        factor_returns = inputs.factor_returns
        portfolio_return = inputs.portfolio_return
        factor_covariance = inputs.factor_covariance_matrix
        active_exposures = inputs.active_exposures
        tracking_error = inputs.tracking_error
        
        # Calculate factor return contributions
        factor_contributions = {}
        total_factor_return = 0.0
        
        for factor_name in factor_exposures:
            exposure = factor_exposures.get(factor_name, 0.0)
            factor_return = factor_returns.get(factor_name, 0.0)
            
            # Factor return contribution: R_factor_j = E_j × R_factor_j
            return_contribution = exposure * factor_return if config.enable_return_contribution else 0.0
            total_factor_return += return_contribution
            
            # Percentage contribution
            percentage_contribution = (return_contribution / portfolio_return * 100) if portfolio_return != 0 and config.enable_return_contribution else 0.0
            
            # Risk contribution (if data available)
            risk_contribution = 0.0
            if config.enable_risk_contribution and factor_covariance and active_exposures and tracking_error > 0:
                # Simplified risk contribution calculation
                # RC_j = (E_j × Σ_factor_j × E_active) / TE
                factor_var = factor_covariance.get(factor_name, {}).get(factor_name, 0.0) if isinstance(factor_covariance, dict) else 0.0
                active_exp = active_exposures.get(factor_name, 0.0)
                if factor_var > 0:
                    risk_contribution = (exposure * factor_var * active_exp) / tracking_error
            
            # Marginal contribution (if enabled)
            marginal_contribution = 0.0
            if config.enable_marginal_contribution and factor_covariance and tracking_error > 0:
                # Marginal contribution calculation would go here
                pass
            
            factor_contributions[factor_name] = {
                "return_contribution": float(return_contribution),
                "percentage_contribution": float(percentage_contribution),
                "exposure": float(exposure),
                "factor_return": float(factor_return),
                "risk_contribution": float(risk_contribution)
            }
        
        return FactorContributionOutputs(
            factor_contributions=factor_contributions,
            total_factor_return=float(total_factor_return),
            portfolio_return=float(portfolio_return),
            factor_explained_return=float(total_factor_return / portfolio_return * 100) if portfolio_return != 0 else 0.0
        )
    
    def get_block_name(self) -> str:
        return "Factor Contribution"
    
    def get_block_description(self) -> str:
        return (
            "Calculates \\textbf{factor contribution} to portfolio return and risk. Factor \\textbf{return} contribution is "
            "$R_{\\mathrm{factor},j} = E_j \\, f_j$ where $E_j$ is portfolio exposure to factor $j$ and $f_j$ is that factor's return. "
            "\\textbf{Total} factor-explained return is the sum of contributions $\\sum_j R_{\\mathrm{factor},j}$. \\textbf{Percentage} contribution: "
            "$\\%\\,\\mathrm{contrib}_j = \\frac{R_{\\mathrm{factor},j}}{R_{\\mathrm{portfolio}}} \\times 100$. "
            "Factor \\textbf{risk} contribution for decomposition can be written as "
            "$\\mathrm{RC}_j = \\frac{E_j \\, (\\boldsymbol{\\Sigma}_{\\mathrm{factor}} \\mathbf{E}_{\\mathrm{active}})_j}{\\mathrm{TE}}$ "
            "(numerator-style term aligned with the pack's risk decomposition). \\textbf{Marginal} contribution to risk "
            "$\\mathrm{MCR}_j = \\partial \\mathrm{TE} / \\partial E_j$ supports risk budgeting. Enables factor-based performance attribution, "
            "risk decomposition, factor tilting decisions, and risk budgeting across factors."
        )
    
    def get_block_inputs(self) -> Type[FactorContributionInputs]:
        return FactorContributionInputs
    
    def get_block_outputs(self) -> Type[FactorContributionOutputs]:
        return FactorContributionOutputs
