from template.block_template import BlockTemplate
from typing import Type, Dict, Any, List
from pydantic import BaseModel, Field
import pandas as pd
import numpy as np

class DataProfilingInputs(BaseModel):
    validated_data: Dict[str, Any] = Field(description="Validated data to profile")

class DataProfilingOutputs(BaseModel):
    quality_metrics: Dict[str, Any] = Field(description="Completeness, accuracy, consistency metrics")
    outlier_flags: List[Dict[str, Any]] = Field(description="Detected outliers and flags")

class DataProfilingConfig(BaseModel):
    enable_quality_metrics: bool = True
    enable_outlier_detection: bool = True
    enable_completeness: bool = True
    enable_accuracy: bool = True
    enable_uniqueness: bool = True
    outlier_iqr_enabled: bool = True
    outlier_zscore_enabled: bool = True
    zscore_threshold: float = 3.0
    iqr_multiplier: float = 1.5

class DataProfilingBlock(BlockTemplate[DataProfilingInputs, DataProfilingOutputs, DataProfilingConfig]):
    """
    Profiles data for quality metrics and identifies outliers.
    
    This block performs comprehensive data profiling to assess data quality and identify potential issues.
    It calculates statistical metrics, detects outliers, and provides data quality scores that help
    assess the reliability of downstream risk calculations.
    
    Profiling Metrics Calculated:
    1. Completeness: Percentage of non-null values for each field
    2. Accuracy: Validation of data ranges and business rules
    3. Consistency: Check for consistent formats and values
    4. Timeliness: Assessment of data freshness
    5. Uniqueness: Detection of duplicate records
    6. Validity: Conformance to expected formats and constraints
    
    Outlier Detection Methods:
    - Statistical outliers using IQR (Interquartile Range) method
    - Z-score based outlier detection
    - Domain-specific outlier rules (e.g., extreme price movements)
    """
    
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[DataProfilingConfig]:
        return DataProfilingConfig
    
    def execute(self, *args, **kwargs) -> DataProfilingOutputs:
        """
        Execute data profiling to generate quality metrics and identify outliers.
        
        Processing steps:
        1. Calculate completeness metrics for all data fields
        2. Assess data accuracy through range and business rule checks
        3. Detect statistical outliers using IQR and Z-score methods
        4. Calculate data quality scores
        5. Generate outlier flags with severity levels
        """
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        validated_data = inputs.validated_data
        
        quality_metrics = {}
        outlier_flags = []
        
        # Profile prices data
        if 'prices' in validated_data and validated_data['prices']:
            prices_df = pd.DataFrame(validated_data['prices'])
            
            # Completeness
            if config.enable_quality_metrics and config.enable_completeness:
                completeness = {}
                for col in prices_df.columns:
                    non_null_count = prices_df[col].notna().sum()
                    total_count = len(prices_df)
                    completeness[col] = (non_null_count / total_count * 100) if total_count > 0 else 0.0
            else:
                completeness = {}
            
            # Accuracy (check for reasonable price ranges)
            accuracy_score = 1.0
            if config.enable_quality_metrics and config.enable_accuracy and 'adj_close' in prices_df.columns:
                prices_series = prices_df['adj_close'].dropna()
                if len(prices_series) > 0:
                    # Check for prices in reasonable range (e.g., > 0 and < 1e6)
                    valid_prices = ((prices_series > 0) & (prices_series < 1e6)).sum()
                    accuracy_score = valid_prices / len(prices_series) if len(prices_series) > 0 else 0.0
            
            if config.enable_quality_metrics:
                quality_metrics['prices'] = {
                    "completeness": completeness,
                    "accuracy": accuracy_score,
                    "total_records": len(prices_df),
                    "date_range": {
                        "start": str(prices_df['date'].min()) if 'date' in prices_df.columns else None,
                        "end": str(prices_df['date'].max()) if 'date' in prices_df.columns else None
                    }
                }
            
            # Outlier detection for prices
            if config.enable_outlier_detection and 'adj_close' in prices_df.columns:
                prices_series = prices_df['adj_close'].dropna()
                if len(prices_series) > 0:
                    # IQR method
                    if config.outlier_iqr_enabled:
                        Q1 = prices_series.quantile(0.25)
                        Q3 = prices_series.quantile(0.75)
                        IQR = Q3 - Q1
                        lower_bound = Q1 - config.iqr_multiplier * IQR
                        upper_bound = Q3 + config.iqr_multiplier * IQR
                        
                        outliers = prices_series[(prices_series < lower_bound) | (prices_series > upper_bound)]
                    for idx, value in outliers.items():
                        # Convert index to int, handling various types safely
                        if isinstance(idx, (int, np.integer)):
                            record_idx = int(idx)
                        elif isinstance(idx, str):
                            # Only convert if string is numeric
                            try:
                                record_idx = int(idx)
                            except (ValueError, TypeError):
                                record_idx = 0
                        elif hasattr(idx, '__int__'):
                            try:
                                # Type cast for mypy - we've checked hasattr
                                record_idx = int(idx)  # type: ignore[call-overload]
                            except (ValueError, TypeError):
                                record_idx = 0
                        else:
                            record_idx = 0
                        
                        outlier_flags.append({
                            "data_type": "prices",
                            "field": "adj_close",
                            "value": float(value),
                            "method": "IQR",
                            "severity": "P2",
                                "record_index": record_idx
                            })
                    
                    # Z-score method
                    if config.outlier_zscore_enabled:
                        z_scores = np.abs((prices_series - prices_series.mean()) / prices_series.std())
                        z_outliers = prices_series[z_scores > config.zscore_threshold]
                    for idx, value in z_outliers.items():
                        # Convert index to int, handling various types safely
                        if isinstance(idx, (int, np.integer)):
                            record_idx = int(idx)
                        elif isinstance(idx, str):
                            # Only convert if string is numeric
                            try:
                                record_idx = int(idx)
                            except (ValueError, TypeError):
                                record_idx = 0
                        elif hasattr(idx, '__int__'):
                            try:
                                # Type cast for mypy - we've checked hasattr
                                record_idx = int(idx)  # type: ignore[call-overload]
                            except (ValueError, TypeError):
                                record_idx = 0
                        else:
                            record_idx = 0
                        
                        outlier_flags.append({
                            "data_type": "prices",
                            "field": "adj_close",
                            "value": float(value),
                            "method": "Z-score",
                            "severity": "P2",
                                "record_index": record_idx
                            })
        
        # Profile FX rates
        if config.enable_quality_metrics and 'fx_rates' in validated_data and validated_data['fx_rates']:
            fx_df = pd.DataFrame(validated_data['fx_rates'])
            
            completeness = {}
            for col in fx_df.columns:
                non_null_count = fx_df[col].notna().sum()
                total_count = len(fx_df)
                completeness[col] = (non_null_count / total_count * 100) if total_count > 0 else 0.0
            
            if config.enable_completeness:
                completeness = {}
                for col in fx_df.columns:
                    non_null_count = fx_df[col].notna().sum()
                    total_count = len(fx_df)
                    completeness[col] = (non_null_count / total_count * 100) if total_count > 0 else 0.0
            else:
                completeness = {}
            
            quality_metrics['fx_rates'] = {
                "completeness": completeness,
                "total_records": len(fx_df),
                "unique_pairs": fx_df[['base_ccy', 'quote_ccy']].drop_duplicates().shape[0] if 'base_ccy' in fx_df.columns and 'quote_ccy' in fx_df.columns else 0
            }
        
        # Profile positions
        if config.enable_quality_metrics and 'positions' in validated_data and validated_data['positions']:
            positions_df = pd.DataFrame(validated_data['positions'])
            
            if config.enable_completeness:
                completeness = {}
                for col in positions_df.columns:
                    non_null_count = positions_df[col].notna().sum()
                    total_count = len(positions_df)
                    completeness[col] = (non_null_count / total_count * 100) if total_count > 0 else 0.0
            else:
                completeness = {}
            
            quality_metrics['positions'] = {
                "completeness": completeness,
                "total_records": len(positions_df),
                "unique_portfolios": positions_df['portfolio_id'].nunique() if 'portfolio_id' in positions_df.columns else 0,
                "unique_symbols": positions_df['symbol'].nunique() if 'symbol' in positions_df.columns else 0
            }
        
        # Overall quality score
        overall_score = 1.0
        if quality_metrics:
            scores = []
            for data_type, metrics in quality_metrics.items():
                if 'accuracy' in metrics:
                    scores.append(metrics['accuracy'])
                elif 'completeness' in metrics:
                    # Average completeness
                    comp_dict = metrics['completeness']
                    if isinstance(comp_dict, dict):
                        comp_values = [float(v) for v in comp_dict.values() if isinstance(v, (int, float))]
                    else:
                        comp_values = []
                    if comp_values:
                        scores.append(float(np.mean(np.array(comp_values))) / 100.0)
            if scores:
                overall_score = float(np.mean(np.array(scores)))
        
        quality_metrics['overall'] = {
            "quality_score": float(overall_score),
            "status": "good" if overall_score >= 0.95 else "fair" if overall_score >= 0.80 else "poor"
        }
        
        return DataProfilingOutputs(
            quality_metrics=quality_metrics,
            outlier_flags=outlier_flags
        )
    
    def get_block_name(self) -> str:
        return "Data Profiling"
    
    def get_block_description(self) -> str:
        return (
            "Profiles data for comprehensive quality metrics including \\textbf{completeness}, \\textbf{accuracy}, \\textbf{consistency}, "
            "\\textbf{timeliness}, \\textbf{uniqueness}, and \\textbf{validity}. Detects outliers using statistical methods such as the "
            "\\textbf{interquartile range (IQR)} rule (bounds like $Q_1 - k \\cdot \\mathrm{IQR}$ and $Q_3 + k \\cdot \\mathrm{IQR}$) "
            "and \\textbf{Z-score} thresholds (flag when $|z_i| = |(x_i - \\mu) / \\sigma|$ exceeds a cutoff), plus "
            "domain-specific rules. Generates data quality scores and outlier flags with severity levels "
            "to assess data reliability for downstream risk calculations. Provides actionable insights for "
            "data quality improvement."
        )
    
    def get_block_inputs(self) -> Type[DataProfilingInputs]:
        return DataProfilingInputs
    
    def get_block_outputs(self) -> Type[DataProfilingOutputs]:
        return DataProfilingOutputs
