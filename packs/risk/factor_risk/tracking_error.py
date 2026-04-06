from template.block_template import BlockTemplate
from typing import Type, List, Dict, Any
from pydantic import BaseModel, Field
import numpy as np

class TrackingErrorInputs(BaseModel):
    factor_exposures_portfolio: Dict[str, float] = Field(description="Portfolio factor exposures")
    factor_exposures_benchmark: Dict[str, float] = Field(default_factory=dict, description="Benchmark factor exposures")
    factor_covariance_matrix: Dict[str, Any] = Field(default_factory=dict, description="Factor covariance matrix")
    idiosyncratic_variance: Dict[str, float] = Field(default_factory=dict, description="Idiosyncratic variance by asset")
    weights: List[float] = Field(default_factory=list, description="Portfolio weights")

class TrackingErrorOutputs(BaseModel):
    tracking_error: float = Field(description="Ex-ante tracking error")
    factor_risk: float = Field(description="Factor component of tracking error")
    idiosyncratic_risk: float = Field(description="Idiosyncratic component of tracking error")
    factor_percentage: float = Field(description="Factor risk as % of total")
    idiosyncratic_percentage: float = Field(description="Idiosyncratic risk as % of total")
    active_exposures: Dict[str, float] = Field(description="Portfolio minus benchmark factor exposures")

class TrackingErrorConfig(BaseModel):
    enable_factor_risk: bool = True
    enable_idiosyncratic_risk: bool = True
    enable_breakdown_percentages: bool = True

