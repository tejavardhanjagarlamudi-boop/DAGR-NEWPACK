"""
Unit tests for ExpectedReturnBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.returns.expected_return import ExpectedReturnBlock, ExpectedReturnInputs, ExpectedReturnConfig


class TestExpectedReturnBlock:
    """Test suite for ExpectedReturnBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = ExpectedReturnBlock()
        config = block.get_config()
        
        assert config.trading_days_per_year == 252
    
    def test_execute_basic_calculation(self):
        """Test basic expected return calculation."""
        block = ExpectedReturnBlock()
        
        inputs = ExpectedReturnInputs(
            risk_free_rate=0.02,
            beta=1.2,
            market_return=0.10
        )
        
        result = block.execute(inputs)
        
        assert result.expected_return_annual is not None
        assert result.expected_return_daily is not None
        assert result.expected_return_bps is not None
        assert result.expected_return_bps_daily is not None
    
    def test_config_trading_days_per_year(self):
        """Test custom trading days per year configuration."""
        block = ExpectedReturnBlock()
        block.set_config(ExpectedReturnConfig(trading_days_per_year=260))
        
        config = block.get_config()
        assert config.trading_days_per_year == 260
    
    def test_execute_with_different_betas(self):
        """Test execution with different beta values."""
        block = ExpectedReturnBlock()
        
        # Beta = 1.0
        inputs1 = ExpectedReturnInputs(
            risk_free_rate=0.02,
            beta=1.0,
            market_return=0.10
        )
        result1 = block.execute(inputs1)
        
        # Beta = 1.5
        inputs2 = ExpectedReturnInputs(
            risk_free_rate=0.02,
            beta=1.5,
            market_return=0.10
        )
        result2 = block.execute(inputs2)
        
        # Higher beta should yield higher expected return
        assert result2.expected_return_annual > result1.expected_return_annual

