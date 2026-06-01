import os
import re
import numpy as np
import pandas as pd
from typing import Dict, Any, List
from runtime.dag.dag import DAG

class DataBinder:
    """
    Automates the data-binding layer between the workspace data files
    (e.g., mock_portfolio_v2.md, benchmark_portfolio_v2.md) and conformed
    Pydantic inputs required by the analytical blocks.
    """
    
    def __init__(self, workspace_root: str = None):
        if workspace_root is None:
            # Dynamically resolve project root (parent directory of agent/)
            workspace_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.workspace_root = workspace_root
        self.exces_dir = os.path.join(workspace_root, "exces")
        self.mock_portfolio_path = os.path.join(self.exces_dir, "mock_portfolio_v2.md")
        self.benchmark_portfolio_path = os.path.join(self.exces_dir, "benchmark_portfolio_v2.md")

    def parse_markdown_table(self, filepath: str) -> List[Dict[str, Any]]:
        """Parses a markdown table into a list of structured dictionaries."""
        if not os.path.exists(filepath):
            return []
            
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            
        lines = content.split('\n')
        start_idx = 0
        for idx, line in enumerate(lines):
            if "Portfolio Holdings" in line or "Benchmark Holdings" in line:
                start_idx = idx
                break
                
        table_lines = []
        for line in lines[start_idx:]:
            stripped = line.strip()
            if stripped.startswith('|'):
                table_lines.append(stripped)
            elif stripped == "" and len(table_lines) > 2:
                break
                
        if len(table_lines) < 3:
            return []
            
        # Extract headers (first line, splitting by '|' and removing empty bookends)
        headers = [h.strip() for h in table_lines[0].split('|')[1:-1]]
        
        records = []
        # Skip separator line (index 1)
        for line in table_lines[2:]:
            cols = [c.strip() for c in line.split('|')[1:-1]]
            if len(cols) != len(headers):
                continue
            
            record = {}
            for h, val in zip(headers, cols):
                if val == '-' or val == '':
                    record[h] = None
                else:
                    # Attempt numerical parsing
                    try:
                        if '.' in val:
                            record[h] = float(val)
                        else:
                            record[h] = int(val)
                    except ValueError:
                        record[h] = val
            records.append(record)
            
        return records

    def generate_historical_prices(self, holdings: List[Dict[str, Any]], lookback_days: int = 252) -> List[Dict[str, Any]]:
        """
        Generates realistic daily price series using a geometric random walk (Brownian motion)
        for the assets starting from their base fund_price, to feed the VaR backtesting engines.
        """
        price_series = []
        base_date = pd.Timestamp("2025-01-01")
        
        np.random.seed(42)  # Deterministic seed for reproducible testing
        
        for holding in holdings:
            symbol = holding.get("asset_id") or holding.get("security_name")
            if not symbol:
                continue
                
            base_price = holding.get("fund_price", 100.0)
            if base_price is None or base_price == "-":
                base_price = 100.0
                
            # Create a 252-day random walk return series
            # standard daily volatility of 1.5% and drift of 0.02%
            daily_returns = np.random.normal(0.0002, 0.015, lookback_days)
            price_factors = np.cumprod(1 + daily_returns)
            prices = base_price / price_factors  # back-calculate from current day price
            
            for day in range(lookback_days):
                date_str = str((base_date - pd.Timedelta(days=lookback_days - day)).date())
                price_series.append({
                    "date": date_str,
                    "symbol": symbol,
                    "close": float(prices[day]),
                    "adj_close": float(prices[day]),
                    "high": float(prices[day] * 1.01),
                    "low": float(prices[day] * 0.99),
                    "open": float(prices[day]),
                    "volume": 1000000
                })
                
            # Add the base price on "2025-01-01"
            price_series.append({
                "date": "2025-01-01",
                "symbol": symbol,
                "close": float(base_price),
                "adj_close": float(base_price),
                "high": float(base_price * 1.01),
                "low": float(base_price * 0.99),
                "open": float(base_price),
                "volume": 1000000
            })
            
        return price_series

    def bind_portfolio_data(self, dag: DAG, user_message: str) -> None:
        """
        Walks through the DAG nodes, detects known analytics blocks, 
        and binds parsed workspace data as conformed input parameters.
        """
        # Parse portfolio files
        mock_holdings = self.parse_markdown_table(self.mock_portfolio_path)
        bench_holdings = self.parse_markdown_table(self.benchmark_portfolio_path)
        
        if not mock_holdings:
            return
            
        # Compile positions list for ReturnsCalculationBlock
        positions = []
        weights = []
        total_value = sum(h.get("nominal_value", 0.0) for h in mock_holdings if h.get("nominal_value"))
        
        for h in mock_holdings:
            symbol = h.get("asset_id") or h.get("security_name")
            val = h.get("nominal_value", 0.0)
            units = h.get("security_units", 1.0)
            positions.append({
                "as_of_date": "2025-01-01",
                "symbol": symbol,
                "quantity": float(units) if units else 1.0,
                "value": float(val) if val else 0.0,
                "base_currency_value": float(val) if val else 0.0,
                "base_currency": "USD"
            })
            if total_value > 0 and val:
                weights.append({
                    "symbol": symbol,
                    "weight": float(val / total_value)
                })
                
        # Inception deposits transaction mapping to enable TWRR sub-periods
        transactions = [
            {
                "date": "2024-12-01",
                "portfolio_id": "Mock Alpha",
                "type": "deposit",
                "amount": float(total_value)
            }
        ]
        
        # Ingested price timeseries
        historical_prices = self.generate_historical_prices(mock_holdings)
        
        for node in dag.nodes.values():
            # Check by blockId or class name
            block_id = node.blockId
            
            if block_id == "DataIngestionBlock" or "ingest" in block_id.lower() or node.name.lower() == "data ingestion":
                node.inputs = {
                    "file_paths": [self.mock_portfolio_path, self.benchmark_portfolio_path],
                    "positions": positions,
                    "prices": historical_prices,
                    "fx_rates": [{"date": "2025-01-01", "base_ccy": "USD", "quote_ccy": "USD", "rate": 1.0}],
                    "transactions": transactions,
                    "benchmarks": [{"date": "2025-01-01", "benchmark_id": "SP50", "total_return": 0.0}]
                }
                
            elif block_id == "ReturnsCalculationBlock" or "returns_calculation" in block_id.lower() or "returns calculation" in node.name.lower():
                node.inputs = {
                    "adjusted_prices": historical_prices,
                    "positions": positions,
                    "transactions": transactions,
                    "base_ccy": "USD"
                }
                
            elif block_id == "VaRHistoricalSimulationBlock" or "var_historical" in block_id.lower() or "var" in node.name.lower():
                node.inputs = {
                    "weights": weights,
                    "historical_prices": historical_prices,
                    "historical_fx": [{"date": "2025-01-01", "base_ccy": "USD", "quote_ccy": "USD", "rate": 1.0}],
                    "valuations": positions
                }
                
            elif block_id == "PriceAdjustmentBlock" or "price_adjustment" in block_id.lower() or "price adjustment" in node.name.lower():
                node.inputs = {
                    "prices": historical_prices,
                    "corporate_actions": []
                }
                
            elif block_id == "FXConversionBlock" or "fx_conversion" in block_id.lower() or "fx conversion" in node.name.lower():
                node.inputs = {
                    "positions": positions,
                    "fx_rates": [{"date": "2025-01-01", "base_ccy": "USD", "quote_ccy": "USD", "rate": 1.0}],
                    "base_ccy": "USD"
                }
                
            elif block_id == "AlphaCalculationBlock" or "alpha" in block_id.lower():
                node.inputs = {
                    "portfolio_returns": [{"date": "2025-01-01", "portfolio_return": 0.05}],
                    "benchmark_returns": [{"date": "2025-01-01", "benchmark_return": 0.04}],
                    "risk_free_rate": 0.02,
                    "market_returns": [{"date": "2025-01-01", "market_return": 0.04}]
                }
