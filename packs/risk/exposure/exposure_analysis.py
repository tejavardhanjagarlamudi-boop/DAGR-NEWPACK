from template.block_template import BlockTemplate
from typing import Type, List, Dict, Any
from pydantic import BaseModel, Field
from collections import defaultdict
import pandas as pd

class ExposureAnalysisInputs(BaseModel):
    positions: List[Dict[str, Any]] = Field(description="Portfolio positions")
    security_master: Dict[str, Dict[str, str]] = Field(description="Asset sector and region mapping")

class ExposureAnalysisOutputs(BaseModel):
    asset_exposures: Dict[str, Dict[str, float]] = Field(description="Exposure by asset")
    sector_exposures: Dict[str, Dict[str, Any]] = Field(description="Exposure by sector")
    region_exposures: Dict[str, Dict[str, Any]] = Field(description="Exposure by region")
    net_exposure: float = Field(description="Net long minus short exposure")
    gross_exposure: float = Field(description="Total gross exposure")
    long_exposure: float = Field(description="Total long exposure")
    short_exposure: float = Field(description="Total short exposure")
    total_value: float = Field(description="Total portfolio value")

class ExposureAnalysisConfig(BaseModel):
    enable_asset_exposure: bool = True
    enable_sector_exposure: bool = True
    enable_region_exposure: bool = True
    enable_net_gross_exposure: bool = True

