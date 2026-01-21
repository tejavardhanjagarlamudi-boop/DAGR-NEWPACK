"""
Unit tests for ReturnsCalculationBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.returns.returns_calculation import ReturnsCalculationBlock, ReturnsCalculationInputs, ReturnsCalculationConfig


class TestReturnsCalculationBlock:
    """Test suite for ReturnsCalculationBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = ReturnsCalculationBlock()
        config = block.get_config()
        
        assert config.enable_hpr is True
        assert config.enable_twrr is True
        assert config.enable_portfolio_weighted is True
        assert config.enable_period_returns is True
        assert config.ecf_boundary_window_minutes == 30
        assert "MTD" in config.period_returns_enabled
        assert "YTD" in config.period_returns_enabled
        assert "ITD" in config.period_returns_enabled
    
    def test_execute_with_hpr_disabled(self):
        """Test execution with HPR calculation disabled."""
        block = ReturnsCalculationBlock()
        block.set_config(ReturnsCalculationConfig(enable_hpr=False))
        
        inputs = ReturnsCalculationInputs(
            adjusted_prices=[
                {"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0},
                {"date": "2024-01-02", "symbol": "AAPL", "adj_close": 151.0}
            ],
            positions=[],
            base_ccy="USD"
        )
        
        result = block.execute(inputs)
        
        # HPR returns should not be calculated
        assert len(result.daily_returns) == 0
    
    def test_execute_with_twrr_disabled(self):
        """Test execution with TWRR calculation disabled."""
        block = ReturnsCalculationBlock()
        block.set_config(ReturnsCalculationConfig(enable_twrr=False))
        
        inputs = ReturnsCalculationInputs(
            adjusted_prices=[
                {"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0},
                {"date": "2024-01-02", "symbol": "AAPL", "adj_close": 151.0}
            ],
            positions=[],
            base_ccy="USD"
        )
        
        result = block.execute(inputs)
        
        # TWRR returns should not be calculated
        assert len(result.twrr_returns) == 0
    
    def test_execute_with_portfolio_weighted_disabled(self):
        """Test execution with portfolio weighted returns disabled."""
        block = ReturnsCalculationBlock()
        block.set_config(ReturnsCalculationConfig(enable_portfolio_weighted=False))
        
        inputs = ReturnsCalculationInputs(
            adjusted_prices=[
                {"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0},
                {"date": "2024-01-02", "symbol": "AAPL", "adj_close": 151.0}
            ],
            positions=[],
            base_ccy="USD"
        )
        
        result = block.execute(inputs)
        
        # Portfolio weighted returns should not be calculated
        assert len(result.portfolio_returns) == 0
    
    def test_execute_with_period_returns_disabled(self):
        """Test execution with period returns disabled."""
        block = ReturnsCalculationBlock()
        block.set_config(ReturnsCalculationConfig(enable_period_returns=False))
        
        inputs = ReturnsCalculationInputs(
            adjusted_prices=[
                {"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0},
                {"date": "2024-01-02", "symbol": "AAPL", "adj_close": 151.0}
            ],
            positions=[],
            base_ccy="USD"
        )
        
        result = block.execute(inputs)
        
        # Period returns should be empty
        assert len(result.period_returns) == 0
    
    def test_config_ecf_boundary_window(self):
        """Test custom ECF boundary window configuration."""
        block = ReturnsCalculationBlock()
        block.set_config(ReturnsCalculationConfig(ecf_boundary_window_minutes=60))
        
        config = block.get_config()
        assert config.ecf_boundary_window_minutes == 60
    
    def test_config_period_returns_enabled(self):
        """Test custom period returns configuration."""
        block = ReturnsCalculationBlock()
        block.set_config(ReturnsCalculationConfig(period_returns_enabled=["MTD", "QTD"]))
        
        config = block.get_config()
        assert "MTD" in config.period_returns_enabled
        assert "QTD" in config.period_returns_enabled
        assert "YTD" not in config.period_returns_enabled
    
    def test_execute_all_enabled(self):
        """Test execution with all calculations enabled."""
        block = ReturnsCalculationBlock()
        
        inputs = ReturnsCalculationInputs(
            adjusted_prices=[
                {"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0},
                {"date": "2024-01-02", "symbol": "AAPL", "adj_close": 151.0}
            ],
            positions=[],
            base_ccy="USD"
        )
        
        result = block.execute(inputs)
        
        # All outputs should be present
        assert "daily_returns" in result.model_dump()
        assert "period_returns" in result.model_dump()
        assert "twrr_returns" in result.model_dump()
        assert "portfolio_returns" in result.model_dump()

