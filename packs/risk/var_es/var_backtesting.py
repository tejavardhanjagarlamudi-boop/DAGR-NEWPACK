from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel
import numpy as np
from scipy.stats import chi2


class VaRBacktestingBlock(BlockTemplate):
    """Kupiec backtesting for VaR."""
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        # Implementation:
        # - Exception Indicator: I_t = 1 if R_t < -VaR_t, else 0
        # - Exceptions Count: N = ΣI_t
        # - Expected Exceptions: E[N] = T × (1-α)
        # - Coverage Ratio: coverage = N / E[N]
        # - Kupiec Test: LR = -2 × ln((α^N × (1-α)^(T-N)) / ((N/T)^N × (1-N/T)^(T-N)))
        output_class = self.get_block_outputs()
        
        var_series = np.array(inputs.var_series) if hasattr(inputs, 'var_series') and inputs.var_series else np.array([])
        actual_returns = np.array(inputs.actual_returns) if hasattr(inputs, 'actual_returns') and inputs.actual_returns else np.array([])
        confidence_level = inputs.confidence_level if hasattr(inputs, 'confidence_level') else 0.95
        
        if len(var_series) > 0 and len(actual_returns) > 0 and len(var_series) == len(actual_returns):
            # Calculate exceptions
            exceptions = (actual_returns < -var_series).astype(int)
            exceptions_count = int(np.sum(exceptions))
            
            # Expected exceptions
            T = len(actual_returns)
            expected_exceptions = T * (1 - confidence_level)
            
            # Coverage ratio
            coverage_ratio = exceptions_count / expected_exceptions if expected_exceptions > 0 else 0.0
            
            # Kupiec test
            if exceptions_count > 0 and exceptions_count < T:
                alpha = confidence_level
                n = exceptions_count
                p_hat = n / T
                
                # Likelihood ratio
                lr = -2 * (np.log(alpha ** n * (1 - alpha) ** (T - n)) - 
                           np.log(p_hat ** n * (1 - p_hat) ** (T - n)))
                
                # Chi-square test (1 degree of freedom)
                p_value = 1 - chi2.cdf(lr, 1)
            else:
                lr = 0.0
                p_value = 1.0
            
            # Warning flag
            warning_band_lower = 0.5 * expected_exceptions
            warning_band_upper = 1.5 * expected_exceptions
            var_coverage_warn = not (warning_band_lower <= exceptions_count <= warning_band_upper)
        else:
            exceptions_count = 0
            coverage_ratio = 1.0
            lr = 0.0
            p_value = 1.0
            var_coverage_warn = False
        
        return output_class(
            coverage_ratio=coverage_ratio,
            exceptions_count=exceptions_count,
            var_coverage_warn=var_coverage_warn,
            kupiec_lr=lr,
            kupiec_p_value=p_value
        )
    
    def get_block_name(self) -> str:
        return "VaRBacktestingBlock"
    
    def get_block_description(self) -> str:
        return "Kupiec backtesting for VaR with coverage ratio and warning flags"
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class VaRBacktestingInputs(BaseModel):
            var_series: list
            actual_returns: list
            confidence_level: float = 0.95
        return VaRBacktestingInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class VaRBacktestingOutputs(BaseModel):
            coverage_ratio: float
            exceptions_count: int
            var_coverage_warn: bool
            kupiec_lr: float
            kupiec_p_value: float
        return VaRBacktestingOutputs

