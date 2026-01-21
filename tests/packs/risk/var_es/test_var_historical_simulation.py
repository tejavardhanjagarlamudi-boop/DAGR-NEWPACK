"""
Unit tests for VaRHistoricalSimulationBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.var_es.var_historical_simulation import VaRHistoricalSimulationBlock, VaRHistoricalSimulationInputs, VaRHistoricalSimulationConfig


class TestVaRHistoricalSimulationBlock:
    """Test suite for VaRHistoricalSimulationBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = VaRHistoricalSimulationBlock()
        config = block.get_config()
        
        assert config.lookback_window == 250
        assert config.confidence_level == 0.95
        assert config.min_lookback_days == 100
        assert config.max_lookback_days == 1000
        assert config.enable_backtesting is True
        assert config.backtesting_window_days == 30
    
    def test_execute_with_backtesting_disabled(self):
        """Test execution with backtesting disabled."""
        block = VaRHistoricalSimulationBlock()
        block.set_config(VaRHistoricalSimulationConfig(enable_backtesting=False))
        
        inputs = VaRHistoricalSimulationInputs(
            weights=[{"symbol": "AAPL", "weight": 1.0}],
            historical_prices=[
                {"date": "2024-01-01", "symbol": "AAPL", "close": 150.0},
                {"date": "2024-01-02", "symbol": "AAPL", "close": 151.0}
            ]
        )
        
        result = block.execute(inputs)
        
        # Backtesting metrics should be 0 or None
        assert result.exceptions_30d == 0
        assert result.coverage_ratio == 0.0
    
    def test_config_lookback_window(self):
        """Test custom lookback window configuration."""
        block = VaRHistoricalSimulationBlock()
        block.set_config(VaRHistoricalSimulationConfig(lookback_window=500))
        
        config = block.get_config()
        assert config.lookback_window == 500
    
    def test_config_confidence_level(self):
        """Test custom confidence level configuration."""
        block = VaRHistoricalSimulationBlock()
        block.set_config(VaRHistoricalSimulationConfig(confidence_level=0.99))
        
        config = block.get_config()
        assert config.confidence_level == 0.99
    
    def test_config_backtesting_window(self):
        """Test custom backtesting window configuration."""
        block = VaRHistoricalSimulationBlock()
        block.set_config(VaRHistoricalSimulationConfig(backtesting_window_days=60))
        
        config = block.get_config()
        assert config.backtesting_window_days == 60
    
    def test_config_lookback_limits(self):
        """Test custom lookback limits configuration."""
        block = VaRHistoricalSimulationBlock()
        block.set_config(VaRHistoricalSimulationConfig(min_lookback_days=200, max_lookback_days=2000))
        
        config = block.get_config()
        assert config.min_lookback_days == 200
        assert config.max_lookback_days == 2000

