"""
Unit tests for TrackingErrorBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.factor_risk.tracking_error import TrackingErrorBlock, TrackingErrorInputs, TrackingErrorConfig


class TestTrackingErrorBlock:
    """Test suite for TrackingErrorBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = TrackingErrorBlock()
        config = block.get_config()
        
        assert config.enable_factor_risk is True
        assert config.enable_idiosyncratic_risk is True
        assert config.enable_breakdown_percentages is True
    
    def test_execute_with_factor_risk_disabled(self):
        """Test execution with factor risk disabled."""
        block = TrackingErrorBlock()
        block.set_config(TrackingErrorConfig(enable_factor_risk=False))
        
        inputs = TrackingErrorInputs(
            factor_exposures_portfolio={"Market": 1.0, "Size": 0.5},
            factor_exposures_benchmark={"Market": 1.0, "Size": 0.3}
        )
        
        result = block.execute(inputs)
        
        # Factor risk should be 0
        assert result.factor_risk == 0.0
    
    def test_execute_with_idiosyncratic_risk_disabled(self):
        """Test execution with idiosyncratic risk disabled."""
        block = TrackingErrorBlock()
        block.set_config(TrackingErrorConfig(enable_idiosyncratic_risk=False))
        
        inputs = TrackingErrorInputs(
            factor_exposures_portfolio={"Market": 1.0, "Size": 0.5},
            factor_exposures_benchmark={"Market": 1.0, "Size": 0.3}
        )
        
        result = block.execute(inputs)
        
        # Idiosyncratic risk should be 0
        assert result.idiosyncratic_risk == 0.0
    
    def test_execute_with_breakdown_percentages_disabled(self):
        """Test execution with breakdown percentages disabled."""
        block = TrackingErrorBlock()
        block.set_config(TrackingErrorConfig(enable_breakdown_percentages=False))
        
        inputs = TrackingErrorInputs(
            factor_exposures_portfolio={"Market": 1.0, "Size": 0.5},
            factor_exposures_benchmark={"Market": 1.0, "Size": 0.3}
        )
        
        result = block.execute(inputs)
        
        # Percentages should be 0
        assert result.factor_percentage == 0.0
        assert result.idiosyncratic_percentage == 0.0

