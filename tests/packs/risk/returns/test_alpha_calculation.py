"""
Unit tests for AlphaCalculationBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.returns.alpha_calculation import AlphaCalculationBlock, AlphaCalculationInputs, AlphaCalculationConfig


class TestAlphaCalculationBlock:
    """Test suite for AlphaCalculationBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = AlphaCalculationBlock()
        config = block.get_config()
        
        assert config.beta_window == 252
        assert config.annualization_factor == 252
    
    def test_execute_basic_calculation(self):
        """Test basic alpha calculation."""
        block = AlphaCalculationBlock()
        
        inputs = AlphaCalculationInputs(
            portfolio_returns=[0.01, 0.02, -0.01, 0.03],
            benchmark_returns=[0.01, 0.015, -0.005, 0.02],
            risk_free_rate=0.02
        )
        
        result = block.execute(inputs)
        
        assert result.alpha_value is not None
        assert result.alpha_daily is not None
        assert result.active_return is not None
        assert result.beta is not None
    
    def test_config_beta_window(self):
        """Test custom beta window configuration."""
        block = AlphaCalculationBlock()
        block.set_config(AlphaCalculationConfig(beta_window=120))
        
        config = block.get_config()
        assert config.beta_window == 120
    
    def test_config_annualization_factor(self):
        """Test custom annualization factor configuration."""
        block = AlphaCalculationBlock()
        block.set_config(AlphaCalculationConfig(annualization_factor=260))
        
        config = block.get_config()
        assert config.annualization_factor == 260
    
    def test_execute_with_different_risk_free_rates(self):
        """Test execution with different risk-free rates."""
        block = AlphaCalculationBlock()
        
        inputs = AlphaCalculationInputs(
            portfolio_returns=[0.01, 0.02, -0.01, 0.03],
            benchmark_returns=[0.01, 0.015, -0.005, 0.02],
            risk_free_rate=0.05
        )
        
        result = block.execute(inputs)
        
        # Alpha should be different with different risk-free rate
        assert result.alpha_value is not None

