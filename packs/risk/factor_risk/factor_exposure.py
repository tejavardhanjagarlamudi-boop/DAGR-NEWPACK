from template.block_template import BlockTemplate
from typing import Type, List, Dict, Any
from pydantic import BaseModel, Field
import numpy as np

class FactorExposureInputs(BaseModel):
    factor_loadings: Dict[str, Any] = Field(description="Per-symbol factor loadings or betas")
    positions: List[Dict[str, Any]] = Field(description="Portfolio positions")

class FactorExposureOutputs(BaseModel):
    factor_exposure_matrix: Dict[str, float] = Field(description="Portfolio factor exposures")
    portfolio_weights: List[float] = Field(description="Asset weights in portfolio")
    exposure_contributions: Dict[str, List[Dict[str, Any]]] = Field(description="Per-factor exposure breakdown")

class FactorExposureConfig(BaseModel):
    normalize_weights: bool = True

class FactorExposureBlock(BlockTemplate[FactorExposureInputs, FactorExposureOutputs, FactorExposureConfig]):
    """
    Calculates portfolio factor exposures from uploaded betas/factor loadings and positions.
    
    Factor exposure analysis decomposes portfolio risk and return into systematic factor components.
    This block calculates how much exposure the portfolio has to various risk factors (e.g., market,
    size, value, momentum, sector, region factors).
    
    Factor Exposure Calculation:
    1. Factor Loading: β_i,j = exposure of asset i to factor j (from uploaded data)
       Represents sensitivity of asset i to movements in factor j
    
    2. Portfolio Factor Exposure: E_j = Σ(w_i × β_i,j)
       Weighted sum of individual asset factor loadings
       where w_i = weight of asset i in portfolio
       Measures total portfolio exposure to factor j
    
    3. Factor Exposure Matrix: E = [E_1, E_2, ..., E_k] for k factors
       Vector of portfolio exposures to all factors
    
    4. Exposure Contribution: E_i,j = w_i × β_i,j
       Contribution of asset i to portfolio's exposure to factor j
       Useful for identifying which assets drive factor exposures
    
    Use Cases:
    - Risk decomposition: Understand sources of portfolio risk
    - Factor tilts: Identify intentional or unintentional factor bets
    - Risk budgeting: Allocate risk across factors
    - Performance attribution: Explain returns through factor exposures
    """
    
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[FactorExposureConfig]:
        return FactorExposureConfig
    
    def execute(self, *args, **kwargs) -> FactorExposureOutputs:
        """
        Execute factor exposure calculation.
        
        Processing steps:
        1. Load positions and factor loadings
        2. Calculate portfolio weights from position values
        3. For each factor:
           a. Extract factor loadings for all assets
           b. Calculate portfolio exposure: E_j = Σ(w_i × β_i,j)
           c. Calculate exposure contributions by asset
        4. Build factor exposure matrix
        5. Return exposures and contributions
        """
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        positions = inputs.positions
        factor_loadings = inputs.factor_loadings
        
        # Calculate portfolio weights
        total_value = sum(p.get('value', p.get('base_currency_value', 0)) for p in positions) if positions else 1.0
        weights = []
        asset_symbols = []
        
        for position in positions:
            asset_value = position.get('value', position.get('base_currency_value', 0))
            if config.normalize_weights:
                weight = asset_value / total_value if total_value > 0 else 0.0
            else:
                weight = asset_value
            weights.append(weight)
            asset_symbols.append(position.get('symbol', position.get('asset_id', '')))
        
        # Calculate factor exposures
        factor_exposure_matrix = {}
        exposure_contributions = {}
        
        if factor_loadings and len(weights) > 0:
            # Get all factor names
            all_factors: set[str] = set()
            for symbol, loadings in factor_loadings.items():
                if isinstance(loadings, dict):
                    all_factors.update(loadings.keys())
            
            # Calculate portfolio exposure for each factor
            for factor_name in all_factors:
                portfolio_exposure = 0.0
                contributions = []
                
                for i, symbol in enumerate(asset_symbols):
                    weight = weights[i] if i < len(weights) else 0.0
                    
                    # Get factor loading for this asset
                    asset_loadings = factor_loadings.get(symbol, {})
                    if isinstance(asset_loadings, dict):
                        loading = asset_loadings.get(factor_name, 0.0)
                    elif isinstance(asset_loadings, list):
                        # Assume factor_loadings is a list indexed by factor position
                        factor_index = list(all_factors).index(factor_name) if factor_name in all_factors else -1
                        loading = asset_loadings[factor_index] if 0 <= factor_index < len(asset_loadings) else 0.0
                    else:
                        loading = 0.0
                    
                    # Contribution: E_i,j = w_i × β_i,j
                    contribution = weight * loading
                    portfolio_exposure += contribution
                    
                    contributions.append({
                        "asset": symbol,
                        "weight": float(weight),
                        "loading": float(loading),
                        "contribution": float(contribution)
                    })
                
                factor_exposure_matrix[factor_name] = float(portfolio_exposure)
                exposure_contributions[factor_name] = contributions
        
        return FactorExposureOutputs(
            factor_exposure_matrix=factor_exposure_matrix,
            portfolio_weights=weights,
            exposure_contributions=exposure_contributions
        )
    
    def get_block_name(self) -> str:
        return "Factor Exposure"
    
    def get_block_description(self) -> str:
        return (
            "Calculates portfolio \\textbf{factor exposures} from uploaded betas/factor loadings and positions. "
            "Factor loading $\\beta_{i,j}$ is the exposure of asset $i$ to factor $j$. Portfolio exposure to factor $j$ is "
            "$E_j = \\sum_i w_i \\, \\beta_{i,j}$ where $w_i$ is the weight of asset $i$. Builds the exposure vector "
            "$\\mathbf{E} = [E_1,\\ldots,E_k]$ for $k$ factors. \\textbf{Contributions} $E_{i,j} = w_i \\, \\beta_{i,j}$ "
            "show which holdings drive each factor. Supports risk decomposition, factor tilt analysis, "
            "risk budgeting, and performance attribution. Factor exposures explain sources of portfolio "
            "risk and return beyond single-name selection."
        )
    
    def get_block_inputs(self) -> Type[FactorExposureInputs]:
        return FactorExposureInputs
    
    def get_block_outputs(self) -> Type[FactorExposureOutputs]:
        return FactorExposureOutputs
