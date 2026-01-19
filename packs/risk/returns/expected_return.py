from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel


class ExpectedReturnBlock(BlockTemplate):
    """Calculates ex-ante expected return (CAPM)."""
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        # Implementation:
        # - CAPM Expected Return: E[R] = R_f + β × (E[R_m] - R_f)
        # - Daily Expected Return: E[R_daily] = (E[R_annual] / 252)
        # - Basis Points: E[R_bps] = E[R] × 10000
        output_class = self.get_block_outputs()
        
        risk_free_rate = inputs.risk_free_rate if hasattr(inputs, 'risk_free_rate') else 0.0
        beta = inputs.beta if hasattr(inputs, 'beta') else 1.0
        market_return = inputs.market_return if hasattr(inputs, 'market_return') else 0.0
        
        # Calculate expected return
        expected_return_annual = risk_free_rate + beta * (market_return - risk_free_rate)
        expected_return_daily = expected_return_annual / 252.0
        expected_return_bps = expected_return_annual * 10000
        expected_return_bps_daily = expected_return_daily * 10000
        
        return output_class(
            expected_return_annual=expected_return_annual,
            expected_return_daily=expected_return_daily,
            expected_return_bps=expected_return_bps,
            expected_return_bps_daily=expected_return_bps_daily
        )
    
    def get_block_name(self) -> str:
        return "ExpectedReturnBlock"
    
    def get_block_description(self) -> str:
        return "Calculates ex-ante expected return using CAPM (bps/day & annualized)"
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class ExpectedReturnInputs(BaseModel):
            risk_free_rate: float
            beta: float
            market_return: float
        return ExpectedReturnInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class ExpectedReturnOutputs(BaseModel):
            expected_return_annual: float
            expected_return_daily: float
            expected_return_bps: float
            expected_return_bps_daily: float
        return ExpectedReturnOutputs