class ExposureAnalysisBlock(BlockTemplate[ExposureAnalysisInputs, ExposureAnalysisOutputs, ExposureAnalysisConfig]):
    """
    Calculates portfolio exposure by asset, sector, and region with net/gross exposure analysis.
    
    Exposure analysis provides a comprehensive view of portfolio composition across multiple dimensions.
    It helps identify concentration risks, sector tilts, geographic exposure, and long/short positioning.
    
    Exposure Calculations:
    1. Asset Exposure: E_asset_i = V_i (absolute value) or E_asset_i = w_i × 100 (% of portfolio)
       Individual asset exposure in absolute terms or as percentage
    
    2. Sector Exposure: E_sector_j = Σ(V_i) for all assets i in sector j
       Aggregates exposure by sector classification
    
    3. Region Exposure: E_region_k = Σ(V_i) for all assets i in region k
       Aggregates exposure by geographic region
    
    4. Percentage Exposure: %_exposure = E_dimension / V_total × 100
       Converts absolute exposure to percentage of total portfolio
    
    5. Net Exposure (for long/short): E_net = E_long - E_short
       Difference between long and short positions
       Positive = net long, Negative = net short
    
    6. Gross Exposure: E_gross = E_long + |E_short|
       Sum of absolute long and short positions
       Measures total market exposure including leverage
    
    Use Cases:
    - Concentration analysis: Identify over-concentration in sectors/regions
    - Risk limits: Monitor exposure limits by dimension
    - Regulatory reporting: Report exposures by sector/region
    - Portfolio construction: Ensure diversification across dimensions
    """
    
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[ExposureAnalysisConfig]:
        return ExposureAnalysisConfig
    
    def execute(self, *args, **kwargs) -> ExposureAnalysisOutputs:
        """
        Execute exposure analysis across multiple dimensions.
        
        Processing steps:
        1. Load positions and security master (sector/region tags)
        2. Calculate total portfolio value
        3. Calculate asset-level exposures
        4. Aggregate exposures by sector
        5. Aggregate exposures by region
        6. Calculate net and gross exposure
        7. Return comprehensive exposure tables
        """
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        positions = inputs.positions
        security_master = inputs.security_master
        
        # Calculate total portfolio value
        total_value = sum(p.get('value', p.get('base_currency_value', 0)) for p in positions) if positions else 0.0
        
        # Asset exposures
        asset_exposures = {}
        long_exposure = 0.0
        short_exposure = 0.0
        
        if config.enable_asset_exposure:
            for position in positions:
                asset_id = position.get('symbol', position.get('asset_id', ''))
                value = position.get('value', position.get('base_currency_value', 0))
                
                asset_exposures[asset_id] = {
                    "absolute": float(value),
                    "percentage": float((value / total_value * 100) if total_value > 0 else 0.0),
                    "quantity": position.get('quantity', 0.0)
                }
                
                # Track long/short
                if config.enable_net_gross_exposure:
                    if value > 0:
                        long_exposure += value
                    else:
                        short_exposure += abs(value)
        
        # Sector and region exposures
        sector_exposures: Dict[str, float] = defaultdict(float)
        region_exposures: Dict[str, float] = defaultdict(float)
        
        if config.enable_sector_exposure or config.enable_region_exposure:
            for position in positions:
                asset_id = position.get('symbol', position.get('asset_id', ''))
                value = position.get('value', position.get('base_currency_value', 0))
                security_data = security_master.get(asset_id, {})
                
                sector = security_data.get('sector', 'Unknown') if isinstance(security_data, dict) else 'Unknown'
                region = security_data.get('region', 'Unknown') if isinstance(security_data, dict) else 'Unknown'
                
                if config.enable_sector_exposure:
                    sector_exposures[sector] += value
                if config.enable_region_exposure:
                    region_exposures[region] += value
        
        # Convert to percentage and format
        sector_exposures_formatted = {}
        for sector, value in sector_exposures.items():
            sector_exposures_formatted[sector] = {
                "absolute": float(value),
                "percentage": float((value / total_value * 100) if total_value > 0 else 0.0),
                "count": sum(1 for p in positions if security_master.get(p.get('symbol', ''), {}).get('sector') == sector)
            }
        
        region_exposures_formatted = {}
        for region, value in region_exposures.items():
            region_exposures_formatted[region] = {
                "absolute": float(value),
                "percentage": float((value / total_value * 100) if total_value > 0 else 0.0),
                "count": sum(1 for p in positions if security_master.get(p.get('symbol', ''), {}).get('region') == region)
            }
        
        # Net and gross exposure
        if config.enable_net_gross_exposure:
            net_exposure = long_exposure - short_exposure
            gross_exposure = long_exposure + short_exposure
        else:
            net_exposure = 0.0
            gross_exposure = 0.0
        
        return ExposureAnalysisOutputs(
            asset_exposures=asset_exposures,
            sector_exposures=sector_exposures_formatted,
            region_exposures=region_exposures_formatted,
            net_exposure=float(net_exposure),
            gross_exposure=float(gross_exposure),
            long_exposure=float(long_exposure),
            short_exposure=float(short_exposure),
            total_value=float(total_value)
        )
    
    def get_block_name(self) -> str:
        return "Exposure Analysis"
    
    def get_block_description(self) -> str:
        return (
            "Calculates portfolio \\textbf{exposure} by \\textbf{asset}, \\textbf{sector}, and \\textbf{region} with \\textbf{net} / \\textbf{gross} analysis. "
            "Asset exposure: $E_{\\mathrm{asset},i} = V_i$ (absolute) or $w_i \\times 100$ (percentage). Sector exposure aggregates "
            "within sector $j$: $E_{\\mathrm{sector},j} = \\sum_{i \\in j} V_i$. Region exposure aggregates within region $k$: "
            "$E_{\\mathrm{region},k} = \\sum_{i \\in k} V_i$. Percentage exposure: "
            "$\\% = \\frac{E_{\\mathrm{dimension}}}{V_{\\mathrm{total}}} \\times 100$. For long/short books, \\textbf{net} exposure "
            "$E_{\\mathrm{net}} = E_{\\mathrm{long}} - E_{\\mathrm{short}}$ (positive = net long, negative = net short) and \\textbf{gross} "
            "$E_{\\mathrm{gross}} = E_{\\mathrm{long}} + |E_{\\mathrm{short}}|$ (scaled exposure including leverage). "
            "Surfaces concentration, sector tilts, geography, and directional positioning. "
            "Used for limits, regulatory views, and portfolio construction."
        )
    
    def get_block_inputs(self) -> Type[ExposureAnalysisInputs]:
        return ExposureAnalysisInputs
    
    def get_block_outputs(self) -> Type[ExposureAnalysisOutputs]:
        return ExposureAnalysisOutputs
