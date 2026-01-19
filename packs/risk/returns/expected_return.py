from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel


class ExpectedReturnBlock(BlockTemplate):
    """
    Calculates ex-ante expected return using the Capital Asset Pricing Model (CAPM).
    
    This block calculates the expected return of a portfolio or asset based on its systematic risk (beta)
    relative to the market. CAPM is a fundamental model in modern portfolio theory that describes the
    relationship between systematic risk and expected return.
    
    CAPM Formula:
    E[R] = R_f + β × (E[R_m] - R_f)
    where:
    - E[R] = Expected return of the portfolio/asset
    - R_f = Risk-free rate (typically government bond yield)
    - β = Beta (systematic risk measure, sensitivity to market)
    - E[R_m] = Expected market return
    
    Output Formats:
    - Annualized Expected Return: E[R_annual] in decimal form (e.g., 0.10 for 10%)
    - Daily Expected Return: E[R_daily] = E[R_annual] / 252 (trading days)
    - Basis Points (Annual): E[R_bps] = E[R_annual] × 10000 (e.g., 1000 bps = 10%)
    - Basis Points (Daily): E[R_bps_daily] = E[R_daily] × 10000
    
    Interpretation:
    - Higher beta → Higher expected return (higher risk, higher reward)
    - Beta = 1.0 → Expected return equals market return
    - Beta < 1.0 → Lower expected return than market (defensive)
    - Beta > 1.0 → Higher expected return than market (aggressive)
    """
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        """
        Execute CAPM expected return calculation.
        
        Processing steps:
        1. Extract risk-free rate, beta, and expected market return
        2. Calculate annualized expected return: E[R] = R_f + β × (E[R_m] - R_f)
        3. Convert to daily expected return: E[R_daily] = E[R_annual] / 252
        4. Convert to basis points (annual and daily)
        5. Return all formats
        """
        output_class = self.get_block_outputs()
        
        risk_free_rate = inputs.risk_free_rate if hasattr(inputs, 'risk_free_rate') else 0.0
        beta = inputs.beta if hasattr(inputs, 'beta') else 1.0
        market_return = inputs.market_return if hasattr(inputs, 'market_return') else 0.0
        
        # Calculate expected return using CAPM
        # E[R] = R_f + β × (E[R_m] - R_f)
        expected_return_annual = risk_free_rate + beta * (market_return - risk_free_rate)
        
        # Convert to daily (assuming 252 trading days per year)
        expected_return_daily = expected_return_annual / 252.0
        
        # Convert to basis points
        # 1 basis point = 0.01% = 0.0001
        expected_return_bps = expected_return_annual * 10000
        expected_return_bps_daily = expected_return_daily * 10000
        
        return output_class(
            expected_return_annual=float(expected_return_annual),
            expected_return_daily=float(expected_return_daily),
            expected_return_bps=float(expected_return_bps),
            expected_return_bps_daily=float(expected_return_bps_daily)
        )
    
    def get_block_name(self) -> str:
        return "ExpectedReturnBlock"
    
    def get_block_description(self) -> str:
        return (
            "Calculates ex-ante expected return using the Capital Asset Pricing Model (CAPM). "
            "CAPM formula: E[R] = R_f + β × (E[R_m] - R_f) where R_f is risk-free rate, β is beta "
            "(systematic risk measure), and E[R_m] is expected market return. Converts annualized expected "
            "return to daily basis by dividing by 252 trading days. Provides outputs in multiple formats: "
            "annualized decimal (e.g., 0.10 for 10%), daily decimal, annualized basis points (E[R] × 10000), "
            "and daily basis points. Higher beta portfolios have higher expected returns reflecting greater "
            "systematic risk exposure. Used for forward-looking return expectations and portfolio optimization."
        )
    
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