class TrackingErrorBlock(BlockTemplate[TrackingErrorInputs, TrackingErrorOutputs, TrackingErrorConfig]):
    """
    Calculates ex-ante tracking error with factor vs idiosyncratic risk breakdown.
    
    Tracking error measures the standard deviation of the difference between portfolio and benchmark returns.
    It quantifies how closely a portfolio tracks its benchmark. Ex-ante tracking error is forward-looking,
    calculated from factor exposures and covariance structure rather than historical returns.
    
    Tracking Error Calculation:
    1. Active Factor Exposures: E_active = E_portfolio - E_benchmark
       Difference in factor exposures between portfolio and benchmark
    
    2. Factor Risk: σ_factor² = E_active^T × Σ_factor × E_active
       where Σ_factor = factor covariance matrix
       Measures risk from factor exposures
    
    3. Idiosyncratic Risk: σ_idio² = Σ(w_i² × σ_idio_i²)
       where σ_idio_i² = idiosyncratic variance of asset i
       Measures asset-specific risk (non-factor risk)
    
    4. Total Tracking Error: TE = √(σ_factor² + σ_idio²)
       Combines factor and idiosyncratic risk
    
    5. Factor vs Idiosyncratic Breakdown:
       %_factor = (σ_factor² / TE²) × 100
       %_idio = (σ_idio² / TE²) × 100
    
    Interpretation:
    - Lower tracking error: Portfolio closely tracks benchmark
    - Higher tracking error: Portfolio deviates significantly from benchmark
    - Factor risk: Systematic risk from factor exposures
    - Idiosyncratic risk: Asset-specific risk (diversifiable)
    """
    
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[TrackingErrorConfig]:
        return TrackingErrorConfig
    
    def execute(self, *args, **kwargs) -> TrackingErrorOutputs:
        """
        Execute ex-ante tracking error calculation.
        
        Processing steps:
        1. Load portfolio and benchmark factor exposures
        2. Calculate active factor exposures
        3. Calculate factor risk using covariance matrix
        4. Calculate idiosyncratic risk from asset weights
        5. Calculate total tracking error
        6. Calculate percentage breakdown
        7. Return tracking error and risk decomposition
        """
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        factor_exposures_portfolio = inputs.factor_exposures_portfolio
        factor_exposures_benchmark = inputs.factor_exposures_benchmark
        factor_covariance = inputs.factor_covariance_matrix
        idiosyncratic_variance = inputs.idiosyncratic_variance
        weights = inputs.weights
        
        # Calculate active factor exposures
        # E_active = E_portfolio - E_benchmark
        active_exposures = {}
        all_factors = set(factor_exposures_portfolio.keys()) | set(factor_exposures_benchmark.keys())
        
        for factor in all_factors:
            port_exp = factor_exposures_portfolio.get(factor, 0.0)
            bench_exp = factor_exposures_benchmark.get(factor, 0.0)
            active_exposures[factor] = port_exp - bench_exp
        
        # Calculate factor risk
        # σ_factor² = E_active^T × Σ_factor × E_active
        factor_risk_squared = 0.0
        
        if config.enable_factor_risk and factor_covariance and active_exposures:
            # Convert to numpy for matrix operations
            factor_list = sorted(all_factors)
            active_vector = np.array([active_exposures.get(f, 0.0) for f in factor_list])
            
            # Build covariance matrix
            if isinstance(factor_covariance, dict):
                # Assume factor_covariance is {factor1: {factor1: var, factor2: cov, ...}, ...}
                cov_matrix = np.zeros((len(factor_list), len(factor_list)))
                for i, f1 in enumerate(factor_list):
                    for j, f2 in enumerate(factor_list):
                        if f1 in factor_covariance:
                            if isinstance(factor_covariance[f1], dict):
                                cov_matrix[i, j] = factor_covariance[f1].get(f2, 0.0)
                            else:
                                cov_matrix[i, j] = factor_covariance[f1] if i == j else 0.0
                
                # Calculate factor risk: E_active^T × Σ × E_active
                factor_risk_squared = float(np.dot(active_vector, np.dot(cov_matrix, active_vector)))
            else:
                # Simplified calculation if covariance structure is different
                for factor, exposure in active_exposures.items():
                    factor_var = factor_covariance.get(factor, {}).get(factor, 0.0) if isinstance(factor_covariance, dict) else 0.0
                    factor_risk_squared += exposure ** 2 * factor_var
        
        # Calculate idiosyncratic risk
        # σ_idio² = Σ(w_i² × σ_idio_i²)
        idio_risk_squared = 0.0
        
        if config.enable_idiosyncratic_risk and weights and idiosyncratic_variance:
            for i, weight in enumerate(weights):
                if isinstance(idiosyncratic_variance, dict):
                    # Dict is typed as Dict[str, float], so use string key
                    # Try str(i) first, then try alternative formats if needed (e.g., f"asset_{i}")
                    idio_var_i = idiosyncratic_variance.get(str(i), idiosyncratic_variance.get(f"asset_{i}", 0.0))
                elif isinstance(idiosyncratic_variance, list):
                    idio_var_i = idiosyncratic_variance[i] if i < len(idiosyncratic_variance) else 0.0
                else:
                    idio_var_i = 0.0
                
                idio_risk_squared += weight ** 2 * idio_var_i
        
        # Total tracking error
        # TE = √(σ_factor² + σ_idio²)
        total_te_squared = factor_risk_squared + idio_risk_squared
        tracking_error = np.sqrt(total_te_squared) if total_te_squared > 0 else 0.0
        factor_risk = np.sqrt(factor_risk_squared) if factor_risk_squared > 0 else 0.0
        idiosyncratic_risk = np.sqrt(idio_risk_squared) if idio_risk_squared > 0 else 0.0
        
        # Breakdown percentages
        if config.enable_breakdown_percentages:
            factor_pct = (factor_risk_squared / total_te_squared * 100) if total_te_squared > 0 else 0.0
            idio_pct = (idio_risk_squared / total_te_squared * 100) if total_te_squared > 0 else 0.0
        else:
            factor_pct = 0.0
            idio_pct = 0.0
        
        return TrackingErrorOutputs(
            tracking_error=float(tracking_error),
            factor_risk=float(factor_risk),
            idiosyncratic_risk=float(idiosyncratic_risk),
            factor_percentage=float(factor_pct),
            idiosyncratic_percentage=float(idio_pct),
            active_exposures=active_exposures
        )
    
    def get_block_name(self) -> str:
        return "Tracking Error"
    
    def get_block_description(self) -> str:
        return (
            "Calculates ex-ante \\textbf{tracking error} with \\textbf{factor} vs \\textbf{idiosyncratic} risk breakdown. "
            "Active factor exposures: $\\mathbf{E}_{\\mathrm{active}} = \\mathbf{E}_{\\mathrm{portfolio}} - \\mathbf{E}_{\\mathrm{benchmark}}$. "
            "Factor variance: $\\sigma_{\\mathrm{factor}}^2 = \\mathbf{E}_{\\mathrm{active}}^{\\mathsf{T}} \\, \\boldsymbol{\\Sigma}_{\\mathrm{factor}} \\, \\mathbf{E}_{\\mathrm{active}}$ where $\\boldsymbol{\\Sigma}_{\\mathrm{factor}}$ is the factor covariance matrix. "
            "Idiosyncratic variance: $\\sigma_{\\mathrm{idio}}^2 = \\sum_i w_i^2 \\, \\sigma_{\\mathrm{idio},i}^2$. "
            "Total tracking error: $\\mathrm{TE} = \\sqrt{ \\sigma_{\\mathrm{factor}}^2 + \\sigma_{\\mathrm{idio}}^2 }$. Provides percentage breakdown of factor vs idiosyncratic risk. Lower TE means the portfolio "
            "tracks the benchmark more closely. Factor risk is systematic; idiosyncratic risk is diversifiable. Forward-looking, based "
            "on current exposures rather than realized returns."
        )
    
    def get_block_inputs(self) -> Type[TrackingErrorInputs]:
        return TrackingErrorInputs
    
    def get_block_outputs(self) -> Type[TrackingErrorOutputs]:
        return TrackingErrorOutputs
