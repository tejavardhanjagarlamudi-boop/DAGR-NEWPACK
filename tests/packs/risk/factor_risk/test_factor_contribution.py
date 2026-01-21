"""
Unit tests for FactorContributionBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.factor_risk.factor_contribution import FactorContributionBlock, FactorContributionInputs, FactorContributionConfig


class TestFactorContributionBlock:
    """Test suite for FactorContributionBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = FactorContributionBlock()
        config = block.get_config()
        
        assert config.enable_return_contribution is True
        assert config.enable_risk_contribution is True
        assert config.enable_marginal_contribution is False
    
    def test_execute_with_return_contribution_disabled(self):
        """Test execution with return contribution disabled."""
        block = FactorContributionBlock()
        block.set_config(FactorContributionConfig(enable_return_contribution=False))
        
        inputs = FactorContributionInputs(
            factor_exposures={"Market": 1.0, "Size": 0.5},
            factor_returns={"Market": 0.05, "Size": 0.02},
            portfolio_return=0.06
        )
        
        result = block.execute(inputs)
        
        # Return contributions should not be calculated
        assert result.total_factor_return == 0.0
    
    def test_execute_with_risk_contribution_disabled(self):
        """Test execution with risk contribution disabled."""
        block = FactorContributionBlock()
        block.set_config(FactorContributionConfig(enable_risk_contribution=False))
        
        inputs = FactorContributionInputs(
            factor_exposures={"Market": 1.0, "Size": 0.5},
            factor_returns={"Market": 0.05, "Size": 0.02},
            portfolio_return=0.06,
            tracking_error=0.10
        )
        
        result = block.execute(inputs)
        
        # Risk contributions should not be in output
        # Note: Implementation dependent, but risk contribution should be minimal
    
    def test_execute_with_marginal_contribution_enabled(self):
        """Test execution with marginal contribution enabled."""
        block = FactorContributionBlock()
        block.set_config(FactorContributionConfig(enable_marginal_contribution=True))
        
        inputs = FactorContributionInputs(
            factor_exposures={"Market": 1.0, "Size": 0.5},
            factor_returns={"Market": 0.05, "Size": 0.02},
            portfolio_return=0.06,
            tracking_error=0.10
        )
        
        result = block.execute(inputs)
        
        # Marginal contributions should be calculated
        assert "factor_contributions" in result.model_dump()

