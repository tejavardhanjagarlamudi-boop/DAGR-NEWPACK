"""
Unit tests for VaRBacktestingBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.var_es.var_backtesting import VaRBacktestingBlock, VaRBacktestingInputs, VaRBacktestingConfig


class TestVaRBacktestingBlock:
    """Test suite for VaRBacktestingBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = VaRBacktestingBlock()
        config = block.get_config()
        
        assert config.confidence_level == 0.95
        assert config.warning_band_lower_multiplier == 0.5
        assert config.warning_band_upper_multiplier == 1.5
    
    def test_execute_basic_backtesting(self):
        """Test basic VaR backtesting calculation."""
        block = VaRBacktestingBlock()
        
        inputs = VaRBacktestingInputs(
            var_series=[0.05, 0.06, 0.05, 0.04, 0.05],
            actual_returns=[0.01, -0.07, 0.02, -0.03, 0.01]
        )
        
        result = block.execute(inputs)
        
        assert result.coverage_ratio is not None
        assert result.exceptions_count >= 0
        assert isinstance(result.var_coverage_warn, bool)
        assert result.kupiec_lr is not None
        assert result.kupiec_p_value is not None
        assert result.expected_exceptions is not None
    
    def test_config_confidence_level(self):
        """Test custom confidence level configuration."""
        block = VaRBacktestingBlock()
        block.set_config(VaRBacktestingConfig(confidence_level=0.99))
        
        config = block.get_config()
        assert config.confidence_level == 0.99
    
    def test_config_warning_band_multipliers(self):
        """Test custom warning band multipliers configuration."""
        block = VaRBacktestingBlock()
        block.set_config(VaRBacktestingConfig(
            warning_band_lower_multiplier=0.3,
            warning_band_upper_multiplier=2.0
        ))
        
        config = block.get_config()
        assert config.warning_band_lower_multiplier == 0.3
        assert config.warning_band_upper_multiplier == 2.0

