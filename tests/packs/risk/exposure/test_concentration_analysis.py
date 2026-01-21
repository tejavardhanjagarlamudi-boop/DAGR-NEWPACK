"""
Unit tests for ConcentrationAnalysisBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.exposure.concentration_analysis import ConcentrationAnalysisBlock, ConcentrationAnalysisInputs, ConcentrationAnalysisConfig


class TestConcentrationAnalysisBlock:
    """Test suite for ConcentrationAnalysisBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = ConcentrationAnalysisBlock()
        config = block.get_config()
        
        assert config.enable_hhi is True
        assert config.enable_effective_holdings is True
        assert config.enable_top_n_analysis is True
        assert config.top_n == 10
    
    def test_execute_with_hhi_disabled(self):
        """Test execution with HHI disabled."""
        block = ConcentrationAnalysisBlock()
        block.set_config(ConcentrationAnalysisConfig(enable_hhi=False))
        
        inputs = ConcentrationAnalysisInputs(
            positions=[
                {"symbol": "AAPL", "weight": 0.3},
                {"symbol": "MSFT", "weight": 0.2},
                {"symbol": "GOOGL", "weight": 0.5}
            ]
        )
        
        result = block.execute(inputs)
        
        # HHI should be 0
        assert result.hhi == 0.0
    
    def test_execute_with_effective_holdings_disabled(self):
        """Test execution with effective holdings disabled."""
        block = ConcentrationAnalysisBlock()
        block.set_config(ConcentrationAnalysisConfig(enable_effective_holdings=False))
        
        inputs = ConcentrationAnalysisInputs(
            positions=[
                {"symbol": "AAPL", "weight": 0.3},
                {"symbol": "MSFT", "weight": 0.2},
                {"symbol": "GOOGL", "weight": 0.5}
            ]
        )
        
        result = block.execute(inputs)
        
        # Effective holdings should be 0
        assert result.effective_holdings == 0.0
    
    def test_execute_with_top_n_analysis_disabled(self):
        """Test execution with top N analysis disabled."""
        block = ConcentrationAnalysisBlock()
        block.set_config(ConcentrationAnalysisConfig(enable_top_n_analysis=False))
        
        inputs = ConcentrationAnalysisInputs(
            positions=[
                {"symbol": "AAPL", "weight": 0.3},
                {"symbol": "MSFT", "weight": 0.2},
                {"symbol": "GOOGL", "weight": 0.5}
            ]
        )
        
        result = block.execute(inputs)
        
        # Top N concentration should be 0
        assert result.top_n_concentration == 0.0
        assert len(result.top_holdings) == 0
    
    def test_config_top_n(self):
        """Test custom top N configuration."""
        block = ConcentrationAnalysisBlock()
        block.set_config(ConcentrationAnalysisConfig(top_n=5))
        
        config = block.get_config()
        assert config.top_n == 5

