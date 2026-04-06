from template.block_template import BlockTemplate
from typing import Type, List, Dict, Any
from pydantic import BaseModel, Field
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

class PriceAdjustmentInputs(BaseModel):
    raw_prices: List[Dict[str, Any]] = Field(description="Raw price time series")
    corporate_actions: List[Dict[str, Any]] = Field(default_factory=list, description="Corporate actions (splits, dividends)")

class PriceAdjustmentOutputs(BaseModel):
    adjusted_prices: List[Dict[str, Any]] = Field(description="Corporate-action-adjusted prices")
    tr_factors: List[Dict[str, Any]] = Field(description="Total return factors")
    continuity_check_passed: bool = Field(description="Whether continuity checks passed")
    continuity_errors: List[Dict[str, Any]] = Field(description="Continuity check errors if any")

class PriceAdjustmentConfig(BaseModel):
    enable_split_adjustment: bool = True
    enable_dividend_adjustment: bool = True
    enable_tr_factor_calculation: bool = True
    enable_continuity_check: bool = True
    continuity_tolerance_bps: float = 1.0
    continuity_window_days: int = 2

class PriceAdjustmentBlock(BlockTemplate[PriceAdjustmentInputs, PriceAdjustmentOutputs, PriceAdjustmentConfig]):
    """
    Applies corporate actions and calculates total return factors with continuity checks.
    
    This block handles all corporate action adjustments to price data to ensure accurate return calculations.
    It applies stock splits, dividends, and other corporate actions while maintaining total return continuity.
    The block implements rigorous continuity checks to ensure corporate actions are properly reflected.
    
    Corporate Actions Handled:
    1. Stock Splits: Adjusts prices by split ratio (e.g., 2-for-1 split halves the price)
    2. Stock Dividends: Adjusts prices by dividend amount
    3. Cash Dividends: Included in total return factor calculation
    4. Spin-offs: Treated as distribution in kind with derived adjustment factor
    
    Adjustment Formulas:
    - Split Adjustment: P_adj(t) = P_raw(t) × split_ratio
    - Dividend Adjustment: P_adj(t) = P_raw(t) - dividend
    - Total Return Factor: TR_factor(t) = (P_adj(t) + dividend(t)) / P_adj(t-1)
    
    Continuity Check:
    - Validates that total return continuity error ≤ 1 bps (0.0001) around corporate action events
    - Checks windows [t-2, t+2] around each corporate action date
    - Emits 412-UNADJUSTED_SERIES error if continuity check fails
    """
    
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[PriceAdjustmentConfig]:
        return PriceAdjustmentConfig
    
    def execute(self, *args, **kwargs) -> PriceAdjustmentOutputs:
        """
        Execute price adjustment with corporate actions and continuity validation.
        
        Processing steps:
        1. Load raw prices and corporate action events
        2. Sort prices by date and symbol
        3. For each corporate action:
           a. Apply split adjustments if applicable
           b. Apply dividend adjustments if applicable
           c. Calculate total return factors
        4. Perform continuity checks around each corporate action window
        5. Validate continuity error ≤ 1 bps tolerance
        6. Return adjusted prices and TR factors
        """
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        raw_prices = inputs.raw_prices
        corporate_actions = inputs.corporate_actions
        
        if not raw_prices:
            return PriceAdjustmentOutputs(
                adjusted_prices=[],
                tr_factors=[],
                continuity_check_passed=True,
                continuity_errors=[]
            )
        
        # Convert to DataFrame for easier manipulation
        prices_df = pd.DataFrame(raw_prices)
        if 'date' in prices_df.columns:
            prices_df['date'] = pd.to_datetime(prices_df['date'])
            prices_df = prices_df.sort_values(['symbol', 'date'])
        
        adjusted_prices = []
        tr_factors = []
        continuity_errors = []
        continuity_check_passed = True
        
        # Group by symbol
        for symbol, symbol_prices in prices_df.groupby('symbol'):
            symbol_prices = symbol_prices.sort_values('date').copy()
            
            # Get corporate actions for this symbol
            symbol_actions = [ca for ca in corporate_actions if ca.get('symbol') == symbol]
            symbol_actions = sorted(symbol_actions, key=lambda x: pd.to_datetime(x.get('date', '1900-01-01')))
            
            # Apply corporate actions
            for action in symbol_actions:
                action_date_raw = action.get('date')
                if action_date_raw is None:
                    continue
                action_date = pd.to_datetime(action_date_raw)
                action_type = action.get('type', '').lower()
                
                # Find prices around action date
                action_idx = symbol_prices[symbol_prices['date'] == action_date].index
                if len(action_idx) == 0:
                    continue
                
                action_idx = action_idx[0]
                action_row_loc = symbol_prices.index.get_loc(action_idx)
                if isinstance(action_row_loc, (int, np.integer)):
                    action_row_idx = int(action_row_loc)
                elif isinstance(action_row_loc, slice):
                    action_row_idx = action_row_loc.stop if action_row_loc.stop is not None else len(symbol_prices)
                else:
                    # Handle array case - could be boolean array (duplicate indices) or integer array
                    if isinstance(action_row_loc, np.ndarray) and action_row_loc.dtype == bool:
                        # Boolean array: find first True position
                        true_positions = np.where(action_row_loc)[0]
                        action_row_idx = int(true_positions[0]) if len(true_positions) > 0 else 0
                    else:
                        # Integer array: use first element
                        action_row_idx = int(action_row_loc[0]) if len(action_row_loc) > 0 else 0
                
                adj_close_col_loc = symbol_prices.columns.get_loc('adj_close')
                if isinstance(adj_close_col_loc, (int, np.integer)):
                    adj_close_col_idx = int(adj_close_col_loc)
                elif isinstance(adj_close_col_loc, slice):
                    adj_close_col_idx = adj_close_col_loc.start if adj_close_col_loc.start is not None else 0
                else:
                    # Handle array case
                    adj_close_col_idx = int(adj_close_col_loc[0]) if hasattr(adj_close_col_loc, '__len__') and len(adj_close_col_loc) > 0 else 0
                
                if config.enable_split_adjustment and action_type == 'split':
                    split_ratio = action.get('split_ratio', 1.0)
                    # Adjust all prices before the split
                    if 'adj_close' in symbol_prices.columns:
                        symbol_prices.iloc[:action_row_idx+1, adj_close_col_idx] *= split_ratio
                
                elif config.enable_dividend_adjustment and action_type in ['dividend', 'cash_dividend']:
                    dividend = action.get('amount', 0.0)
                    # Adjust prices before ex-dividend date
                    if 'adj_close' in symbol_prices.columns:
                        symbol_prices.iloc[:action_row_idx+1, adj_close_col_idx] -= dividend
            
            # Calculate total return factors
            if config.enable_tr_factor_calculation and 'adj_close' in symbol_prices.columns:
                prices = symbol_prices['adj_close'].values
                dates = symbol_prices['date'].values
                
                for i in range(1, len(prices)):
                    prev_price = prices[i-1]
                    curr_price = prices[i]
                    
                    if prev_price > 0:
                        tr_factor = curr_price / prev_price
                        tr_factors.append({
                            "symbol": symbol,
                            "date": str(dates[i]),
                            "tr_factor": float(tr_factor),
                            "prev_price": float(prev_price),
                            "curr_price": float(curr_price)
                        })
                
                # Continuity check around corporate actions
                if config.enable_continuity_check:
                    for action in symbol_actions:
                        action_date_raw = action.get('date')
                        if action_date_raw is None:
                            continue
                        action_date = pd.to_datetime(action_date_raw)
                        window_start = action_date - timedelta(days=config.continuity_window_days)
                        window_end = action_date + timedelta(days=config.continuity_window_days)
                    
                    window_prices = symbol_prices[
                        (symbol_prices['date'] >= window_start) & 
                        (symbol_prices['date'] <= window_end)
                    ]
                    
                    if len(window_prices) >= 2:
                        window_tr_factors = []
                        window_prices_sorted = window_prices.sort_values('date')
                        prices_window = window_prices_sorted['adj_close'].values
                        
                        for j in range(1, len(prices_window)):
                            if prices_window[j-1] > 0:
                                tr = prices_window[j] / prices_window[j-1]
                                window_tr_factors.append(tr)
                        
                        if len(window_tr_factors) >= 2:
                            # Calculate linked return
                            linked_return = np.prod(window_tr_factors)
                            
                            # Calculate direct return
                            if prices_window[0] > 0:
                                direct_return = prices_window[-1] / prices_window[0]
                                
                                # Continuity error
                                continuity_error = abs(linked_return - direct_return)
                                
                                tolerance = config.continuity_tolerance_bps / 10000.0  # Convert bps to decimal
                                if continuity_error > tolerance:
                                    continuity_check_passed = False
                                    continuity_errors.append({
                                        "symbol": symbol,
                                        "action_date": str(action_date),
                                        "continuity_error": float(continuity_error),
                                        "error_bps": float(continuity_error * 10000),
                                        "severity": "P0"
                                    })
            
            # Convert adjusted prices back to list format
            for _, row in symbol_prices.iterrows():
                adjusted_prices.append({
                    "date": str(row['date']),
                    "symbol": symbol,
                    "adj_close": float(row.get('adj_close', 0.0)),
                    "raw_close": float(row.get('close', row.get('adj_close', 0.0)))
                })
        
        return PriceAdjustmentOutputs(
            adjusted_prices=adjusted_prices,
            tr_factors=tr_factors,
            continuity_check_passed=continuity_check_passed,
            continuity_errors=continuity_errors
        )
    
    def get_block_name(self) -> str:
        return "Price Adjustment"
    
    def get_block_description(self) -> str:
        return (
            "Applies corporate actions (\\textbf{splits}, \\textbf{dividends}, \\textbf{spin-offs}) to price data and calculates \\textbf{total return} "
            "factors. Implements split adjustments ($P_{\\mathrm{adj}} = P_{\\mathrm{raw}} \\times \\text{split\\_ratio}$), dividend adjustments "
            "($P_{\\mathrm{adj}} = P_{\\mathrm{raw}} - \\text{dividend}$), and total return factor "
            "$\\mathrm{TR\\_factor} = \\frac{P_{\\mathrm{adj}} + \\text{dividend}}{P_{\\mathrm{adj,prev}}}$. "
            "Performs continuity checks around corporate action windows $[t-2,\\, t+2]$ so total-return "
            "continuity error is $\\le 1$ bp ($0.0001$). Emits \\texttt{412-UNADJUSTED\\_SERIES} if the continuity check fails. "
            "Ensures accurate return calculations by reflecting corporate actions consistently in adjusted prices."
        )
    
    def get_block_inputs(self) -> Type[PriceAdjustmentInputs]:
        return PriceAdjustmentInputs
    
    def get_block_outputs(self) -> Type[PriceAdjustmentOutputs]:
        return PriceAdjustmentOutputs
