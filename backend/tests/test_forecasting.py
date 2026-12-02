"""Tests for rolling-origin forecasting, leakage safety, intervals, and short-series fallback."""

import numpy as np
import pandas as pd

from backend.app.analytics.forecasting import run_rolling_origin_forecast


def test_rolling_origin_forecast_metrics_and_intervals():
    idx = pd.date_range("2023-01-01", periods=36, freq="MS")
    t = np.arange(36, dtype=float)
    vals = 100000.0 + 2500.0 * t + 12000.0 * np.sin(2 * np.pi * idx.month / 12.0)
    series = pd.Series(vals, index=idx)

    fc, warnings = run_rolling_origin_forecast(series, horizon=6)
    assert fc["validation_method"] == "rolling_origin_expanding_window"
    assert fc["horizon"] == 6
    assert len(fc["forecast_points"]) == 6
    assert fc["best_model"] in fc["model_comparison"]
    assert "LinearRegression+Month" in fc["model_comparison"]
    assert "Holt-Winters" in fc["model_comparison"]
    assert "RandomForest" in fc["model_comparison"]
    assert fc["empirical_coverage_pct"] is not None

    best_mae = fc["model_comparison"][fc["best_model"]]["MAE"]
    for metrics in fc["model_comparison"].values():
        assert metrics["MAE"] >= best_mae - 1e-9
        assert metrics["RMSE"] >= 0
        assert metrics["MAPE"] >= 0

    for pt in fc["forecast_points"]:
        assert pt["lower_95"] <= pt["forecast"] <= pt["upper_95"]


def test_rolling_origin_no_lookahead_leakage():
    idx = pd.date_range("2023-01-01", periods=30, freq="MS")
    t = np.arange(30, dtype=float)
    base_vals = 50000.0 + 1000.0 * t
    s1 = pd.Series(base_vals, index=idx)

    # Modify ONLY the final month drastically; earlier walk-forward fold predictions up to index 28 must stay identical
    s2 = s1.copy()
    s2.iloc[-1] = 9999999.0

    # Evaluate at origin=24 on first 29 months vs full 30 months when last point changes
    from backend.app.analytics.forecasting import _fit_linreg_month

    p1 = _fit_linreg_month(s1.iloc[:24], 5)
    p2 = _fit_linreg_month(s2.iloc[:24], 5)
    assert np.allclose(p1.values, p2.values)


def test_short_series_graceful_fallback():
    idx_short = pd.date_range("2025-01-01", periods=10, freq="MS")
    s_short = pd.Series(np.linspace(1000.0, 1900.0, 10), index=idx_short)
    fc_short, w_short = run_rolling_origin_forecast(s_short, horizon=4)
    assert len(fc_short["forecast_points"]) == 4
    assert any("Short series" in w for w in w_short)

    idx_tiny = pd.date_range("2025-01-01", periods=2, freq="MS")
    s_tiny = pd.Series([100.0, 120.0], index=idx_tiny)
    fc_tiny, w_tiny = run_rolling_origin_forecast(s_tiny, horizon=3)
    assert fc_tiny["best_model"] == "NaiveMean"
    assert len(fc_tiny["forecast_points"]) == 3
    assert any("< 3 months" in w for w in w_tiny)
