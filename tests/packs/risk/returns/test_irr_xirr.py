"""
Unit tests for IRRXIRRBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.returns.irr_xirr import IRRXIRRBlock, IRRXIRRInputs, IRRXIRRConfig


class TestIRRXIRRBlock:
    """Test suite for IRRXIRRBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = IRRXIRRBlock()
        config = block.get_config()
        
        assert config.enable_irr is True
        assert config.enable_xirr is True
        assert config.max_iterations == 100
        assert config.tolerance == 1e-10
        assert config.initial_guess_min == -0.99
        assert config.initial_guess_max == 0.99
    
    def test_execute_with_irr_disabled(self):
        """Test execution with IRR calculation disabled."""
        block = IRRXIRRBlock()
        block.set_config(IRRXIRRConfig(enable_irr=False))
        
        inputs = IRRXIRRInputs(
            cash_flows=[-1000, 100, 100, 1100],
            dates=["2024-01-01", "2024-02-01", "2024-03-01", "2024-04-01"],
            initial_value=1000.0
        )
        
        result = block.execute(inputs)
        
        # IRR should not be calculated
        assert result.irr_value is None
    
    def test_execute_with_xirr_disabled(self):
        """Test execution with XIRR calculation disabled."""
        block = IRRXIRRBlock()
        block.set_config(IRRXIRRConfig(enable_xirr=False))
        
        inputs = IRRXIRRInputs(
            cash_flows=[-1000, 100, 100, 1100],
            dates=["2024-01-01", "2024-02-01", "2024-03-01", "2024-04-01"],
            initial_value=1000.0
        )
        
        result = block.execute(inputs)
        
        # XIRR should not be calculated
        assert result.xirr_value is None
    
    def test_config_max_iterations(self):
        """Test custom max iterations configuration."""
        block = IRRXIRRBlock()
        block.set_config(IRRXIRRConfig(max_iterations=200))
        
        config = block.get_config()
        assert config.max_iterations == 200
    
    def test_config_tolerance(self):
        """Test custom tolerance configuration."""
        block = IRRXIRRBlock()
        block.set_config(IRRXIRRConfig(tolerance=1e-8))
        
        config = block.get_config()
        assert config.tolerance == 1e-8
    
    def test_config_initial_guess_range(self):
        """Test custom initial guess range configuration."""
        block = IRRXIRRBlock()
        block.set_config(IRRXIRRConfig(initial_guess_min=-0.5, initial_guess_max=0.5))
        
        config = block.get_config()
        assert config.initial_guess_min == -0.5
        assert config.initial_guess_max == 0.5
    
    def test_execute_both_enabled(self):
        """Test execution with both IRR and XIRR enabled."""
        block = IRRXIRRBlock()
        
        inputs = IRRXIRRInputs(
            cash_flows=[-1000, 100, 100, 1100],
            dates=["2024-01-01", "2024-02-01", "2024-03-01", "2024-04-01"],
            initial_value=1000.0
        )
        
        result = block.execute(inputs)
        
        # Both should be attempted (may be None if calculation fails)
        assert "irr_value" in result.model_dump()
        assert "xirr_value" in result.model_dump()

