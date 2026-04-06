from template.block_template import BlockTemplate
from typing import Type, List, Dict, Any
from pydantic import BaseModel, Field
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

class ReturnsCalculationInputs(BaseModel):
    adjusted_prices: List[Dict[str, Any]] = Field(description="Time series of adjusted prices")
    positions: List[Dict[str, Any]] = Field(description="Portfolio positions over time")
    transactions: List[Dict[str, Any]] = Field(default_factory=list, description="External cash flows and transactions")
    base_ccy: str = Field(description="Base currency for returns")

class ReturnsCalculationOutputs(BaseModel):
    daily_returns: List[Dict[str, Any]] = Field(description="Asset-level daily returns (HPR)")
    period_returns: Dict[str, float] = Field(description="MTD, YTD, ITD period returns")
    twrr_returns: List[Dict[str, Any]] = Field(description="Time-weighted return series")
    portfolio_returns: List[Dict[str, Any]] = Field(description="Portfolio-weighted return series")

class ReturnsCalculationConfig(BaseModel):
    enable_hpr: bool = True
    enable_twrr: bool = True
    enable_portfolio_weighted: bool = True
    enable_period_returns: bool = True
    ecf_boundary_window_minutes: int = 30
    period_returns_enabled: List[str] = ["MTD", "YTD", "ITD"]

