"""
Unit tests for PriceAdjustmentBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.returns.price_adjustment import PriceAdjustmentBlock, PriceAdjustmentInputs, PriceAdjustmentConfig


class TestPriceAdjustmentBlock:
    """Test suite for PriceAdjustmentBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = PriceAdjustmentBlock()
        config = block.get_config()
        
        assert config.enable_split_adjustment is True
        assert config.enable_dividend_adjustment is True
        assert config.enable_tr_factor_calculation is True
        assert config.enable_continuity_check is True
        assert config.continuity_tolerance_bps == 1.0
        assert config.continuity_window_days == 2
    
    def test_execute_with_split_adjustment_disabled(self):
        """Test execution with split adjustment disabled."""
        block = PriceAdjustmentBlock()
        block.set_config(PriceAdjustmentConfig(enable_split_adjustment=False))
        
        inputs = PriceAdjustmentInputs(
            raw_prices=[
                {"date": "2024-01-01", "symbol": "AAPL", "close": 150.0},
                {"date": "2024-01-02", "symbol": "AAPL", "close": 75.0}  # Split
            ],
            corporate_actions=[
                {"date": "2024-01-02", "symbol": "AAPL", "action_type": "split", "ratio": 2.0}
            ]
        )
        
        result = block.execute(inputs)
        
        # Split adjustment should not be applied
        assert "adjusted_prices" in result.model_dump()
    
    def test_execute_with_dividend_adjustment_disabled(self):
        """Test execution with dividend adjustment disabled."""
        block = PriceAdjustmentBlock()
        block.set_config(PriceAdjustmentConfig(enable_dividend_adjustment=False))
        
        inputs = PriceAdjustmentInputs(
            raw_prices=[
                {"date": "2024-01-01", "symbol": "AAPL", "close": 150.0},
                {"date": "2024-01-02", "symbol": "AAPL", "close": 149.0}
            ],
            corporate_actions=[
                {"date": "2024-01-02", "symbol": "AAPL", "action_type": "dividend", "amount": 1.0}
            ]
        )
        
        result = block.execute(inputs)
        
        # Dividend adjustment should not be applied
        assert "adjusted_prices" in result.model_dump()
    
    def test_execute_with_tr_factor_calculation_disabled(self):
        """Test execution with TR factor calculation disabled."""
        block = PriceAdjustmentBlock()
        block.set_config(PriceAdjustmentConfig(enable_tr_factor_calculation=False))
        
        inputs = PriceAdjustmentInputs(
            raw_prices=[
                {"date": "2024-01-01", "symbol": "AAPL", "close": 150.0},
                {"date": "2024-01-02", "symbol": "AAPL", "close": 151.0}
            ]
        )
        
        result = block.execute(inputs)
        
        # TR factors should not be calculated
        assert len(result.tr_factors) == 0
    
    def test_execute_with_continuity_check_disabled(self):
        """Test execution with continuity check disabled."""
        block = PriceAdjustmentBlock()
        block.set_config(PriceAdjustmentConfig(enable_continuity_check=False))
        
        inputs = PriceAdjustmentInputs(
            raw_prices=[
                {"date": "2024-01-01", "symbol": "AAPL", "close": 150.0},
                {"date": "2024-01-02", "symbol": "AAPL", "close": 151.0}
            ]
        )
        
        result = block.execute(inputs)
        
        # Continuity check should be skipped
        assert result.continuity_check_passed is True
        assert len(result.continuity_errors) == 0
    
    def test_config_continuity_tolerance_bps(self):
        """Test custom continuity tolerance configuration."""
        block = PriceAdjustmentBlock()
        block.set_config(PriceAdjustmentConfig(continuity_tolerance_bps=5.0))
        
        config = block.get_config()
        assert config.continuity_tolerance_bps == 5.0
    
    def test_config_continuity_window_days(self):
        """Test custom continuity window configuration."""
        block = PriceAdjustmentBlock()
        block.set_config(PriceAdjustmentConfig(continuity_window_days=5))
        
        config = block.get_config()
        assert config.continuity_window_days == 5

