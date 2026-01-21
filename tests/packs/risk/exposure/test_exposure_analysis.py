"""
Unit tests for ExposureAnalysisBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.exposure.exposure_analysis import ExposureAnalysisBlock, ExposureAnalysisInputs, ExposureAnalysisConfig


class TestExposureAnalysisBlock:
    """Test suite for ExposureAnalysisBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = ExposureAnalysisBlock()
        config = block.get_config()
        
        assert config.enable_asset_exposure is True
        assert config.enable_sector_exposure is True
        assert config.enable_region_exposure is True
        assert config.enable_net_gross_exposure is True
    
    def test_execute_with_asset_exposure_disabled(self):
        """Test execution with asset exposure disabled."""
        block = ExposureAnalysisBlock()
        block.set_config(ExposureAnalysisConfig(enable_asset_exposure=False))
        
        inputs = ExposureAnalysisInputs(
            positions=[
                {"symbol": "AAPL", "value": 1000.0},
                {"symbol": "MSFT", "value": 2000.0}
            ],
            security_master={
                "AAPL": {"sector": "Technology", "region": "US"},
                "MSFT": {"sector": "Technology", "region": "US"}
            }
        )
        
        result = block.execute(inputs)
        
        # Asset exposures should be empty
        assert len(result.asset_exposures) == 0
    
    def test_execute_with_sector_exposure_disabled(self):
        """Test execution with sector exposure disabled."""
        block = ExposureAnalysisBlock()
        block.set_config(ExposureAnalysisConfig(enable_sector_exposure=False))
        
        inputs = ExposureAnalysisInputs(
            positions=[
                {"symbol": "AAPL", "value": 1000.0},
                {"symbol": "MSFT", "value": 2000.0}
            ],
            security_master={
                "AAPL": {"sector": "Technology", "region": "US"},
                "MSFT": {"sector": "Technology", "region": "US"}
            }
        )
        
        result = block.execute(inputs)
        
        # Sector exposures should be empty
        assert len(result.sector_exposures) == 0
    
    def test_execute_with_region_exposure_disabled(self):
        """Test execution with region exposure disabled."""
        block = ExposureAnalysisBlock()
        block.set_config(ExposureAnalysisConfig(enable_region_exposure=False))
        
        inputs = ExposureAnalysisInputs(
            positions=[
                {"symbol": "AAPL", "value": 1000.0},
                {"symbol": "MSFT", "value": 2000.0}
            ],
            security_master={
                "AAPL": {"sector": "Technology", "region": "US"},
                "MSFT": {"sector": "Technology", "region": "US"}
            }
        )
        
        result = block.execute(inputs)
        
        # Region exposures should be empty
        assert len(result.region_exposures) == 0
    
    def test_execute_with_net_gross_exposure_disabled(self):
        """Test execution with net/gross exposure disabled."""
        block = ExposureAnalysisBlock()
        block.set_config(ExposureAnalysisConfig(enable_net_gross_exposure=False))
        
        inputs = ExposureAnalysisInputs(
            positions=[
                {"symbol": "AAPL", "value": 1000.0},
                {"symbol": "MSFT", "value": 2000.0}
            ],
            security_master={
                "AAPL": {"sector": "Technology", "region": "US"},
                "MSFT": {"sector": "Technology", "region": "US"}
            }
        )
        
        result = block.execute(inputs)
        
        # Net/gross exposures should be 0
        assert result.net_exposure == 0.0
        assert result.gross_exposure == 0.0

