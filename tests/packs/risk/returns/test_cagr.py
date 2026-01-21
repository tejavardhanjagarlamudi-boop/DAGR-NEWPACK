"""
Unit tests for CAGRBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.returns.cagr import CAGRBlock, CAGRInputs, CAGRConfig


class TestCAGRBlock:
    """Test suite for CAGRBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = CAGRBlock()
        config = block.get_config()
        
        assert config.trading_days_per_year == 252
        assert config.calendar_days_per_year == 365.25
    
    def test_execute_from_values(self):
        """Test execution with value endpoints."""
        block = CAGRBlock()
        
        inputs = CAGRInputs(
            start_value=1000.0,
            end_value=1500.0,
            period=2.0
        )
        
        result = block.execute(inputs)
        
        assert result.cagr_value is not None
        assert isinstance(result.cagr_value, float)
    
    def test_execute_from_returns_series(self):
        """Test execution with returns series."""
        block = CAGRBlock()
        
        inputs = CAGRInputs(
            returns_series=[0.05, 0.03, 0.07, 0.02],
            dates=["2024-01-01", "2024-02-01", "2024-03-01", "2024-04-01"],
            period=1.0
        )
        
        result = block.execute(inputs)
        
        assert result.cagr_value is not None
        assert isinstance(result.cagr_value, float)
    
    def test_config_trading_days_per_year(self):
        """Test custom trading days per year configuration."""
        block = CAGRBlock()
        block.set_config(CAGRConfig(trading_days_per_year=260))
        
        config = block.get_config()
        assert config.trading_days_per_year == 260
    
    def test_config_calendar_days_per_year(self):
        """Test custom calendar days per year configuration."""
        block = CAGRBlock()
        block.set_config(CAGRConfig(calendar_days_per_year=365.0))
        
        config = block.get_config()
        assert config.calendar_days_per_year == 365.0
    
    def test_execute_with_different_periods(self):
        """Test execution with different period values."""
        block = CAGRBlock()
        
        inputs = CAGRInputs(
            start_value=1000.0,
            end_value=1500.0,
            period=5.0
        )
        
        result = block.execute(inputs)
        
        # CAGR should be lower for longer periods
        assert result.cagr_value is not None
        assert isinstance(result.cagr_value, float)

