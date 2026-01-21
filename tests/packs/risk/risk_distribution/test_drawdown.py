"""
Unit tests for DrawdownBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.risk_distribution.drawdown import DrawdownBlock, DrawdownInputs, DrawdownConfig


class TestDrawdownBlock:
    """Test suite for DrawdownBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = DrawdownBlock()
        config = block.get_config()
        
        assert config.enable_max_drawdown is True
        assert config.enable_drawdown_series is True
        assert config.enable_drawdown_duration is True
    
    def test_execute_with_max_drawdown_disabled(self):
        """Test execution with max drawdown disabled."""
        block = DrawdownBlock()
        block.set_config(DrawdownConfig(enable_max_drawdown=False))
        
        inputs = DrawdownInputs(returns_series=[0.01, -0.05, 0.02, -0.10, 0.03])
        
        result = block.execute(inputs)
        
        # Max drawdown should be 0
        assert result.max_drawdown == 0.0
    
    def test_execute_with_drawdown_series_disabled(self):
        """Test execution with drawdown series disabled."""
        block = DrawdownBlock()
        block.set_config(DrawdownConfig(enable_drawdown_series=False))
        
        inputs = DrawdownInputs(returns_series=[0.01, -0.05, 0.02, -0.10, 0.03])
        
        result = block.execute(inputs)
        
        # Drawdown series should be empty
        assert len(result.drawdown_series) == 0
    
    def test_execute_with_drawdown_duration_disabled(self):
        """Test execution with drawdown duration disabled."""
        block = DrawdownBlock()
        block.set_config(DrawdownConfig(enable_drawdown_duration=False))
        
        inputs = DrawdownInputs(returns_series=[0.01, -0.05, 0.02, -0.10, 0.03])
        
        result = block.execute(inputs)
        
        # Drawdown duration should be 0
        assert result.drawdown_duration == 0
    
    def test_execute_with_cumulative_returns(self):
        """Test execution with cumulative returns input."""
        block = DrawdownBlock()
        
        inputs = DrawdownInputs(
            cumulative_returns=[1.0, 1.01, 0.96, 0.98, 0.88, 0.91],
            initial_value=1.0
        )
        
        result = block.execute(inputs)
        
        assert result.max_drawdown is not None
        assert result.peak_value is not None
        assert result.trough_value is not None

