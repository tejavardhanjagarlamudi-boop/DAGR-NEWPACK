from template.block_template import BlockTemplate
from typing import Type, List
from pydantic import BaseModel, Field
import numpy as np
from scipy.stats import chi2

class VaRBacktestingInputs(BaseModel):
    var_series: List[float] = Field(description="VaR series (one per period)")
    actual_returns: List[float] = Field(description="Actual returns for same periods")

class VaRBacktestingOutputs(BaseModel):
    coverage_ratio: float = Field(description="Ratio of actual to expected exceptions")
    exceptions_count: int = Field(description="Number of VaR exceptions")
    var_coverage_warn: bool = Field(description="True if coverage outside acceptable band")
    kupiec_lr: float = Field(description="Kupiec likelihood ratio statistic")
    kupiec_p_value: float = Field(description="Kupiec test p-value")
    expected_exceptions: float = Field(description="Expected number of exceptions under null")

class VaRBacktestingConfig(BaseModel):
    confidence_level: float = 0.95
    warning_band_lower_multiplier: float = 0.5
    warning_band_upper_multiplier: float = 1.5

class VaRBacktestingBlock(BlockTemplate[VaRBacktestingInputs, VaRBacktestingOutputs, VaRBacktestingConfig]):
    """
    Performs Kupiec backtesting for VaR to validate model accuracy.
    
    Kupiec backtesting is a statistical test that evaluates whether the VaR model correctly captures
    the specified confidence level. It tests the null hypothesis that the VaR model is correctly calibrated.
    
    Backtesting Methodology:
    1. Exception Indicator: I_t = 1 if R_t < -VaR_t, else 0
       Binary indicator for each day whether actual return exceeded VaR
    
    2. Exceptions Count: N = ΣI_t over test period (typically 30 days)
       Total number of exceptions observed
    
    3. Expected Exceptions: E[N] = T × (1-α)
       where T = number of days, α = confidence level
       For 95% VaR over 30 days: E[N] = 30 × 0.05 = 1.5
    
    4. Coverage Ratio: coverage = N / E[N]
       Ratio of observed to expected exceptions
       Ideal ratio = 1.0 (exactly as expected)
    
    5. Kupiec Likelihood Ratio Test:
       LR = -2 × ln((α^N × (1-α)^(T-N)) / ((N/T)^N × (1-N/T)^(T-N)))
       Follows chi-square distribution with 1 degree of freedom
       Tests null hypothesis: VaR model is correctly calibrated
    
    6. Warning Threshold: VAR_COVERAGE_WARN if coverage ∉ [0.5×E[N], 1.5×E[N]]
       Warns when exceptions are outside acceptable range
    """
    
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[VaRBacktestingConfig]:
        return VaRBacktestingConfig
    
    def execute(self, *args, **kwargs) -> VaRBacktestingOutputs:
        """
        Execute Kupiec backtesting for VaR.
        
        Processing steps:
        1. Load VaR series and actual returns
        2. Calculate exception indicators
        3. Count exceptions over test period
        4. Calculate expected exceptions
        5. Calculate coverage ratio
        6. Perform Kupiec likelihood ratio test
        7. Check warning thresholds
        8. Return backtesting results
        """
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        var_series = np.array(inputs.var_series) if inputs.var_series else np.array([])
        actual_returns = np.array(inputs.actual_returns) if inputs.actual_returns else np.array([])
        confidence_level = config.confidence_level
        
        if len(var_series) == 0 or len(actual_returns) == 0:
            return VaRBacktestingOutputs(
                coverage_ratio=1.0,
                exceptions_count=0,
                var_coverage_warn=False,
                kupiec_lr=0.0,
                kupiec_p_value=1.0,
                expected_exceptions=0.0
            )
        
        # Ensure arrays are aligned
        min_length = min(len(var_series), len(actual_returns))
        var_series = var_series[:min_length]
        actual_returns = actual_returns[:min_length]
        
        if min_length == 0:
            return VaRBacktestingOutputs(
                coverage_ratio=1.0,
                exceptions_count=0,
                var_coverage_warn=False,
                kupiec_lr=0.0,
                kupiec_p_value=1.0,
                expected_exceptions=0.0
            )
        
        # Calculate exception indicators
        # I_t = 1 if R_t < -VaR_t, else 0
        exceptions = (actual_returns < -var_series).astype(int)
        exceptions_count = int(np.sum(exceptions))
        
        # Expected exceptions
        T = len(actual_returns)
        expected_exceptions = T * (1 - confidence_level)
        
        # Coverage ratio
        coverage_ratio = exceptions_count / expected_exceptions if expected_exceptions > 0 else 0.0
        
        # Kupiec likelihood ratio test
        alpha = confidence_level
        n = exceptions_count
        
        if n > 0 and n < T:
            # Calculate likelihood ratio
            # LR = -2 × ln((α^N × (1-α)^(T-N)) / ((N/T)^N × (1-N/T)^(T-N)))
            p_hat = n / T
            
            numerator = (alpha ** n) * ((1 - alpha) ** (T - n))
            denominator = (p_hat ** n) * ((1 - p_hat) ** (T - n))
            
            if denominator > 0:
                lr = -2 * np.log(numerator / denominator)
            else:
                lr = 0.0
            
            # Chi-square test (1 degree of freedom)
            p_value = 1 - chi2.cdf(lr, 1) if lr > 0 else 1.0
        else:
            lr = 0.0
            p_value = 1.0
        
        # Warning threshold
        # VAR_COVERAGE_WARN if coverage ∉ [lower_multiplier×E[N], upper_multiplier×E[N]]
        warning_band_lower = config.warning_band_lower_multiplier * expected_exceptions
        warning_band_upper = config.warning_band_upper_multiplier * expected_exceptions
        var_coverage_warn = not (warning_band_lower <= exceptions_count <= warning_band_upper)
        
        return VaRBacktestingOutputs(
            coverage_ratio=float(coverage_ratio),
            exceptions_count=int(exceptions_count),
            var_coverage_warn=bool(var_coverage_warn),
            kupiec_lr=float(lr),
            kupiec_p_value=float(p_value),
            expected_exceptions=float(expected_exceptions)
        )
    
    def get_block_name(self) -> str:
        return "VaR Backtesting"
    
    def get_block_description(self) -> str:
        return (
            "Performs \\textbf{Kupiec} backtesting for VaR to validate model accuracy. Calculates exception indicators "
            "$I_t = 1$ if $R_t < -\\mathrm{VaR}_t$, else $I_t = 0$, and counts exceptions $N = \\sum_t I_t$ over the test period. "
            "Calculates expected exceptions $\\mathbb{E}[N] = T(1-\\alpha)$ and coverage ratio "
            "$\\text{coverage} = N / \\mathbb{E}[N]$. "
            "Performs the Kupiec likelihood ratio test: "
            "$\\mathrm{LR} = -2 \\ln\\!\\left( \\frac{\\alpha^N (1-\\alpha)^{T-N}}{(N/T)^N (1-N/T)^{T-N}} \\right)$, "
            "which follows a $\\chi^2$ distribution with $1$ degree of freedom under the null that the "
            "VaR model is correctly calibrated. Sets \\texttt{VAR\\_COVERAGE\\_WARN} if "
            "$\\text{coverage} \\notin [0.5 \\times \\mathbb{E}[N],\\, 1.5 \\times \\mathbb{E}[N]]$. "
            "Ideal coverage ratio is $1.0$ (exactly as expected). Provides statistical validation of VaR model accuracy."
        )
    
    def get_block_inputs(self) -> Type[VaRBacktestingInputs]:
        return VaRBacktestingInputs
    
    def get_block_outputs(self) -> Type[VaRBacktestingOutputs]:
        return VaRBacktestingOutputs
