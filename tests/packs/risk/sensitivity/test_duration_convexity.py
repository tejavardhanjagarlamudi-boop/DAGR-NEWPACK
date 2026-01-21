"""
Unit tests for DurationConvexityBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.sensitivity.duration_convexity import DurationConvexityBlock, DurationConvexityInputs, DurationConvexityConfig


class TestDurationConvexityBlock:
    """Test suite for DurationConvexityBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = DurationConvexityBlock()
        config = block.get_config()
        
        assert config.enable_duration is True
        assert config.enable_convexity is True
        assert config.enable_dv01 is True
    
    def test_execute_with_duration_disabled(self):
        """Test execution with duration disabled."""
        block = DurationConvexityBlock()
        block.set_config(DurationConvexityConfig(enable_duration=False))
        
        inputs = DurationConvexityInputs(
            security_master={
                "BOND1": {"duration": 5.0, "convexity": 25.0},
                "BOND2": {"duration": 7.0, "convexity": 30.0}
            },
            positions=[
                {"security_id": "BOND1", "value": 1000.0},
                {"security_id": "BOND2", "value": 2000.0}
            ]
        )
        
        result = block.execute(inputs)
        
        # Duration should be 0
        assert result.portfolio_duration == 0.0
    
    def test_execute_with_convexity_disabled(self):
        """Test execution with convexity disabled."""
        block = DurationConvexityBlock()
        block.set_config(DurationConvexityConfig(enable_convexity=False))
        
        inputs = DurationConvexityInputs(
            security_master={
                "BOND1": {"duration": 5.0, "convexity": 25.0},
                "BOND2": {"duration": 7.0, "convexity": 30.0}
            },
            positions=[
                {"security_id": "BOND1", "value": 1000.0},
                {"security_id": "BOND2", "value": 2000.0}
            ]
        )
        
        result = block.execute(inputs)
        
        # Convexity should be 0
        assert result.portfolio_convexity == 0.0
    
    def test_execute_with_dv01_disabled(self):
        """Test execution with DV01 disabled."""
        block = DurationConvexityBlock()
        block.set_config(DurationConvexityConfig(enable_dv01=False))
        
        inputs = DurationConvexityInputs(
            security_master={
                "BOND1": {"duration": 5.0, "convexity": 25.0},
                "BOND2": {"duration": 7.0, "convexity": 30.0}
            },
            positions=[
                {"security_id": "BOND1", "value": 1000.0},
                {"security_id": "BOND2", "value": 2000.0}
            ]
        )
        
        result = block.execute(inputs)
        
        # DV01 should be 0
        assert result.dv01 == 0.0

