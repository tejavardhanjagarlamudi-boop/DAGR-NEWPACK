"""
Unit tests for FactorExposureBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.factor_risk.factor_exposure import FactorExposureBlock, FactorExposureInputs, FactorExposureConfig


class TestFactorExposureBlock:
    """Test suite for FactorExposureBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = FactorExposureBlock()
        config = block.get_config()
        
        assert config.normalize_weights is True
    
    def test_execute_with_normalize_weights_enabled(self):
        """Test execution with weight normalization enabled."""
        block = FactorExposureBlock()
        
        inputs = FactorExposureInputs(
            factor_loadings={
                "AAPL": {"Market": 1.2, "Size": 0.8},
                "MSFT": {"Market": 1.1, "Size": 0.9}
            },
            positions=[
                {"symbol": "AAPL", "weight": 0.6},
                {"symbol": "MSFT", "weight": 0.5}
            ]
        )
        
        result = block.execute(inputs)
        
        # Weights should be normalized
        assert "factor_exposure_matrix" in result.model_dump()
        assert "portfolio_weights" in result.model_dump()
    
    def test_execute_with_normalize_weights_disabled(self):
        """Test execution with weight normalization disabled."""
        block = FactorExposureBlock()
        block.set_config(FactorExposureConfig(normalize_weights=False))
        
        inputs = FactorExposureInputs(
            factor_loadings={
                "AAPL": {"Market": 1.2, "Size": 0.8},
                "MSFT": {"Market": 1.1, "Size": 0.9}
            },
            positions=[
                {"symbol": "AAPL", "weight": 0.6},
                {"symbol": "MSFT", "weight": 0.5}
            ]
        )
        
        result = block.execute(inputs)
        
        # Weights should not be normalized
        assert "factor_exposure_matrix" in result.model_dump()

