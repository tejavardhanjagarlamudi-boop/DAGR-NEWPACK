from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel, Field

class ExpectedReturnInputs(BaseModel):
    risk_free_rate: float = Field(description="Risk-free rate (annual)")
    beta: float = Field(description="Asset or portfolio beta")
    market_return: float = Field(description="Expected market return (annual)")

class ExpectedReturnOutputs(BaseModel):
    expected_return_annual: float = Field(description="CAPM expected return (annual)")
    expected_return_daily: float = Field(description="Expected return (daily)")
    expected_return_bps: float = Field(description="Expected return in basis points (annual)")
    expected_return_bps_daily: float = Field(description="Expected return in basis points (daily)")

class ExpectedReturnConfig(BaseModel):
    trading_days_per_year: int = 252

class ExpectedReturnBlock(BlockTemplate[ExpectedReturnInputs, ExpectedReturnOutputs, ExpectedReturnConfig]):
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
    
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[ExpectedReturnConfig]:
        return ExpectedReturnConfig
    
    def execute(self, *args, **kwargs) -> ExpectedReturnOutputs:
        """
        Execute CAPM expected return calculation.
        
        Processing steps:
        1. Extract risk-free rate, beta, and expected market return
        2. Calculate annualized expected return: E[R] = R_f + β × (E[R_m] - R_f)
        3. Convert to daily expected return: E[R_daily] = E[R_annual] / 252
        4. Convert to basis points (annual and daily)
        5. Return all formats
        """
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        risk_free_rate = inputs.risk_free_rate
        beta = inputs.beta
        market_return = inputs.market_return
        
        # Calculate expected return using CAPM
        # E[R] = R_f + β × (E[R_m] - R_f)
        expected_return_annual = risk_free_rate + beta * (market_return - risk_free_rate)
        
        # Convert to daily (using config trading days per year)
        expected_return_daily = expected_return_annual / float(config.trading_days_per_year)
        
        # Convert to basis points
        # 1 basis point = 0.01% = 0.0001
        expected_return_bps = expected_return_annual * 10000
        expected_return_bps_daily = expected_return_daily * 10000
        
        return ExpectedReturnOutputs(
            expected_return_annual=float(expected_return_annual),
            expected_return_daily=float(expected_return_daily),
            expected_return_bps=float(expected_return_bps),
            expected_return_bps_daily=float(expected_return_bps_daily)
        )
    
    def get_block_name(self) -> str:
        return "Expected Return"
    
    def get_block_description(self) -> str:
        return (
            "Calculates ex-ante \\textbf{expected return} using the \\textbf{Capital Asset Pricing Model (CAPM)}. "
            "CAPM: $\\mathbb{E}[R] = R_f + \\beta \\, (\\mathbb{E}[R_m] - R_f)$ where $R_f$ is the risk-free rate, $\\beta$ is beta "
            "(systematic risk), and $\\mathbb{E}[R_m]$ is expected market return. Converts annualized expected "
            "return to a daily basis by dividing by $252$ trading days. Provides outputs in multiple formats: "
            "annualized decimal (e.g.,\\ $0.10$ for $10\\%$), daily decimal, annualized basis points ($\\mathbb{E}[R] \\times 10^4$), "
            "and daily basis points. Higher-$\\beta$ portfolios have higher expected returns reflecting greater "
            "systematic risk exposure. Used for forward-looking return expectations and portfolio optimization."
        )
    
    def get_block_inputs(self) -> Type[ExpectedReturnInputs]:
        return ExpectedReturnInputs
    
    def get_block_outputs(self) -> Type[ExpectedReturnOutputs]:
        return ExpectedReturnOutputs
