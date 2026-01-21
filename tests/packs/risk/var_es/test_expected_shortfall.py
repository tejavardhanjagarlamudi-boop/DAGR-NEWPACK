"""
Unit tests for ExpectedShortfallBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.var_es.expected_shortfall import ExpectedShortfallBlock, ExpectedShortfallInputs, ExpectedShortfallConfig


class TestExpectedShortfallBlock:
    """Test suite for ExpectedShortfallBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = ExpectedShortfallBlock()
        config = block.get_config()
        
        assert config.confidence_level == 0.95
    
    def test_execute_basic_calculation(self):
        """Test basic expected shortfall calculation."""
        block = ExpectedShortfallBlock()
        
        inputs = ExpectedShortfallInputs(
            historical_returns=[0.01, -0.02, 0.03, -0.05, 0.02, -0.10, 0.01],
            var_threshold=0.05
        )
        
        result = block.execute(inputs)
        
        assert result.es_value is not None
        assert result.cvar_value is not None
        assert result.confidence_level == 0.95
        assert result.tail_return_count >= 0
    
    def test_config_confidence_level(self):
        """Test custom confidence level configuration."""
        block = ExpectedShortfallBlock()
        block.set_config(ExpectedShortfallConfig(confidence_level=0.99))
        
        config = block.get_config()
        assert config.confidence_level == 0.99
    
    def test_execute_with_different_var_thresholds(self):
        """Test execution with different VaR thresholds."""
        block = ExpectedShortfallBlock()
        
        inputs1 = ExpectedShortfallInputs(
            historical_returns=[0.01, -0.02, 0.03, -0.05, 0.02, -0.10, 0.01],
            var_threshold=0.03
        )
        result1 = block.execute(inputs1)
        
        inputs2 = ExpectedShortfallInputs(
            historical_returns=[0.01, -0.02, 0.03, -0.05, 0.02, -0.10, 0.01],
            var_threshold=0.08
        )
        result2 = block.execute(inputs2)
        
        # Different thresholds should yield different ES values
        assert result1.es_value != result2.es_value

