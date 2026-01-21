"""
Unit tests for StressTestBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.stress_testing.stress_test import StressTestBlock, StressTestInputs, StressTestConfig


class TestStressTestBlock:
    """Test suite for StressTestBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = StressTestBlock()
        config = block.get_config()
        
        assert config.enable_multi_asset_stress is True
        assert config.enable_portfolio_level_stress is True
    
    def test_execute_with_multi_asset_stress_disabled(self):
        """Test execution with multi-asset stress disabled."""
        block = StressTestBlock()
        block.set_config(StressTestConfig(enable_multi_asset_stress=False))
        
        inputs = StressTestInputs(
            positions=[
                {"symbol": "AAPL", "value": 1000.0},
                {"symbol": "MSFT", "value": 2000.0}
            ],
            scenario_data={
                "crisis_2008": {
                    "AAPL": -0.20,
                    "MSFT": -0.15
                }
            }
        )
        
        result = block.execute(inputs)
        
        # Multi-asset stress should not be applied
        # Results may only contain portfolio-level stress
        assert "stress_results" in result.model_dump()
    
    def test_execute_with_portfolio_level_stress_disabled(self):
        """Test execution with portfolio-level stress disabled."""
        block = StressTestBlock()
        block.set_config(StressTestConfig(enable_portfolio_level_stress=False))
        
        inputs = StressTestInputs(
            positions=[
                {"symbol": "AAPL", "value": 1000.0},
                {"symbol": "MSFT", "value": 2000.0}
            ],
            scenario_data={
                "crisis_2008": {
                    "portfolio_return": -0.18
                }
            }
        )
        
        result = block.execute(inputs)
        
        # Portfolio-level stress should not be applied
        # Results may only contain multi-asset stress
        assert "stress_results" in result.model_dump()
    
    def test_execute_both_enabled(self):
        """Test execution with both stress types enabled."""
        block = StressTestBlock()
        
        inputs = StressTestInputs(
            positions=[
                {"symbol": "AAPL", "value": 1000.0},
                {"symbol": "MSFT", "value": 2000.0}
            ],
            scenario_data={
                "crisis_2008": {
                    "AAPL": -0.20,
                    "MSFT": -0.15
                },
                "covid_2020": {
                    "portfolio_return": -0.30
                }
            }
        )
        
        result = block.execute(inputs)
        
        assert result.current_value is not None
        assert "stress_results" in result.model_dump()

