"""
Unit tests for DataProfilingBlock.

Tests focus on verifying correct output for different configurations.
"""
import pytest
from packs.risk.data.data_profiling import DataProfilingBlock, DataProfilingInputs, DataProfilingConfig


class TestDataProfilingBlock:
    """Test suite for DataProfilingBlock with different configurations."""
    
    def test_default_config(self):
        """Test block with default configuration."""
        block = DataProfilingBlock()
        config = block.get_config()
        
        assert config.enable_quality_metrics is True
        assert config.enable_outlier_detection is True
        assert config.enable_completeness is True
        assert config.enable_accuracy is True
        assert config.enable_uniqueness is True
        assert config.outlier_iqr_enabled is True
        assert config.outlier_zscore_enabled is True
        assert config.zscore_threshold == 3.0
        assert config.iqr_multiplier == 1.5
    
    def test_execute_with_all_metrics_enabled(self):
        """Test execution with all quality metrics enabled."""
        block = DataProfilingBlock()
        
        inputs = DataProfilingInputs(
            validated_data={
                "prices": [
                    {"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0},
                    {"date": "2024-01-02", "symbol": "AAPL", "adj_close": 151.0}
                ]
            }
        )
        
        result = block.execute(inputs)
        
        assert "quality_metrics" in result.model_dump()
        assert "outlier_flags" in result.model_dump()
        assert "prices" in result.quality_metrics
    
    def test_execute_with_quality_metrics_disabled(self):
        """Test execution with quality metrics disabled."""
        block = DataProfilingBlock()
        block.set_config(DataProfilingConfig(enable_quality_metrics=False))
        
        inputs = DataProfilingInputs(
            validated_data={
                "prices": [
                    {"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0}
                ]
            }
        )
        
        result = block.execute(inputs)
        
        # Quality metrics should not be calculated
        assert "prices" not in result.quality_metrics
    
    def test_execute_with_completeness_disabled(self):
        """Test execution with completeness check disabled."""
        block = DataProfilingBlock()
        block.set_config(DataProfilingConfig(enable_completeness=False))
        
        inputs = DataProfilingInputs(
            validated_data={
                "prices": [
                    {"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0}
                ]
            }
        )
        
        result = block.execute(inputs)
        
        # Completeness should be empty dict
        if "prices" in result.quality_metrics:
            assert result.quality_metrics["prices"].get("completeness") == {}
    
    def test_execute_with_accuracy_disabled(self):
        """Test execution with accuracy check disabled."""
        block = DataProfilingBlock()
        block.set_config(DataProfilingConfig(enable_accuracy=False))
        
        inputs = DataProfilingInputs(
            validated_data={
                "prices": [
                    {"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0}
                ]
            }
        )
        
        result = block.execute(inputs)
        
        # Accuracy should not be calculated
        if "prices" in result.quality_metrics:
            assert "accuracy" not in result.quality_metrics["prices"] or result.quality_metrics["prices"]["accuracy"] == 1.0
    
    def test_execute_with_outlier_detection_disabled(self):
        """Test execution with outlier detection disabled."""
        block = DataProfilingBlock()
        block.set_config(DataProfilingConfig(enable_outlier_detection=False))
        
        inputs = DataProfilingInputs(
            validated_data={
                "prices": [
                    {"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0},
                    {"date": "2024-01-02", "symbol": "AAPL", "adj_close": 1000.0}  # Potential outlier
                ]
            }
        )
        
        result = block.execute(inputs)
        
        # Outlier flags should be empty
        assert len(result.outlier_flags) == 0
    
    def test_execute_with_iqr_disabled(self):
        """Test execution with IQR outlier detection disabled."""
        block = DataProfilingBlock()
        block.set_config(DataProfilingConfig(outlier_iqr_enabled=False))
        
        inputs = DataProfilingInputs(
            validated_data={
                "prices": [
                    {"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0},
                    {"date": "2024-01-02", "symbol": "AAPL", "adj_close": 1000.0}  # Potential outlier
                ]
            }
        )
        
        result = block.execute(inputs)
        
        # IQR outliers should not be detected
        iqr_outliers = [o for o in result.outlier_flags if o.get("method") == "IQR"]
        assert len(iqr_outliers) == 0
    
    def test_execute_with_zscore_disabled(self):
        """Test execution with Z-score outlier detection disabled."""
        block = DataProfilingBlock()
        block.set_config(DataProfilingConfig(outlier_zscore_enabled=False))
        
        inputs = DataProfilingInputs(
            validated_data={
                "prices": [
                    {"date": "2024-01-01", "symbol": "AAPL", "adj_close": 150.0},
                    {"date": "2024-01-02", "symbol": "AAPL", "adj_close": 1000.0}  # Potential outlier
                ]
            }
        )
        
        result = block.execute(inputs)
        
        # Z-score outliers should not be detected
        zscore_outliers = [o for o in result.outlier_flags if o.get("method") == "Z-score"]
        assert len(zscore_outliers) == 0
    
    def test_config_zscore_threshold(self):
        """Test custom Z-score threshold configuration."""
        block = DataProfilingBlock()
        block.set_config(DataProfilingConfig(zscore_threshold=2.5))
        
        config = block.get_config()
        assert config.zscore_threshold == 2.5
    
    def test_config_iqr_multiplier(self):
        """Test custom IQR multiplier configuration."""
        block = DataProfilingBlock()
        block.set_config(DataProfilingConfig(iqr_multiplier=2.0))
        
        config = block.get_config()
        assert config.iqr_multiplier == 2.0
    
    def test_execute_empty_data(self):
        """Test execution with empty validated data."""
        block = DataProfilingBlock()
        inputs = DataProfilingInputs(validated_data={})
        
        result = block.execute(inputs)
        
        assert result.quality_metrics == {}
        assert len(result.outlier_flags) == 0

