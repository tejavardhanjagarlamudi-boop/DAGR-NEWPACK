"""
Unit tests for FXConversionBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.returns.fx_conversion import FXConversionBlock, FXConversionInputs, FXConversionConfig


class TestFXConversionBlock:
    """Test suite for FXConversionBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = FXConversionBlock()
        config = block.get_config()
        
        assert config.enable_triangulation is True
        assert config.enable_forward_fill is True
        assert config.forward_fill_lookback_days == 5
        assert config.triangulation_base_currency == "USD"
    
    def test_execute_with_triangulation_disabled(self):
        """Test execution with triangulation disabled."""
        block = FXConversionBlock()
        block.set_config(FXConversionConfig(enable_triangulation=False))
        
        inputs = FXConversionInputs(
            positions=[
                {"symbol": "AAPL", "currency": "USD", "value": 1000.0}
            ],
            fx_rates=[],
            base_ccy="USD"
        )
        
        result = block.execute(inputs)
        
        # Triangulation should not be attempted
        # Errors may occur if FX rates are missing
        assert "base_currency_positions" in result.model_dump()
    
    def test_execute_with_forward_fill_disabled(self):
        """Test execution with forward fill disabled."""
        block = FXConversionBlock()
        block.set_config(FXConversionConfig(enable_forward_fill=False))
        
        inputs = FXConversionInputs(
            positions=[
                {"symbol": "AAPL", "currency": "EUR", "value": 1000.0}
            ],
            fx_rates=[
                {"date": "2024-01-01", "base_ccy": "EUR", "quote_ccy": "USD", "rate": 1.10}
            ],
            base_ccy="USD"
        )
        
        result = block.execute(inputs)
        
        # Forward fill should not be attempted
        assert "base_currency_positions" in result.model_dump()
    
    def test_config_forward_fill_lookback_days(self):
        """Test custom forward fill lookback days configuration."""
        block = FXConversionBlock()
        block.set_config(FXConversionConfig(forward_fill_lookback_days=10))
        
        config = block.get_config()
        assert config.forward_fill_lookback_days == 10
    
    def test_config_triangulation_base_currency(self):
        """Test custom triangulation base currency configuration."""
        block = FXConversionBlock()
        block.set_config(FXConversionConfig(triangulation_base_currency="EUR"))
        
        config = block.get_config()
        assert config.triangulation_base_currency == "EUR"
    
    def test_execute_direct_conversion(self):
        """Test execution with direct FX rate conversion."""
        block = FXConversionBlock()
        
        inputs = FXConversionInputs(
            positions=[
                {"symbol": "AAPL", "currency": "EUR", "value": 1000.0}
            ],
            fx_rates=[
                {"date": "2024-01-01", "base_ccy": "EUR", "quote_ccy": "USD", "rate": 1.10}
            ],
            base_ccy="USD"
        )
        
        result = block.execute(inputs)
        
        assert len(result.base_currency_positions) > 0

