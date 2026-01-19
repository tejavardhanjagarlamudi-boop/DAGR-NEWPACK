from template.block_template import BlockTemplate
from typing import Type, List, Dict, Any
from pydantic import BaseModel
import numpy as np


class ConcentrationAnalysisBlock(BlockTemplate):
    """
    Calculates concentration metrics including Herfindahl-Hirschman Index (HHI) and top N holdings analysis.
    
    Concentration analysis measures how diversified a portfolio is. High concentration indicates
    that portfolio performance is heavily dependent on a few holdings, increasing risk.
    
    Concentration Metrics:
    1. Herfindahl-Hirschman Index (HHI): HHI = Σ(w_i²) × 10000
       where w_i = weight of holding i (as decimal, e.g., 0.10 for 10%)
       HHI ranges from 0 (perfect diversification) to 10000 (single holding)
       - HHI < 1500: Competitive market (well diversified)
       - HHI 1500-2500: Moderately concentrated
       - HHI > 2500: Highly concentrated
    
    2. Top N Holdings: Sort by weight descending, take top N
       Identifies largest positions in portfolio
    
    3. Top N Concentration: C_N = Σ(w_i) for i in top N holdings
       Percentage of portfolio in top N holdings
    
    4. Effective Number of Holdings: N_eff = 10000 / HHI
       Inverse of HHI (if HHI in [0,10000] scale)
       Measures how many equal-weighted holdings would give same concentration
       Higher N_eff = more diversified
    
    5. Concentration Ratio: CR_N = C_N × 100
       Percentage of portfolio in top N holdings
    
    Interpretation:
    - Lower HHI: More diversified portfolio
    - Higher HHI: More concentrated portfolio (higher risk)
    - Top N concentration: Shows how much is in largest positions
    - Effective holdings: Intuitive measure of diversification
    """
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        """
        Execute concentration analysis calculation.
        
        Processing steps:
        1. Load positions and weights
        2. Calculate portfolio weights if not provided
        3. Calculate HHI: HHI = Σ(w_i²) × 10000
        4. Calculate effective number of holdings
        5. Identify top N holdings
        6. Calculate top N concentration
        7. Return concentration metrics
        """
        output_class = self.get_block_outputs()
        
        positions = inputs.positions if hasattr(inputs, 'positions') else []
        weights = inputs.weights if hasattr(inputs, 'weights') else []
        top_n = inputs.top_n if hasattr(inputs, 'top_n') else 10
        
        # Calculate weights if not provided
        if not weights and positions:
            total_value = sum(p.get('value', p.get('base_currency_value', 0)) for p in positions) if positions else 1.0
            weights = [p.get('value', p.get('base_currency_value', 0)) / total_value if total_value > 0 else 0.0 for p in positions]
        
        if len(weights) == 0:
            return output_class(
                hhi=0.0,
                effective_holdings=0.0,
                top_n_concentration=0.0,
                top_holdings=[],
                total_holdings=0
            )
        
        weights_array = np.array(weights)
        
        # Calculate HHI: HHI = Σ(w_i²) × 10000
        hhi = float(np.sum(weights_array ** 2) * 10000)
        
        # Effective number of holdings: N_eff = 10000 / HHI
        n_eff = 10000 / hhi if hhi > 0 else 0.0
        
        # Top N holdings
        sorted_indices = np.argsort(weights_array)[::-1]  # Descending order
        top_n_indices = sorted_indices[:top_n]
        top_n_weights = weights_array[top_n_indices]
        top_n_concentration = float(np.sum(top_n_weights) * 100)  # As percentage
        
        # Top N holdings list with details
        top_holdings = []
        for idx in top_n_indices:
            if idx < len(positions):
                position = positions[idx]
                top_holdings.append({
                    "rank": len(top_holdings) + 1,
                    "asset_id": position.get('symbol', position.get('asset_id', '')),
                    "weight": float(weights_array[idx] * 100),  # As percentage
                    "value": float(position.get('value', position.get('base_currency_value', 0.0))),
                    "quantity": position.get('quantity', 0.0)
                })
        
        return output_class(
            hhi=float(hhi),
            effective_holdings=float(n_eff),
            top_n_concentration=float(top_n_concentration),
            top_holdings=top_holdings,
            total_holdings=len(positions)
        )
    
    def get_block_name(self) -> str:
        return "ConcentrationAnalysisBlock"
    
    def get_block_description(self) -> str:
        return (
            "Calculates concentration metrics including Herfindahl-Hirschman Index (HHI) and top N holdings analysis. "
            "HHI measures concentration: HHI = Σ(w_i²) × 10000 where w_i is weight of holding i. "
            "HHI ranges from 0 (perfect diversification) to 10000 (single holding). "
            "Calculates effective number of holdings as N_eff = 10000 / HHI (inverse of HHI). "
            "Identifies top N holdings by sorting weights descending. Calculates top N concentration as "
            "C_N = Σ(w_i) for i in top N holdings, expressed as percentage. Concentration ratio CR_N = C_N × 100. "
            "Lower HHI indicates more diversified portfolio, higher HHI indicates concentration risk. "
            "Effective holdings provides intuitive measure of diversification (how many equal-weighted holdings "
            "would give same concentration). Used for risk assessment and diversification monitoring."
        )
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class ConcentrationAnalysisInputs(BaseModel):
            positions: List[Dict[str, Any]]
            weights: List[float] = []
            top_n: int = 10
        return ConcentrationAnalysisInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class ConcentrationAnalysisOutputs(BaseModel):
            hhi: float
            effective_holdings: float
            top_n_concentration: float
            top_holdings: List[Dict[str, Any]]
            total_holdings: int
        return ConcentrationAnalysisOutputs
