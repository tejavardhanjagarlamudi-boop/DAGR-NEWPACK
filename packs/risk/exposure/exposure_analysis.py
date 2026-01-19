from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel
from collections import defaultdict


class ExposureAnalysisBlock(BlockTemplate):
    """Calculates exposure by asset, sector, region."""
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        # Implementation:
        # - Asset Exposure: E_asset_i = V_i
        # - Sector Exposure: E_sector_j = Σ(V_i) for all assets i in sector j
        # - Region Exposure: E_region_k = Σ(V_i) for all assets i in region k
        output_class = self.get_block_outputs()
        
        positions = inputs.positions if hasattr(inputs, 'positions') else []
        security_master = inputs.security_master if hasattr(inputs, 'security_master') else {}
        
        # Calculate total portfolio value
        total_value = sum(p.get('value', 0) for p in positions) if positions else 0.0
        
        # Asset exposures
        asset_exposures = {}
        for position in positions:
            asset_id = position.get('asset_id', '')
            value = position.get('value', 0.0)
            asset_exposures[asset_id] = {
                "absolute": float(value),
                "percentage": float((value / total_value * 100) if total_value > 0 else 0.0)
            }
        
        # Sector and region exposures
        sector_exposures = defaultdict(float)
        region_exposures = defaultdict(float)
        
        for position in positions:
            asset_id = position.get('asset_id', '')
            value = position.get('value', 0.0)
            security_data = security_master.get(asset_id, {})
            sector = security_data.get('sector', 'Unknown')
            region = security_data.get('region', 'Unknown')
            
            sector_exposures[sector] += value
            region_exposures[region] += value
        
        # Convert to percentage
        sector_exposures_pct = {sector: (value / total_value * 100) if total_value > 0 else 0.0 
                                for sector, value in sector_exposures.items()}
        region_exposures_pct = {region: (value / total_value * 100) if total_value > 0 else 0.0 
                                for region, value in region_exposures.items()}
        
        # Net and gross exposure (for long/short)
        long_exposure = sum(p.get('value', 0) for p in positions if p.get('value', 0) > 0)
        short_exposure = abs(sum(p.get('value', 0) for p in positions if p.get('value', 0) < 0))
        net_exposure = long_exposure - short_exposure
        gross_exposure = long_exposure + short_exposure
        
        return output_class(
            asset_exposures=asset_exposures,
            sector_exposures={k: {"absolute": float(v), "percentage": float(sector_exposures_pct[k])} 
                            for k, v in sector_exposures.items()},
            region_exposures={k: {"absolute": float(v), "percentage": float(region_exposures_pct[k])} 
                            for k, v in region_exposures.items()},
            net_exposure=float(net_exposure),
            gross_exposure=float(gross_exposure),
            total_value=float(total_value)
        )
    
    def get_block_name(self) -> str:
        return "ExposureAnalysisBlock"
    
    def get_block_description(self) -> str:
        return "Calculates exposure by asset, sector, region with net/gross exposure"
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class ExposureAnalysisInputs(BaseModel):
            positions: list
            security_master: dict  # {asset_id: {sector: str, region: str}}
        return ExposureAnalysisInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class ExposureAnalysisOutputs(BaseModel):
            asset_exposures: dict
            sector_exposures: dict
            region_exposures: dict
            net_exposure: float
            gross_exposure: float
            total_value: float
        return ExposureAnalysisOutputs

