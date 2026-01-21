"""
Unit tests for DistributionStatsBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.risk_distribution.distribution_stats import DistributionStatsBlock, DistributionStatsInputs, DistributionStatsConfig


class TestDistributionStatsBlock:
    """Test suite for DistributionStatsBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = DistributionStatsBlock()
        config = block.get_config()
        
        assert config.enable_mean_std is True
        assert config.enable_skewness_kurtosis is True
        assert config.enable_percentiles is True
        assert 1 in config.percentile_levels
        assert 5 in config.percentile_levels
        assert 50 in config.percentile_levels
        assert 99 in config.percentile_levels
    
    def test_execute_with_mean_std_disabled(self):
        """Test execution with mean/std disabled."""
        block = DistributionStatsBlock()
        block.set_config(DistributionStatsConfig(enable_mean_std=False))
        
        inputs = DistributionStatsInputs(returns_series=[0.01, -0.02, 0.03, -0.01, 0.02])
        
        result = block.execute(inputs)
        
        # Mean and std should be 0
        assert result.mean == 0.0
        assert result.standard_deviation == 0.0
    
    def test_execute_with_skewness_kurtosis_disabled(self):
        """Test execution with skewness/kurtosis disabled."""
        block = DistributionStatsBlock()
        block.set_config(DistributionStatsConfig(enable_skewness_kurtosis=False))
        
        inputs = DistributionStatsInputs(returns_series=[0.01, -0.02, 0.03, -0.01, 0.02])
        
        result = block.execute(inputs)
        
        # Skewness and kurtosis should be 0
        assert result.skewness == 0.0
        assert result.kurtosis == 0.0
    
    def test_execute_with_percentiles_disabled(self):
        """Test execution with percentiles disabled."""
        block = DistributionStatsBlock()
        block.set_config(DistributionStatsConfig(enable_percentiles=False))
        
        inputs = DistributionStatsInputs(returns_series=[0.01, -0.02, 0.03, -0.01, 0.02])
        
        result = block.execute(inputs)
        
        # Percentiles should be empty
        assert len(result.percentiles) == 0
    
    def test_config_percentile_levels(self):
        """Test custom percentile levels configuration."""
        block = DistributionStatsBlock()
        block.set_config(DistributionStatsConfig(percentile_levels=[10, 50, 90]))
        
        config = block.get_config()
        assert 10 in config.percentile_levels
        assert 50 in config.percentile_levels
        assert 90 in config.percentile_levels
        assert 1 not in config.percentile_levels
    
    def test_execute_all_enabled(self):
        """Test execution with all statistics enabled."""
        block = DistributionStatsBlock()
        
        inputs = DistributionStatsInputs(returns_series=[0.01, -0.02, 0.03, -0.01, 0.02, 0.05, -0.03])
        
        result = block.execute(inputs)
        
        assert result.mean is not None
        assert result.standard_deviation is not None
        assert result.skewness is not None
        assert result.kurtosis is not None
        assert len(result.percentiles) > 0

