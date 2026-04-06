from template.block_template import BlockTemplate
from typing import Type, List, Dict, Any
from pydantic import BaseModel, Field
import numpy as np

class DurationConvexityInputs(BaseModel):
    security_master: Dict[str, Dict[str, float]] = Field(description="Per-security duration and convexity")
    positions: List[Dict[str, Any]] = Field(description="Portfolio positions")
    yield_curves: Dict[str, Any] = Field(default_factory=dict, description="Yield curve data")

class DurationConvexityOutputs(BaseModel):
    portfolio_duration: float = Field(description="Portfolio duration")
    portfolio_convexity: float = Field(description="Portfolio convexity")
    dv01: float = Field(description="Dollar value of a basis point")
    portfolio_value: float = Field(description="Total portfolio value")
    security_details: List[Dict[str, Any]] = Field(description="Per-security duration/convexity details")

class DurationConvexityConfig(BaseModel):
    enable_duration: bool = True
    enable_convexity: bool = True
    enable_dv01: bool = True

class DurationConvexityBlock(BlockTemplate[DurationConvexityInputs, DurationConvexityOutputs, DurationConvexityConfig]):
    """
    Calculates portfolio duration, convexity, and DV01 from security master data.
    
    Duration and convexity measure interest rate sensitivity of fixed-income securities and portfolios.
    Duration measures first-order price sensitivity, while convexity measures second-order effects.
    
    Duration and Convexity Calculations:
    1. Portfolio Duration (Weighted): D_portfolio = Σ(w_i × D_i)
       where w_i = weight of security i, D_i = duration of security i
       Measures weighted average duration of portfolio
    
    2. Portfolio Convexity (Weighted): C_portfolio = Σ(w_i × C_i)
       where C_i = convexity of security i
       Measures weighted average convexity of portfolio
    
    3. DV01 (Dollar Duration): DV01 = D_portfolio × V_portfolio × 0.0001
       where V_portfolio = portfolio value
       Measures dollar change in portfolio value for 1 basis point change in yield
       Also known as Price Value of a Basis Point (PVBP)
    
    4. Price Sensitivity (First-order): ΔP ≈ -D × P × Δy
       Linear approximation of price change for yield change
    
    5. Price Sensitivity (Second-order): ΔP ≈ -D × P × Δy + 0.5 × C × P × (Δy)²
       More accurate approximation including convexity adjustment
       where Δy = change in yield
    
    Interpretation:
    - Higher duration: More sensitive to interest rate changes
    - Positive convexity: Beneficial (prices rise more than fall for equal yield changes)
    - DV01: Dollar impact of 1 bp yield change (useful for hedging)
    """
    
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[DurationConvexityConfig]:
        return DurationConvexityConfig
    
    def execute(self, *args, **kwargs) -> DurationConvexityOutputs:
        """
        Execute duration and convexity calculation.
        
        Processing steps:
        1. Load security master (duration/convexity), positions, and yield curves
        2. Calculate portfolio value and weights
        3. For each security:
           a. Retrieve duration and convexity from security master
           b. Calculate weighted contribution
        4. Calculate portfolio duration and convexity
        5. Calculate DV01
        6. Return duration, convexity, and DV01 metrics
        """
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        positions = inputs.positions
        security_master = inputs.security_master
        yield_curves = inputs.yield_curves
        
        # Calculate portfolio value and weights
        portfolio_value = sum(p.get('value', p.get('base_currency_value', 0)) for p in positions) if positions else 0.0
        weights = []
        asset_symbols = []
        
        for position in positions:
            asset_value = position.get('value', position.get('base_currency_value', 0))
            weight = asset_value / portfolio_value if portfolio_value > 0 else 0.0
            weights.append(weight)
            asset_symbols.append(position.get('symbol', position.get('security_id', '')))
        
        # Calculate weighted duration and convexity
        portfolio_duration = 0.0
        portfolio_convexity = 0.0
        security_details = []
        
        for i, position in enumerate(positions):
            security_id = position.get('symbol', position.get('security_id', ''))
            security_data = security_master.get(security_id, {})
            
            duration = security_data.get('duration', 0.0) if isinstance(security_data, dict) else 0.0
            convexity = security_data.get('convexity', 0.0) if isinstance(security_data, dict) else 0.0
            weight = weights[i] if i < len(weights) else 0.0
            asset_value = position.get('value', position.get('base_currency_value', 0))
            
            if config.enable_duration:
                portfolio_duration += weight * duration
            if config.enable_convexity:
                portfolio_convexity += weight * convexity
            
            security_details.append({
                "security_id": security_id,
                "weight": float(weight),
                "value": float(asset_value),
                "duration": float(duration),
                "convexity": float(convexity),
                "contribution_duration": float(weight * duration) if config.enable_duration else 0.0,
                "contribution_convexity": float(weight * convexity) if config.enable_convexity else 0.0
            })
        
        # Calculate DV01 (Dollar Duration)
        # DV01 = D_portfolio × V_portfolio × 0.0001
        if config.enable_dv01:
            dv01 = portfolio_duration * portfolio_value * 0.0001
        else:
            dv01 = 0.0
        
        return DurationConvexityOutputs(
            portfolio_duration=float(portfolio_duration),
            portfolio_convexity=float(portfolio_convexity),
            dv01=float(dv01),
            portfolio_value=float(portfolio_value),
            security_details=security_details
        )
    
    def get_block_name(self) -> str:
        return "Duration and Convexity"
    
    def get_block_description(self) -> str:
        return (
            "Calculates portfolio \\textbf{duration}, \\textbf{convexity}, and \\textbf{DV01} from security master data. "
            "Portfolio duration is a weighted average: $D_{\\mathrm{portfolio}} = \\sum_i w_i D_i$ where $w_i$ is weight "
            "and $D_i$ is duration of security $i$. Portfolio convexity is a weighted average: "
            "$C_{\\mathrm{portfolio}} = \\sum_i w_i C_i$. \\textbf{DV01} (dollar duration) measures dollar change for a $1$ bp yield "
            "change: $\\mathrm{DV01} = D_{\\mathrm{portfolio}} \\, V_{\\mathrm{portfolio}} \\, 0.0001$. First-order price sensitivity: "
            "$\\Delta P \\approx -D \\, P \\, \\Delta y$. Second-order (duration--convexity): "
            "$\\Delta P \\approx -D \\, P \\, \\Delta y + \\tfrac{1}{2} C \\, P \\, (\\Delta y)^2$. "
            "Higher duration indicates greater interest rate sensitivity. Positive convexity is beneficial "
            "(prices rise more than they fall for equal yield changes). DV01 is useful for hedging interest rate risk."
        )
    
    def get_block_inputs(self) -> Type[DurationConvexityInputs]:
        return DurationConvexityInputs
    
    def get_block_outputs(self) -> Type[DurationConvexityOutputs]:
        return DurationConvexityOutputs
