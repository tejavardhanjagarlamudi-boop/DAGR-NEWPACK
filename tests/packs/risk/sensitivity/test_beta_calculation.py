"""
Unit tests for BetaCalculationBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.sensitivity.beta_calculation import BetaCalculationBlock, BetaCalculationInputs, BetaCalculationConfig


class TestBetaCalculationBlock:
    """Test suite for BetaCalculationBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = BetaCalculationBlock()
        config = block.get_config()
        
        assert config.window == 252
        assert config.enable_alpha is True
        assert config.enable_correlation is True
        assert config.enable_r_squared is True
    
    def test_execute_with_alpha_disabled(self):
        """Test execution with alpha disabled."""
        block = BetaCalculationBlock()
        block.set_config(BetaCalculationConfig(enable_alpha=False))
        
        inputs = BetaCalculationInputs(
            portfolio_returns=[0.01, -0.02, 0.03, -0.01, 0.02],
            market_returns=[0.01, -0.015, 0.02, -0.005, 0.015]
        )
        
        result = block.execute(inputs)
        
        # Alpha should be 0
        assert result.alpha == 0.0
    
    def test_execute_with_correlation_disabled(self):
        """Test execution with correlation disabled."""
        block = BetaCalculationBlock()
        block.set_config(BetaCalculationConfig(enable_correlation=False))
        
        inputs = BetaCalculationInputs(
            portfolio_returns=[0.01, -0.02, 0.03, -0.01, 0.02],
            market_returns=[0.01, -0.015, 0.02, -0.005, 0.015]
        )
        
        result = block.execute(inputs)
        
        # Correlation should be 0
        assert result.correlation == 0.0
    
    def test_execute_with_r_squared_disabled(self):
        """Test execution with R-squared disabled."""
        block = BetaCalculationBlock()
        block.set_config(BetaCalculationConfig(enable_r_squared=False))
        
        inputs = BetaCalculationInputs(
            portfolio_returns=[0.01, -0.02, 0.03, -0.01, 0.02],
            market_returns=[0.01, -0.015, 0.02, -0.005, 0.015]
        )
        
        result = block.execute(inputs)
        
        # R-squared should be 0
        assert result.r_squared == 0.0
    
    def test_config_window(self):
        """Test custom window configuration."""
        block = BetaCalculationBlock()
        block.set_config(BetaCalculationConfig(window=120))
        
        config = block.get_config()
        assert config.window == 120

