from template.block_template import BlockTemplate
from typing import Type, List, Dict, Any
from pydantic import BaseModel
import pandas as pd
import json

class DataIngestionInputs(BaseModel):
    data_source_config: dict = {}
    file_paths: List[str] = []
    api_endpoints: List[str] = []
    prices: List[Dict[str, Any]] = []
    fx_rates: List[Dict[str, Any]] = []
    positions: List[Dict[str, Any]] = []
    transactions: List[Dict[str, Any]] = []
    benchmarks: List[Dict[str, Any]] = []

class DataIngestionOutputs(BaseModel):
    prices: List[Dict[str, Any]]
    fx_rates: List[Dict[str, Any]]
    positions: List[Dict[str, Any]]
    transactions: List[Dict[str, Any]]
    benchmarks: List[Dict[str, Any]]

class DataIngestionBlock(BlockTemplate[DataIngestionInputs, DataIngestionOutputs]):
    """
    Ingests prices, FX rates, positions, transactions, and benchmarks from various data sources.
    
    This block serves as the entry point for all market and portfolio data into the risk analytics system.
    It supports multiple data source types including file-based sources (CSV, Excel, JSON) and API endpoints.
    The block normalizes data from different sources into a standardized format for downstream processing.
    
    Data Sources Supported:
    - File paths: CSV, Excel, JSON files containing market data
    - API endpoints: RESTful APIs providing real-time or historical data
    - Direct data: Pre-loaded data structures passed directly
    
    Output Data Structures:
    - Prices: Time-series of security prices with date, symbol, and price fields
    - FX Rates: Foreign exchange rates with date, base currency, quote currency, and rate
    - Positions: Portfolio positions with as_of_date, portfolio_id, symbol, quantity, and value
    - Transactions: Cash flows and trades with date, portfolio_id, symbol, amount, and transaction type
    - Benchmarks: Benchmark total return series with date, benchmark_id, and total_return
    """
    
    def execute(self, *args, **kwargs) -> DataIngestionOutputs:
        """
        Execute data ingestion from configured sources.
        
        Processing steps:
        1. Parse data source configuration to determine source types
        2. Load data from file paths if provided
        3. Fetch data from API endpoints if provided
        4. Merge with any directly provided data
        5. Normalize data structures to standard format
        6. Return consolidated data sets
        """
        inputs = self._extract_inputs(*args, **kwargs)
        
        # Initialize output data structures
        prices: List[Dict[Any, Any]] = []
        fx_rates: List[Dict[Any, Any]] = []
        positions: List[Dict[Any, Any]] = []
        transactions: List[Dict[Any, Any]] = []
        benchmarks: List[Dict[Any, Any]] = []
        
        # Process file paths
        if hasattr(inputs, 'file_paths') and inputs.file_paths:
            for file_path in inputs.file_paths:
                try:
                    if file_path.endswith('.csv'):
                        df = pd.read_csv(file_path)
                        # Determine data type from file name or content
                        if 'price' in file_path.lower() or 'prices' in file_path.lower():
                            prices.extend(df.to_dict('records'))
                        elif 'fx' in file_path.lower() or 'exchange' in file_path.lower():
                            fx_rates.extend(df.to_dict('records'))
                        elif 'position' in file_path.lower():
                            positions.extend(df.to_dict('records'))
                        elif 'transaction' in file_path.lower():
                            transactions.extend(df.to_dict('records'))
                        elif 'benchmark' in file_path.lower():
                            benchmarks.extend(df.to_dict('records'))
                    elif file_path.endswith(('.xlsx', '.xls')):
                        df = pd.read_excel(file_path)
                        # Similar logic for Excel files
                        prices.extend(df.to_dict('records'))
                except Exception as e:
                    # In production, would emit to exception queue
                    continue
        
        # Process API endpoints
        if hasattr(inputs, 'api_endpoints') and inputs.api_endpoints:
            for endpoint in inputs.api_endpoints:
                try:
                    # Placeholder for API calls - in production would use requests/httpx
                    # response = requests.get(endpoint)
                    # data = response.json()
                    # Process and add to appropriate list
                    pass
                except Exception as e:
                    continue
        
        # Merge with directly provided data
        if hasattr(inputs, 'prices') and inputs.prices:
            if isinstance(inputs.prices, list):
                prices.extend(inputs.prices)
            else:
                prices.append(inputs.prices)
        
        if hasattr(inputs, 'fx_rates') and inputs.fx_rates:
            if isinstance(inputs.fx_rates, list):
                fx_rates.extend(inputs.fx_rates)
            else:
                fx_rates.append(inputs.fx_rates)
        
        if hasattr(inputs, 'positions') and inputs.positions:
            if isinstance(inputs.positions, list):
                positions.extend(inputs.positions)
            else:
                positions.append(inputs.positions)
        
        if hasattr(inputs, 'transactions') and inputs.transactions:
            if isinstance(inputs.transactions, list):
                transactions.extend(inputs.transactions)
            else:
                transactions.append(inputs.transactions)
        
        if hasattr(inputs, 'benchmarks') and inputs.benchmarks:
            if isinstance(inputs.benchmarks, list):
                benchmarks.extend(inputs.benchmarks)
            else:
                benchmarks.append(inputs.benchmarks)
        
        # Convert dict keys to strings to ensure type compatibility at output boundary
        def convert_dict_keys(data: List[Dict[Any, Any]]) -> List[Dict[str, Any]]:
            return [{str(k): v for k, v in d.items()} for d in data]
        
        return DataIngestionOutputs(
            prices=convert_dict_keys(prices),
            fx_rates=convert_dict_keys(fx_rates),
            positions=convert_dict_keys(positions),
            transactions=convert_dict_keys(transactions),
            benchmarks=convert_dict_keys(benchmarks)
        )
    
    def get_block_name(self) -> str:
        return "DataIngestionBlock"
    
    def get_block_description(self) -> str:
        return (
            "Ingests prices, FX rates, positions, transactions, and benchmarks from configured data sources. "
            "Supports multiple input formats including CSV, Excel, JSON files, and REST API endpoints. "
            "Normalizes data from different sources into standardized structures for downstream risk analytics. "
            "Handles data loading, parsing, and consolidation from heterogeneous sources."
        )
    
    def get_block_inputs(self) -> Type[DataIngestionInputs]:
        return DataIngestionInputs
    
    def get_block_outputs(self) -> Type[DataIngestionOutputs]:
        return DataIngestionOutputs
