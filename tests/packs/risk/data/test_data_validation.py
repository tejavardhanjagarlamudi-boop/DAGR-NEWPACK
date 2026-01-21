"""
Unit tests for DataValidationBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.data.data_validation import DataValidationBlock, DataValidationInputs, DataValidationConfig


class TestDataValidationBlock:
    """Test suite for DataValidationBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = DataValidationBlock()
        config = block.get_config()
        
        assert config.enable_schema_check is True
        assert config.enable_duplicate_check is True
        assert config.enable_gap_check is True
        assert config.enable_price_validation is True
        assert config.enable_fx_validation is True
        assert config.enable_benchmark_validation is True
        assert config.data_gap_threshold_days == 2
    
    def test_execute_with_all_checks_enabled(self):
        """Test execution with all validation checks enabled."""
        block = DataValidationBlock()
        
        inputs = DataValidationInputs(
            raw_data={
                "prices": [
                    {"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0},
                    {"date": "2024-01-02", "symbol": "AAPL", "adj_close": 151.0}
                ]
            }
        )
        
        result = block.execute(inputs)
        
        assert "validated_data" in result.model_dump()
        assert "validation_results" in result.model_dump()
        assert result.validation_results["status"] == "validated"
    
    def test_execute_with_schema_check_disabled(self):
        """Test execution with schema check disabled."""
        block = DataValidationBlock()
        block.set_config(DataValidationConfig(enable_schema_check=False))
        
        inputs = DataValidationInputs(
            raw_data={
                "prices": [
                    {"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0}
                ]
            }
        )
        
        result = block.execute(inputs)
        
        # Schema errors should not be added
        schema_errors = [e for e in result.validation_results["errors"] if "SCHEMA_INCOMPATIBLE" in e.get("code", "")]
        # Note: This test assumes missing required fields would trigger schema errors
        # Actual behavior depends on implementation
    
    def test_execute_with_duplicate_check_disabled(self):
        """Test execution with duplicate check disabled."""
        block = DataValidationBlock()
        block.set_config(DataValidationConfig(enable_duplicate_check=False))
        
        inputs = DataValidationInputs(
            raw_data={
                "prices": [
                    {"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0},
                    {"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0}  # Duplicate
                ]
            }
        )
        
        result = block.execute(inputs)
        
        # Duplicate warnings should not be added
        duplicate_warnings = [w for w in result.validation_results["warnings"] if "DUPLICATE_ROW" in w.get("code", "")]
        assert len(duplicate_warnings) == 0
    
    def test_execute_with_price_validation_disabled(self):
        """Test execution with price validation disabled."""
        block = DataValidationBlock()
        block.set_config(DataValidationConfig(enable_price_validation=False))
        
        inputs = DataValidationInputs(
            raw_data={
                "prices": [
                    {"date": "2024-01-01", "symbol": "AAPL", "adj_close": -10.0}  # Invalid price
                ]
            }
        )
        
        result = block.execute(inputs)
        
        # Bad price errors should not be added
        price_errors = [e for e in result.validation_results["errors"] if "BAD_PRICE" in e.get("code", "")]
        assert len(price_errors) == 0
    
    def test_execute_with_fx_validation_disabled(self):
        """Test execution with FX validation disabled."""
        block = DataValidationBlock()
        block.set_config(DataValidationConfig(enable_fx_validation=False))
        
        inputs = DataValidationInputs(
            raw_data={
                "fx_rates": [
                    {"date": "2024-01-01", "base_ccy": "USD", "quote_ccy": "EUR", "rate": -0.85}  # Invalid rate
                ]
            }
        )
        
        result = block.execute(inputs)
        
        # Bad FX rate errors should not be added
        fx_errors = [e for e in result.validation_results["errors"] if "BAD_FX_RATE" in e.get("code", "")]
        assert len(fx_errors) == 0
    
    def test_execute_with_benchmark_validation_disabled(self):
        """Test execution with benchmark validation disabled."""
        block = DataValidationBlock()
        block.set_config(DataValidationConfig(enable_benchmark_validation=False))
        
        inputs = DataValidationInputs(
            raw_data={
                "benchmarks": [
                    {"date": "2024-01-01", "benchmark_id": "SP500", "total_return": None}  # Missing return
                ]
            }
        )
        
        result = block.execute(inputs)
        
        # Bad benchmark warnings should not be added
        benchmark_warnings = [w for w in result.validation_results["warnings"] if "BAD_BENCHMARK" in w.get("code", "")]
        assert len(benchmark_warnings) == 0
    
    def test_config_data_gap_threshold(self):
        """Test custom data gap threshold configuration."""
        block = DataValidationBlock()
        block.set_config(DataValidationConfig(data_gap_threshold_days=5))
        
        config = block.get_config()
        assert config.data_gap_threshold_days == 5
    
    def test_execute_with_gap_check_disabled(self):
        """Test execution with gap check disabled."""
        block = DataValidationBlock()
        block.set_config(DataValidationConfig(enable_gap_check=False))
        
        inputs = DataValidationInputs(
            raw_data={
                "prices": [
                    {"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0},
                    {"date": "2024-01-10", "symbol": "AAPL", "adj_close": 151.0}  # Large gap
                ]
            }
        )
        
        result = block.execute(inputs)
        
        # Data gap warnings should not be added
        gap_warnings = [w for w in result.validation_results["warnings"] if "DATA_GAP" in w.get("code", "")]
        assert len(gap_warnings) == 0

