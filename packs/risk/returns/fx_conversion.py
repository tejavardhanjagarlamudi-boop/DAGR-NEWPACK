from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel


class FXConversionBlock(BlockTemplate):
    """Converts multi-currency positions to base currency."""
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        # Placeholder implementation - actual logic would:
        # - Convert using FX_rate = quote_ccy / base_ccy
        # - Handle triangulation if direct pair missing: FX_A/B = FX_A/USD × FX_USD/B
        # - Forward-fill FX rates to next business day within lookback window
        output_class = self.get_block_outputs()
        return output_class(
            base_currency_positions=inputs.positions if hasattr(inputs, 'positions') else [],
            base_currency_valuations={}
        )
    
    def get_block_name(self) -> str:
        return "FXConversionBlock"
    
    def get_block_description(self) -> str:
        return "Converts multi-currency positions to base currency using FX rates with triangulation support"
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class FXConversionInputs(BaseModel):
            positions: list
            fx_rates: list
            base_ccy: str
        return FXConversionInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class FXConversionOutputs(BaseModel):
            base_currency_positions: list
            base_currency_valuations: dict
        return FXConversionOutputs

