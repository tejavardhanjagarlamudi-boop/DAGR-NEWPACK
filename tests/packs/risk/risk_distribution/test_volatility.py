"""
Unit tests for VolatilityBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.risk_distribution.volatility import VolatilityBlock, VolatilityInputs, VolatilityConfig


class TestVolatilityBlock:
    """Test suite for VolatilityBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = VolatilityBlock()
        config = block.get_config()
        
        assert config.enable_realized_volatility is True
        assert config.enable_rolling_volatility is True
        assert config.enable_annualization is True
        assert config.window_size == 252
        assert config.calendar == "trading"
        assert config.trading_days_per_year == 252
        assert config.calendar_days_per_year == 365.25
    
    def test_execute_with_realized_volatility_disabled(self):
        """Test execution with realized volatility disabled."""
        block = VolatilityBlock()
        block.set_config(VolatilityConfig(enable_realized_volatility=False))
        
        inputs = VolatilityInputs(returns_series=[0.01, -0.02, 0.03, -0.01, 0.02])
        
        result = block.execute(inputs)
        
        # Realized volatility should not be calculated
        assert result.realized_volatility == 0.0
    
    def test_execute_with_rolling_volatility_disabled(self):
        """Test execution with rolling volatility disabled."""
        block = VolatilityBlock()
        block.set_config(VolatilityConfig(enable_rolling_volatility=False))
        
        inputs = VolatilityInputs(returns_series=[0.01, -0.02, 0.03, -0.01, 0.02])
        
        result = block.execute(inputs)
        
        # Rolling volatility should be empty
        assert len(result.rolling_volatility) == 0
    
    def test_execute_with_annualization_disabled(self):
        """Test execution with annualization disabled."""
        block = VolatilityBlock()
        block.set_config(VolatilityConfig(enable_annualization=False))
        
        inputs = VolatilityInputs(returns_series=[0.01, -0.02, 0.03, -0.01, 0.02])
        
        result = block.execute(inputs)
        
        # Annualized volatility should be 0 or same as daily
        assert result.realized_volatility_annual == 0.0 or result.realized_volatility_annual == result.realized_volatility
    
    def test_config_window_size(self):
        """Test custom window size configuration."""
        block = VolatilityBlock()
        block.set_config(VolatilityConfig(window_size=60))
        
        config = block.get_config()
        assert config.window_size == 60
    
    def test_config_calendar_trading(self):
        """Test trading calendar configuration."""
        block = VolatilityBlock()
        block.set_config(VolatilityConfig(calendar="trading"))
        
        config = block.get_config()
        assert config.calendar == "trading"
    
    def test_config_calendar_calendar(self):
        """Test calendar days configuration."""
        block = VolatilityBlock()
        block.set_config(VolatilityConfig(calendar="calendar"))
        
        config = block.get_config()
        assert config.calendar == "calendar"
    
    def test_config_trading_days_per_year(self):
        """Test custom trading days per year configuration."""
        block = VolatilityBlock()
        block.set_config(VolatilityConfig(trading_days_per_year=260))
        
        config = block.get_config()
        assert config.trading_days_per_year == 260

