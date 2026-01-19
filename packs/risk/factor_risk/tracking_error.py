from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel
import numpy as np


class TrackingErrorBlock(BlockTemplate):
    """Calculates ex-ante tracking error."""
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        # Implementation:
        # - Active Factor Exposures: E_active = E_portfolio - E_benchmark
        # - Factor Risk: σ_factor² = E_active^T × Σ_factor × E_active
        # - Idiosyncratic Risk: σ_idio² = Σ(w_i² × σ_idio_i²)
        # - Total Tracking Error: TE = √(σ_factor² + σ_idio²)
        output_class = self.get_block_outputs()
        
        factor_exposures_portfolio = inputs.factor_exposures_portfolio if hasattr(inputs, 'factor_exposures_portfolio') else {}
        factor_exposures_benchmark = inputs.factor_exposures_benchmark if hasattr(inputs, 'factor_exposures_benchmark') else {}
        factor_covariance = inputs.factor_covariance_matrix if hasattr(inputs, 'factor_covariance_matrix') else {}
        idiosyncratic_var = inputs.idiosyncratic_variance if hasattr(inputs, 'idiosyncratic_variance') else {}
        weights = inputs.weights if hasattr(inputs, 'weights') else []
        
        # Calculate active exposures
        active_exposures = {}
        for factor in factor_exposures_portfolio:
            port_exp = factor_exposures_portfolio.get(factor, 0.0)
            bench_exp = factor_exposures_benchmark.get(factor, 0.0)
            active_exposures[factor] = port_exp - bench_exp
        
        # Calculate factor risk (simplified)
        factor_risk_squared = 0.0
        if factor_covariance and active_exposures:
            # Simplified calculation - would need proper matrix multiplication in full implementation
            for factor, exposure in active_exposures.items():
                factor_var = factor_covariance.get(factor, {}).get(factor, 0.0)
                factor_risk_squared += exposure ** 2 * factor_var
        
        # Calculate idiosyncratic risk
        idio_risk_squared = 0.0
        if weights and idiosyncratic_var:
            for i, w in enumerate(weights):
                idio_var_i = idiosyncratic_var.get(i, 0.0) if isinstance(idiosyncratic_var, dict) else 0.0
                idio_risk_squared += w ** 2 * idio_var_i
        
        # Total tracking error
        total_te_squared = factor_risk_squared + idio_risk_squared
        tracking_error = np.sqrt(total_te_squared) if total_te_squared > 0 else 0.0
        
        # Breakdown percentages
        factor_pct = (factor_risk_squared / total_te_squared * 100) if total_te_squared > 0 else 0.0
        idio_pct = (idio_risk_squared / total_te_squared * 100) if total_te_squared > 0 else 0.0
        
        return output_class(
            tracking_error=float(tracking_error),
            factor_risk=float(np.sqrt(factor_risk_squared)),
            idiosyncratic_risk=float(np.sqrt(idio_risk_squared)),
            factor_percentage=float(factor_pct),
            idiosyncratic_percentage=float(idio_pct)
        )
    
    def get_block_name(self) -> str:
        return "TrackingErrorBlock"
    
    def get_block_description(self) -> str:
        return "Calculates ex-ante tracking error with factor vs idiosyncratic risk breakdown"
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class TrackingErrorInputs(BaseModel):
            factor_exposures_portfolio: dict
            factor_exposures_benchmark: dict = {}
            factor_covariance_matrix: dict = {}
            idiosyncratic_variance: dict = {}
            weights: list = []
        return TrackingErrorInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class TrackingErrorOutputs(BaseModel):
            tracking_error: float
            factor_risk: float
            idiosyncratic_risk: float
            factor_percentage: float
            idiosyncratic_percentage: float
        return TrackingErrorOutputs

