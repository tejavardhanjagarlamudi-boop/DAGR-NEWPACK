from template.block_template import BlockTemplate
from typing import Type, List
from pydantic import BaseModel, Field
import numpy as np

class ExpectedShortfallInputs(BaseModel):
    historical_returns: List[float] = Field(description="Historical return series")
    var_threshold: float = Field(description="VaR threshold (confidence level, e.g. 0.95)")

class ExpectedShortfallOutputs(BaseModel):
    es_value: float = Field(description="Expected shortfall (conditional VaR)")
    cvar_value: float = Field(description="Conditional value at risk (same as ES)")
    confidence_level: float = Field(description="Confidence level used")
    tail_return_count: int = Field(description="Number of returns in tail")

class ExpectedShortfallConfig(BaseModel):
    confidence_level: float = 0.95

class ExpectedShortfallBlock(BlockTemplate[ExpectedShortfallInputs, ExpectedShortfallOutputs, ExpectedShortfallConfig]):
    """
    Calculates Expected Shortfall (ES), also known as Conditional Value at Risk (CVaR).
    
    Expected Shortfall is a risk measure that estimates the expected loss given that the loss exceeds
    the VaR threshold. It provides a more comprehensive view of tail risk than VaR alone, as it considers
    the magnitude of losses beyond the VaR level.
    
    Expected Shortfall Definition:
    ES_α = -E[R | R ≤ -VaR_α]
    The negative of the expected return conditional on being in the tail (below VaR threshold)
    
    Calculation Methods:
    1. Historical Simulation ES:
       - Filter returns: R_tail = {R_i : R_i ≤ -VaR_α}
       - ES_α = -mean(R_tail)
       - Average of all returns below VaR threshold
    
    2. Continuous Formula:
       ES_α = (1/(1-α)) × ∫_{-∞}^{-VaR_α} R × f(R) dR
       where f(R) = probability density function of returns
       For discrete distributions, this reduces to the average of tail returns
    
    Advantages over VaR:
    - Coherent risk measure (satisfies subadditivity)
    - Considers magnitude of tail losses, not just threshold
    - More sensitive to tail risk
    - Better for risk management and capital allocation
    
    Interpretation:
    - ES is always ≥ VaR (more conservative)
    - Higher ES indicates greater tail risk
    - ES represents expected loss in worst (1-α)% of scenarios
    """
    
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[ExpectedShortfallConfig]:
        return ExpectedShortfallConfig
    
    def execute(self, *args, **kwargs) -> ExpectedShortfallOutputs:
        """
        Execute Expected Shortfall calculation from historical returns and VaR threshold.
        
        Processing steps:
        1. Load historical returns and VaR threshold
        2. Filter returns that are below VaR threshold
        3. Calculate mean of tail returns
        4. ES = -mean(tail returns)
        5. Return ES/CVaR value
        """
        inputs = self._extract_inputs(*args, **kwargs)
        
        historical_returns = np.array(inputs.historical_returns) if inputs.historical_returns else np.array([])
        var_threshold = inputs.var_threshold
        config = self.get_config()
        confidence_level = config.confidence_level
        
        if len(historical_returns) == 0 or var_threshold <= 0:
            return ExpectedShortfallOutputs(
                es_value=0.0,
                cvar_value=0.0,
                confidence_level=confidence_level,
                tail_return_count=0
            )
        
        # Filter returns below VaR threshold
        # R_tail = {R_i : R_i ≤ -VaR_α}
        tail_returns = historical_returns[historical_returns <= -var_threshold]
        
        if len(tail_returns) > 0:
            # ES_α = -mean(R_tail)
            es_value = -float(np.mean(tail_returns))
            cvar_value = es_value  # CVaR is same as ES
            tail_return_count = len(tail_returns)
        else:
            # If no tail returns, ES equals VaR (conservative fallback)
            es_value = var_threshold
            cvar_value = var_threshold
            tail_return_count = 0
        
        return ExpectedShortfallOutputs(
            es_value=float(es_value),
            cvar_value=float(cvar_value),
            confidence_level=confidence_level,
            tail_return_count=int(tail_return_count)
        )
    
    def get_block_name(self) -> str:
        return "Expected Shortfall"
    
    def get_block_description(self) -> str:
        return (
            "Calculates \\textbf{Expected Shortfall (ES)}, also known as \\textbf{Conditional Value at Risk (CVaR)}. "
            "ES measures the expected loss given that the loss exceeds the VaR threshold: "
            "$\\mathrm{ES}_\\alpha = -\\mathbb{E}[R \\mid R \\le -\\mathrm{VaR}_\\alpha]$. "
            "For historical simulation, filter returns below the VaR threshold and compute ES as the negative mean of tail returns: "
            "$\\mathrm{ES}_\\alpha = -\\mathrm{mean}(R_{\\mathrm{tail}})$ where "
            "$R_{\\mathrm{tail}} = \\{ R_i : R_i \\le -\\mathrm{VaR}_\\alpha \\}$. "
            "Provides a more comprehensive view of tail risk than VaR alone by considering the magnitude of losses beyond the VaR level. "
            "$\\mathrm{ES}_\\alpha \\ge \\mathrm{VaR}_\\alpha$ always, and ES is a \\textbf{coherent} risk measure that satisfies \\textbf{subadditivity}. "
            "Higher ES indicates greater tail risk. Represents the expected loss in the worst $(1-\\alpha)$ fraction of scenarios."
        )
    
    def get_block_inputs(self) -> Type[ExpectedShortfallInputs]:
        return ExpectedShortfallInputs
    
    def get_block_outputs(self) -> Type[ExpectedShortfallOutputs]:
        return ExpectedShortfallOutputs
