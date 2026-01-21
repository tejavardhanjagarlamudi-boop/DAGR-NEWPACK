"""
Unit tests for DataIngestionBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.data.data_ingestion import DataIngestionBlock, DataIngestionInputs, DataIngestionConfig


class TestDataIngestionBlock:
    """Test suite for DataIngestionBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = DataIngestionBlock()
        config = block.get_config()
        
        assert config.enable_file_ingestion is True
        assert config.enable_api_ingestion is True
        assert config.enable_direct_data is True
        assert config.csv_encoding == "utf-8"
        assert config.api_timeout_seconds == 30
        assert config.max_file_size_mb == 100
    
    def test_execute_with_direct_data_enabled(self):
        """Test execution with direct data enabled."""
        block = DataIngestionBlock()
        
        inputs = DataIngestionInputs(
            prices=[{"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0}],
            fx_rates=[{"date": "2024-01-01", "base_ccy": "USD", "quote_ccy": "EUR", "rate": 0.85}],
            positions=[{"symbol": "AAPL", "quantity": 100, "value": 15000.0}]
        )
        
        result = block.execute(inputs)
        
        assert len(result.prices) == 1
        assert len(result.fx_rates) == 1
        assert len(result.positions) == 1
    
    def test_execute_with_direct_data_disabled(self):
        """Test execution with direct data disabled."""
        block = DataIngestionBlock()
        block.set_config(DataIngestionConfig(enable_direct_data=False))
        
        inputs = DataIngestionInputs(
            prices=[{"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0}],
            fx_rates=[{"date": "2024-01-01", "base_ccy": "USD", "quote_ccy": "EUR", "rate": 0.85}],
            positions=[{"symbol": "AAPL", "quantity": 100, "value": 15000.0}]
        )
        
        result = block.execute(inputs)
        
        # Direct data should not be included
        assert len(result.prices) == 0
        assert len(result.fx_rates) == 0
        assert len(result.positions) == 0
    
    def test_execute_with_file_ingestion_disabled(self):
        """Test execution with file ingestion disabled."""
        block = DataIngestionBlock()
        block.set_config(DataIngestionConfig(enable_file_ingestion=False))
        
        inputs = DataIngestionInputs(
            file_paths=["/path/to/file.csv"],
            prices=[{"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0}]
        )
        
        result = block.execute(inputs)
        
        # File paths should be ignored
        assert len(result.prices) == 1  # Only direct data
    
    def test_execute_with_api_ingestion_disabled(self):
        """Test execution with API ingestion disabled."""
        block = DataIngestionBlock()
        block.set_config(DataIngestionConfig(enable_api_ingestion=False))
        
        inputs = DataIngestionInputs(
            api_endpoints=["https://api.example.com/data"],
            prices=[{"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0}]
        )
        
        result = block.execute(inputs)
        
        # API endpoints should be ignored
        assert len(result.prices) == 1  # Only direct data
    
    def test_config_csv_encoding(self):
        """Test custom CSV encoding configuration."""
        block = DataIngestionBlock()
        block.set_config(DataIngestionConfig(csv_encoding="latin-1"))
        
        config = block.get_config()
        assert config.csv_encoding == "latin-1"
    
    def test_config_api_timeout(self):
        """Test custom API timeout configuration."""
        block = DataIngestionBlock()
        block.set_config(DataIngestionConfig(api_timeout_seconds=60))
        
        config = block.get_config()
        assert config.api_timeout_seconds == 60
    
    def test_config_max_file_size(self):
        """Test custom max file size configuration."""
        block = DataIngestionBlock()
        block.set_config(DataIngestionConfig(max_file_size_mb=200))
        
        config = block.get_config()
        assert config.max_file_size_mb == 200
    
    def test_execute_empty_inputs(self):
        """Test execution with empty inputs."""
        block = DataIngestionBlock()
        inputs = DataIngestionInputs()
        
        result = block.execute(inputs)
        
        assert len(result.prices) == 0
        assert len(result.fx_rates) == 0
        assert len(result.positions) == 0
        assert len(result.transactions) == 0
        assert len(result.benchmarks) == 0