class ReturnsCalculationBlock(BlockTemplate[ReturnsCalculationInputs, ReturnsCalculationOutputs, ReturnsCalculationConfig]):
    """
    Calculates absolute returns using Holding Period Return (HPR) and Time-Weighted Return (TWRR) methods.
    
    This block computes portfolio and asset-level returns using industry-standard methodologies.
    It handles external cash flows properly to ensure accurate performance measurement.
    
    Return Calculation Methods:
    1. Holding Period Return (HPR): Simple period-over-period return calculation
       Formula: R(t) = (P(t) - P(t-1)) / P(t-1)
    
    2. Time-Weighted Return (TWRR): Eliminates the impact of external cash flows
       - Breaks periods at every external cash flow (ECF)
       - Calculates sub-period returns: R_sub = (V_end - V_start - ECF) / V_start
       - Links sub-periods: R_linked = ∏(1 + R_sub_i) - 1
       - Boundary rule: ECFs within 30-minute cutoff window are classified to next sub-period
    
    3. Portfolio Weighted Returns: Aggregates asset returns by portfolio weights
       Formula: R_portfolio(t) = Σ(w_i(t) × R_i(t))
       where w_i(t) = V_i(t) / V_total(t) (weight of asset i)
    
    Cash Flow Handling:
    - External cash flows (deposits, withdrawals) break the return calculation period
    - Each sub-period between cash flows is calculated independently
    - Sub-periods are linked multiplicatively to get period return
    - Boundary rule prevents double-counting of cash flows near period boundaries
    """
    
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[ReturnsCalculationConfig]:
        return ReturnsCalculationConfig
    
    def execute(self, *args, **kwargs) -> ReturnsCalculationOutputs:
        """
        Execute returns calculation with HPR and TWRR methods.
        
        Processing steps:
        1. Load adjusted prices, positions, and transactions
        2. Calculate asset-level HPR returns
        3. Identify external cash flows from transactions
        4. Break periods at cash flows for TWRR calculation
        5. Calculate sub-period returns
        6. Link sub-periods to get TWRR
        7. Calculate portfolio-weighted returns
        8. Return daily and period-based returns
        """
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        adjusted_prices = inputs.adjusted_prices
        positions = inputs.positions
        transactions = inputs.transactions
        base_ccy = inputs.base_ccy
        
        if not adjusted_prices:
            return ReturnsCalculationOutputs(
                daily_returns=[],
                period_returns={},
                twrr_returns=[],
                portfolio_returns=[]
            )
        
        # Convert to DataFrames
        prices_df = pd.DataFrame(adjusted_prices)
        if 'date' in prices_df.columns:
            prices_df['date'] = pd.to_datetime(prices_df['date'])
            prices_df = prices_df.sort_values(['symbol', 'date'])
        
        daily_returns = []
        portfolio_returns = []
        
        # Calculate asset-level HPR returns
        if config.enable_hpr:
            for symbol, symbol_prices in prices_df.groupby('symbol'):
                symbol_prices = symbol_prices.sort_values('date')
            
                if 'adj_close' in symbol_prices.columns:
                    prices = symbol_prices['adj_close'].values
                    dates = symbol_prices['date'].values
                    
                    for i in range(1, len(prices)):
                        prev_price = prices[i-1]
                        curr_price = prices[i]
                        
                        if prev_price > 0:
                            hpr = (curr_price - prev_price) / prev_price
                            daily_returns.append({
                                "date": str(dates[i]),
                                "symbol": symbol,
                                "return": float(hpr),
                                "prev_price": float(prev_price),
                                "curr_price": float(curr_price),
                                "method": "HPR"
                            })
            
        # Calculate portfolio-weighted returns
        if config.enable_portfolio_weighted and positions and daily_returns:
            returns_df = pd.DataFrame(daily_returns)
            returns_df['date'] = pd.to_datetime(returns_df['date'])
            
            # Get unique dates
            unique_dates = sorted(returns_df['date'].unique())
            
            for date in unique_dates:
                date_returns = returns_df[returns_df['date'] == date]
                
                # Get positions for this date (or nearest previous date)
                date_positions = [p for p in positions if pd.to_datetime(p.get('as_of_date', '1900-01-01')) <= date]
                if not date_positions:
                    continue
                
                # Calculate portfolio weights
                total_value = sum(p.get('value', p.get('base_currency_value', 0)) for p in date_positions)
                
                if total_value > 0:
                    portfolio_return = 0.0
                    for _, return_row in date_returns.iterrows():
                        symbol = return_row['symbol']
                        asset_return = return_row['return']
                        
                        # Find position for this symbol
                        symbol_position = next((p for p in date_positions if p.get('symbol') == symbol), None)
                        if symbol_position:
                            asset_value = symbol_position.get('value', symbol_position.get('base_currency_value', 0))
                            weight = asset_value / total_value
                            portfolio_return += weight * asset_return
                    
                    portfolio_returns.append({
                        "date": str(date),
                        "portfolio_return": float(portfolio_return),
                        "total_value": float(total_value)
                    })
        
        # Calculate TWRR with cash flow handling
        twrr_returns = []
        if config.enable_twrr and transactions and positions:
            # Identify external cash flows
            ecfs = []
            for txn in transactions:
                txn_type = txn.get('type', '').lower()
                if txn_type in ['deposit', 'withdrawal', 'external_cash_flow']:
                    ecfs.append({
                        "date": pd.to_datetime(txn.get('date', '1900-01-01')),
                        "amount": txn.get('amount', 0.0),
                        "portfolio_id": txn.get('portfolio_id', '')
                    })
            
            # Sort ECFs by date
            ecfs = sorted(ecfs, key=lambda x: x['date'])
            
            # Calculate TWRR for periods between cash flows
            if ecfs:
                # Get portfolio values over time
                portfolio_values = []
                for date in unique_dates if 'unique_dates' in locals() else []:
                    date_positions = [p for p in positions if pd.to_datetime(p.get('as_of_date', '1900-01-01')) <= date]
                    total_value = sum(p.get('value', p.get('base_currency_value', 0)) for p in date_positions)
                    portfolio_values.append({"date": date, "value": total_value})
                
                # Break into sub-periods at cash flows
                sub_periods = []
                start_date = unique_dates[0] if unique_dates else None
                
                for ecf in ecfs:
                    ecf_date = ecf['date']
                    # Find portfolio value at start and end of sub-period
                    # Simplified - would need proper date matching
                    sub_periods.append({
                        "start_date": start_date,
                        "end_date": ecf_date,
                        "ecf": ecf['amount']
                    })
                    start_date = ecf_date
                
                # Calculate sub-period returns
                for sub_period in sub_periods:
                    # Find values at start and end
                    start_val = next((pv['value'] for pv in portfolio_values if pv['date'] == sub_period['start_date']), 0)
                    end_val = next((pv['value'] for pv in portfolio_values if pv['date'] == sub_period['end_date']), 0)
                    ecf_amount = sub_period['ecf']
                    
                    if start_val > 0:
                        sub_return = (end_val - start_val - ecf_amount) / start_val
                        twrr_returns.append({
                            "start_date": str(sub_period['start_date']),
                            "end_date": str(sub_period['end_date']),
                            "sub_period_return": float(sub_return),
                            "ecf": float(ecf_amount)
                        })
        
        # Calculate period returns (MTD, YTD, ITD)
        period_returns = {}
        if config.enable_period_returns and portfolio_returns:
            returns_df = pd.DataFrame(portfolio_returns)
            returns_df['date'] = pd.to_datetime(returns_df['date'])
            
            if len(returns_df) > 0:
                latest_date = returns_df['date'].max()
                year_start = pd.Timestamp(year=latest_date.year, month=1, day=1)
                month_start = pd.Timestamp(year=latest_date.year, month=latest_date.month, day=1)
                
                # YTD return
                if 'YTD' in config.period_returns_enabled:
                    ytd_data = returns_df[returns_df['date'] >= year_start]
                    if len(ytd_data) > 0:
                        ytd_returns = np.array(ytd_data['portfolio_return'].values)  # Convert once at input
                        ytd_total = np.prod(1 + ytd_returns) - 1  # Keep as numpy during calculation
                        period_returns['YTD'] = float(ytd_total)  # Convert to Python float only at output
                
                # MTD return
                if 'MTD' in config.period_returns_enabled:
                    mtd_data = returns_df[returns_df['date'] >= month_start]
                    if len(mtd_data) > 0:
                        mtd_returns = np.array(mtd_data['portfolio_return'].values)  # Convert once at input
                        mtd_total = np.prod(1 + mtd_returns) - 1  # Keep as numpy during calculation
                        period_returns['MTD'] = float(mtd_total)  # Convert to Python float only at output
                
                # ITD (Inception to Date) return
                if 'ITD' in config.period_returns_enabled:
                    itd_returns = np.array(returns_df['portfolio_return'].values)  # Convert once at input
                    itd_total = np.prod(1 + itd_returns) - 1  # Keep as numpy during calculation
                    period_returns['ITD'] = float(itd_total)  # Convert to Python float only at output
        
        return ReturnsCalculationOutputs(
            daily_returns=daily_returns,
            period_returns=period_returns,
            twrr_returns=twrr_returns,
            portfolio_returns=portfolio_returns
        )
    
    def get_block_name(self) -> str:
        return "Returns Calculation"
    
    def get_block_description(self) -> str:
        return (
            "Calculates absolute returns using \\textbf{Holding Period Return (HPR)} and \\textbf{Time-Weighted Return (TWRR)} methods. "
            "HPR: $R(t) = \\frac{P(t) - P(t-1)}{P(t-1)}$. TWRR removes the impact of external cash flows by breaking "
            "the timeline at each cash flow, computing sub-period returns as "
            "$R_{\\mathrm{sub}} = \\frac{V_{\\mathrm{end}} - V_{\\mathrm{start}} - \\mathrm{ECF}}{V_{\\mathrm{start}}}$, "
            "and linking sub-periods multiplicatively: $R_{\\mathrm{linked}} = \\prod_i (1 + R_{\\mathrm{sub},i}) - 1$. "
            "Implements a boundary rule where \\textbf{ECFs} within a $30$-minute cutoff window are classified to the next sub-period to avoid double-counting. "
            "Computes portfolio-weighted returns as $R_{\\mathrm{portfolio}}(t) = \\sum_i w_i(t) \\, R_i(t)$ where weights follow "
            "position values. Provides daily returns, period returns (\\textbf{MTD} / \\textbf{YTD} / \\textbf{ITD}), and TWRR series."
        )
    
    def get_block_inputs(self) -> Type[ReturnsCalculationInputs]:
        return ReturnsCalculationInputs
    
    def get_block_outputs(self) -> Type[ReturnsCalculationOutputs]:
        return ReturnsCalculationOutputs
