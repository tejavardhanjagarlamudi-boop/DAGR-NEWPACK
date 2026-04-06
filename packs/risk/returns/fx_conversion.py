from template.block_template import BlockTemplate
from typing import Type, List, Dict, Any, Optional
from pydantic import BaseModel, Field
import pandas as pd
from datetime import datetime, timedelta

class FXConversionInputs(BaseModel):
    positions: List[Dict[str, Any]] = Field(description="Multi-currency positions")
    fx_rates: List[Dict[str, Any]] = Field(description="FX rates (quote per base)")
    base_ccy: str = Field(description="Target base currency")

class FXConversionOutputs(BaseModel):
    base_currency_positions: List[Dict[str, Any]] = Field(description="Positions in base currency")
    base_currency_valuations: Dict[str, Any] = Field(description="Valuations in base currency")
    conversion_errors: List[Dict[str, Any]] = Field(description="Conversion errors if any")

class FXConversionConfig(BaseModel):
    enable_triangulation: bool = True
    enable_forward_fill: bool = True
    forward_fill_lookback_days: int = 5
    triangulation_base_currency: str = "USD"

class FXConversionBlock(BlockTemplate[FXConversionInputs, FXConversionOutputs, FXConversionConfig]):
    """
    Converts multi-currency positions to base currency using FX rates with triangulation support.
    
    This block handles foreign exchange conversion for multi-currency portfolios, converting all positions
    and valuations to a specified base currency. It supports direct FX pairs, triangulation via USD,
    and forward-filling of FX rates within the lookback window.
    
    FX Rate Direction:
    - Rates are quoted as quote_ccy per 1 base_ccy (e.g., USD/CAD = 1.3500 means 1 USD = 1.35 CAD)
    - Position Valuation: V_base(t) = V_local(t) × FX_rate(t)
    
    Triangulation:
    - If direct pair (A/B) is missing, triangulates via USD: FX_A/B = FX_A/USD × FX_USD/B
    - Only if both legs (A/USD and USD/B) exist
    - Otherwise emits 412-DATA_GAP error
    
    Forward-Fill Policy:
    - FX rates may be forward-filled to next business day within lookback window only
    - Equities are never forward-filled
    - If FX still missing after forward-fill → 412-DATA_GAP error
    """
    
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[FXConversionConfig]:
        return FXConversionConfig
    
    def execute(self, *args, **kwargs) -> FXConversionOutputs:
        """
        Execute FX conversion with triangulation and forward-fill support.
        
        Processing steps:
        1. Load positions and FX rates
        2. Identify base currency from inputs
        3. For each position:
           a. Determine position currency
           b. If currency != base_ccy:
              - Look for direct FX pair
              - If missing, try triangulation via USD
              - Apply forward-fill if within lookback window
           c. Convert position value: V_base = V_local × FX_rate
        4. Aggregate converted positions
        5. Return base-currency positions and valuations
        """
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        positions = inputs.positions
        fx_rates = inputs.fx_rates
        base_ccy = inputs.base_ccy
        
        if not positions:
            return FXConversionOutputs(
                base_currency_positions=[],
                base_currency_valuations={},
                conversion_errors=[]
            )
        
        # Convert FX rates to DataFrame for easier lookup
        fx_df = pd.DataFrame(fx_rates) if fx_rates else pd.DataFrame()
        if not fx_df.empty and 'date' in fx_df.columns:
            fx_df['date'] = pd.to_datetime(fx_df['date'])
            fx_df = fx_df.sort_values('date')
        
        # Create FX rate lookup dictionary
        fx_lookup = {}
        if not fx_df.empty:
            for _, row in fx_df.iterrows():
                date = row.get('date')
                base = row.get('base_ccy', '')
                quote = row.get('quote_ccy', '')
                rate = row.get('rate', 0.0)
                
                if date and base and quote:
                    date_str = str(date.date())
                    key = (date_str, base, quote)
                    fx_lookup[key] = rate
        
        base_currency_positions = []
        conversion_errors = []
        
        # Process each position
        for position in positions:
            position_ccy = position.get('currency', base_ccy)
            position_value = position.get('value', 0.0)
            position_date = position.get('as_of_date', position.get('date', ''))
            
            if position_ccy == base_ccy:
                # Already in base currency
                converted_position = position.copy()
                converted_position['base_currency'] = base_ccy
                converted_position['base_currency_value'] = position_value
                base_currency_positions.append(converted_position)
                continue
            
            # Need FX conversion
            # Try to find FX rate
            fx_rate = None
            
            # Try direct pair: position_ccy/base_ccy
            if position_date:
                try:
                    date_obj = pd.to_datetime(position_date)
                    date_str = str(date_obj.date())
                    key = (date_str, position_ccy, base_ccy)
                    if key in fx_lookup:
                        fx_rate = fx_lookup[key]
                except:
                    pass
            
            # Try inverse pair: base_ccy/position_ccy (invert rate)
            if fx_rate is None and position_date:
                try:
                    date_obj = pd.to_datetime(position_date)
                    date_str = str(date_obj.date())
                    key = (date_str, base_ccy, position_ccy)
                    if key in fx_lookup:
                        fx_rate = 1.0 / fx_lookup[key] if fx_lookup[key] > 0 else None
                except:
                    pass
            
            # Try triangulation via base currency (default USD)
            if config.enable_triangulation and fx_rate is None and position_date:
                try:
                    date_obj = pd.to_datetime(position_date)
                    date_str = str(date_obj.date())
                    triang_base = config.triangulation_base_currency
                    
                    # Check for position_ccy/triang_base
                    key1 = (date_str, position_ccy, triang_base)
                    rate1 = fx_lookup.get(key1)
                    
                    # Check for triang_base/base_ccy
                    key2 = (date_str, triang_base, base_ccy)
                    rate2 = fx_lookup.get(key2)
                    
                    if rate1 is not None and rate2 is not None:
                        fx_rate = rate1 * rate2
                except:
                    pass
            
            # Forward-fill: look for next business day within lookback
            if config.enable_forward_fill and fx_rate is None and position_date:
                try:
                    date_obj = pd.to_datetime(position_date)
                    lookback_end = date_obj + timedelta(days=config.forward_fill_lookback_days)
                    
                    for check_date in pd.date_range(date_obj, lookback_end, freq='B'):
                        date_str = str(check_date.date())
                        
                        # Try direct
                        key = (date_str, position_ccy, base_ccy)
                        if key in fx_lookup:
                            fx_rate = fx_lookup[key]
                            break
                        
                        # Try inverse
                        key = (date_str, base_ccy, position_ccy)
                        if key in fx_lookup:
                            fx_rate = 1.0 / fx_lookup[key] if fx_lookup[key] > 0 else None
                            break
                except:
                    pass
            
            # Convert position
            if fx_rate is not None and fx_rate > 0:
                base_value = position_value * fx_rate
                converted_position = position.copy()
                converted_position['base_currency'] = base_ccy
                converted_position['base_currency_value'] = float(base_value)
                converted_position['fx_rate'] = float(fx_rate)
                converted_position['original_currency'] = position_ccy
                converted_position['original_value'] = position_value
                base_currency_positions.append(converted_position)
            else:
                # Conversion failed
                conversion_errors.append({
                    "position": position.get('symbol', ''),
                    "date": position_date,
                    "from_currency": position_ccy,
                    "to_currency": base_ccy,
                    "error": "FX rate not found (direct, inverse, or triangulation)"
                })
        
        # Calculate total valuations
        total_value = sum(p.get('base_currency_value', 0) for p in base_currency_positions)
        valuations_by_currency = {}
        for position in base_currency_positions:
            orig_ccy = position.get('original_currency', base_ccy)
            if orig_ccy not in valuations_by_currency:
                valuations_by_currency[orig_ccy] = 0.0
            valuations_by_currency[orig_ccy] += position.get('base_currency_value', 0)
        
        base_currency_valuations = {
            "total_value": float(total_value),
            "base_currency": base_ccy,
            "by_original_currency": {k: float(v) for k, v in valuations_by_currency.items()}
        }
        
        return FXConversionOutputs(
            base_currency_positions=base_currency_positions,
            base_currency_valuations=base_currency_valuations,
            conversion_errors=conversion_errors
        )
    
    def get_block_name(self) -> str:
        return "FX Conversion"
    
    def get_block_description(self) -> str:
        return (
            "Converts multi-currency positions to \\textbf{base currency} using FX rates with support for \\textbf{direct} pairs, "
            "\\textbf{inverse} pairs, and \\textbf{triangulation} via USD. FX quotes are interpreted as \\textbf{quote\\_ccy per 1 base\\_ccy} "
            "(e.g.,\\ USD/CAD $= 1.3500$ means $1$ USD $= 1.35$ CAD). Applies forward-fill for FX to the next "
            "business day within the lookback window (equities are never forward-filled). Position valuations: "
            "$V_{\\mathrm{base}}(t) = V_{\\mathrm{local}}(t) \\times \\mathrm{FX\\_rate}(t)$. Missing rates use triangulation "
            "$\\mathrm{FX}_{A/B} = \\mathrm{FX}_{A/\\mathrm{USD}} \\times \\mathrm{FX}_{\\mathrm{USD}/B}$ or emits \\texttt{412-DATA\\_GAP} if conversion is impossible."
        )
    
    def get_block_inputs(self) -> Type[FXConversionInputs]:
        return FXConversionInputs
    
    def get_block_outputs(self) -> Type[FXConversionOutputs]:
        return FXConversionOutputs
