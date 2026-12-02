"""Rolling-origin (walk-forward) forecasting node with multi-model comparison and intervals."""

from typing import Any, Callable, Dict, List, Tuple
import warnings as py_warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from backend.app.analytics.helpers import append_log, append_warning, safe_float

try:
    from xgboost import XGBRegressor

    HAS_XGBOOST = True
except ImportError:
    HAS_XGBOOST = False


def _calendar_features(index: pd.DatetimeIndex, start_date: pd.Timestamp) -> np.ndarray:
    """Build deterministic time index + 11 month one-hot indicators without future leakage."""
    t = np.array([(dt.year - start_date.year) * 12 + (dt.month - start_date.month) for dt in index], dtype=float)
    feats = [t]
    for m in range(2, 13):
        feats.append(np.asarray(index.month == m, dtype=float))
    return np.column_stack(feats)


def _trend_only_features(index: pd.DatetimeIndex, start_date: pd.Timestamp) -> np.ndarray:
    t = np.array([(dt.year - start_date.year) * 12 + (dt.month - start_date.month) for dt in index], dtype=float)
    return t.reshape(-1, 1)


def _future_index(last_dt: pd.Timestamp, horizon: int) -> pd.DatetimeIndex:
    return pd.date_range(last_dt, periods=horizon + 1, freq="MS")[1:]


def _fit_linreg_month(train: pd.Series, horizon: int) -> pd.Series:
    dt_idx = pd.DatetimeIndex(train.index)
    start_dt = dt_idx[0]
    X_tr = _calendar_features(dt_idx, start_dt)
    model = LinearRegression().fit(X_tr, np.asarray(train.values, dtype=float))
    idx = _future_index(dt_idx[-1], horizon)
    return pd.Series(model.predict(_calendar_features(idx, start_dt)), index=idx)


def _fit_linear_trend(train: pd.Series, horizon: int) -> pd.Series:
    dt_idx = pd.DatetimeIndex(train.index)
    start_dt = dt_idx[0]
    X_tr = _trend_only_features(dt_idx, start_dt)
    model = LinearRegression().fit(X_tr, np.asarray(train.values, dtype=float))
    idx = _future_index(dt_idx[-1], horizon)
    return pd.Series(model.predict(_trend_only_features(idx, start_dt)), index=idx)


def _fit_holt_winters(train: pd.Series, horizon: int) -> pd.Series:
    idx = _future_index(train.index[-1], horizon)
    with py_warnings.catch_warnings():
        py_warnings.simplefilter("ignore")
        if len(train) >= 24:
            fit = ExponentialSmoothing(
                train.astype(float),
                trend="add",
                seasonal="add",
                seasonal_periods=12,
                initialization_method="estimated",
            ).fit(optimized=True)
        else:
            fit = ExponentialSmoothing(
                train.astype(float),
                trend="add",
                seasonal=None,
                initialization_method="estimated",
            ).fit(optimized=True)
        preds = fit.forecast(horizon)
    return pd.Series(np.asarray(preds, dtype=float), index=idx)


def _fit_random_forest(train: pd.Series, horizon: int) -> pd.Series:
    dt_idx = pd.DatetimeIndex(train.index)
    start_dt = dt_idx[0]
    X_tr = _calendar_features(dt_idx, start_dt)
    model = RandomForestRegressor(n_estimators=200, random_state=0).fit(X_tr, np.asarray(train.values, dtype=float))
    idx = _future_index(dt_idx[-1], horizon)
    return pd.Series(model.predict(_calendar_features(idx, start_dt)), index=idx)


def _fit_xgboost(train: pd.Series, horizon: int) -> pd.Series:
    dt_idx = pd.DatetimeIndex(train.index)
    start_dt = dt_idx[0]
    X_tr = _calendar_features(dt_idx, start_dt)
    model = XGBRegressor(
        n_estimators=150,
        max_depth=3,
        learning_rate=0.08,
        subsample=0.9,
        random_state=0,
        verbosity=0,
    ).fit(X_tr, np.asarray(train.values, dtype=float))
    idx = _future_index(dt_idx[-1], horizon)
    return pd.Series(model.predict(_calendar_features(idx, start_dt)), index=idx)


def _fit_arima(train: pd.Series, horizon: int) -> pd.Series:
    idx = _future_index(train.index[-1], horizon)
    with py_warnings.catch_warnings():
        py_warnings.simplefilter("ignore")
        fit = ARIMA(train.astype(float), order=(1, 1, 1)).fit()
        preds = fit.forecast(steps=horizon)
    return pd.Series(np.asarray(preds, dtype=float), index=idx)


def _fit_naive_mean(train: pd.Series, horizon: int) -> pd.Series:
    idx = _future_index(train.index[-1], horizon)
    val = float(train.mean()) if len(train) > 0 else 0.0
    return pd.Series(np.full(horizon, val, dtype=float), index=idx)


def _compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    err = y_true - y_pred
    mae = float(np.mean(np.abs(err)))
    rmse = float(np.sqrt(np.mean(err ** 2)))
    non_zero = np.abs(y_true) > 1e-9
    if np.any(non_zero):
        mape = float(np.mean(np.abs(err[non_zero]) / np.abs(y_true[non_zero])) * 100.0)
    else:
        mape = 0.0
    return {
        "MAE": round(safe_float(mae), 2),
        "RMSE": round(safe_float(rmse), 2),
        "MAPE": round(safe_float(mape), 2),
    }


def _select_origins(n_obs: int, min_train: int, max_origins: int = 4) -> List[int]:
    """Choose expanding-window split origins with zero look-ahead."""
    available = list(range(min_train, n_obs))
    if len(available) <= max_origins:
        return available
    step = max(1, len(available) // max_origins)
    origins = available[::step][:max_origins]
    if origins[-1] != available[-1]:
        origins.append(available[-1])
    return origins


def run_rolling_origin_forecast(
    monthly_series: pd.Series,
    horizon: int = 6,
) -> Tuple[Dict[str, Any], List[str]]:
    """
    Evaluate candidate forecasting models using expanding rolling-origin validation,
    pick best by MAE, refit on full history, and produce horizon forecasts with 95% intervals.
    """
    horizon = max(1, min(int(horizon), 24))
    series = monthly_series.sort_index().astype(float)
    n_obs = len(series)
    warnings_out: List[str] = []

    if n_obs < 3:
        warnings_out.append("Very short series (< 3 months): falling back to flat baseline forecast without validation split.")
        fc = _fit_naive_mean(series, horizon)
        sd = float(series.std()) if n_obs > 1 else max(abs(float(series.mean())) * 0.15, 1.0)
        lo = np.maximum(0.0, fc - 1.96 * sd) if (series >= 0).all() else fc - 1.96 * sd
        hi = fc + 1.96 * sd
        return {
            "validation_method": "baseline_fallback_short_series",
            "horizon": horizon,
            "best_model": "NaiveMean",
            "empirical_coverage_pct": None,
            "model_comparison": {"NaiveMean": {"MAE": 0.0, "RMSE": round(safe_float(sd), 2), "MAPE": 0.0, "eval_points": 0}},
            "forecast_points": [
                {"month": d.strftime("%Y-%m"), "date": d.strftime("%Y-%m-%d"), "forecast": round(safe_float(v), 2), "lower_95": round(safe_float(l), 2), "upper_95": round(safe_float(h), 2)}
                for d, v, l, h in zip(fc.index, np.asarray(fc), np.asarray(lo), np.asarray(hi))
            ],
            "model_forecasts": {"NaiveMean": [round(safe_float(v), 2) for v in fc.to_numpy()]},
            "forecast_total": round(safe_float(fc.sum()), 2),
        }, warnings_out

    if n_obs < 18:
        warnings_out.append(
            f"Short series ({n_obs} months < 18): using non-seasonal rolling-origin validation and simpler models."
        )
        candidates: Dict[str, Callable[[pd.Series, int], pd.Series]] = {
            "LinearTrend": _fit_linear_trend,
            "HoltLinear": _fit_holt_winters,
            "RandomForest": _fit_random_forest,
        }
        min_train = max(3, n_obs // 2)
        eval_step = min(3, n_obs - min_train)
        validation_method = "rolling_origin_short_series"
    else:
        candidates = {
            "LinearRegression+Month": _fit_linreg_month,
            "Holt-Winters": _fit_holt_winters,
            "RandomForest": _fit_random_forest,
            "ARIMA(1,1,1)": _fit_arima,
        }
        if HAS_XGBOOST:
            candidates["XGBoost"] = _fit_xgboost
        # Ensure >= 24 training points when series allows two full seasonal cycles for Holt-Winters
        min_train = 24 if n_obs >= 30 else max(12, n_obs - 6)
        eval_step = min(horizon, max(3, n_obs - min_train))
        validation_method = "rolling_origin_expanding_window"

    origins = _select_origins(n_obs, min_train=min_train, max_origins=4)

    model_table: Dict[str, Dict[str, Any]] = {}
    oof_actuals: Dict[str, List[float]] = {}
    oof_preds: Dict[str, List[float]] = {}

    for name, fn in candidates.items():
        actuals_list: List[float] = []
        preds_list: List[float] = []
        failed = False
        for origin in origins:
            tr = series.iloc[:origin]
            te = series.iloc[origin : origin + eval_step]
            if te.empty:
                continue
            try:
                p = fn(tr, len(te))
                actuals_list.extend([float(v) for v in te.values])
                preds_list.extend([float(v) for v in p.values])
            except Exception:
                failed = True
                break
        if failed or not actuals_list:
            continue
        y_true = np.asarray(actuals_list, dtype=float)
        y_pred = np.asarray(preds_list, dtype=float)
        metrics = _compute_metrics(y_true, y_pred)
        metrics["eval_points"] = int(len(y_true))
        metrics["origins_count"] = int(len(origins))
        model_table[name] = metrics
        oof_actuals[name] = actuals_list
        oof_preds[name] = preds_list

    if not model_table:
        warnings_out.append("All advanced forecasters failed to converge; falling back to LinearTrend.")
        fc = _fit_linear_trend(series, horizon)
        resid_sd = float(series.std()) if float(series.std()) > 0 else 1.0
        model_table["LinearTrend"] = {"MAE": round(resid_sd, 2), "RMSE": round(resid_sd, 2), "MAPE": 0.0, "eval_points": 0, "origins_count": 0}
        best_model = "LinearTrend"
        empirical_coverage = None
        model_forecasts = {"LinearTrend": [round(safe_float(v), 2) for v in fc.values]}
    else:
        best_model = min(model_table, key=lambda k: model_table[k]["MAE"])
        resid_sd = max(float(model_table[best_model]["RMSE"]), 1e-6)
        best_true = np.asarray(oof_actuals[best_model], dtype=float)
        best_pred = np.asarray(oof_preds[best_model], dtype=float)
        covered = np.abs(best_true - best_pred) <= 1.96 * resid_sd
        empirical_coverage = round(float(np.mean(covered) * 100.0), 1)

        model_forecasts = {}
        for name in list(model_table.keys()):
            try:
                m_fc = candidates[name](series, horizon)
                model_forecasts[name] = [round(safe_float(v), 2) for v in m_fc.values]
            except Exception:
                continue

        fc = candidates[best_model](series, horizon)

    non_negative = bool((series >= 0).all())
    lo = fc - 1.96 * resid_sd
    if non_negative:
        lo = np.maximum(0.0, lo)
    hi = fc + 1.96 * resid_sd

    forecast_points = [
        {
            "month": dt.strftime("%Y-%m"),
            "date": dt.strftime("%Y-%m-%d"),
            "forecast": round(safe_float(val), 2),
            "lower_95": round(safe_float(l), 2),
            "upper_95": round(safe_float(h), 2),
        }
        for dt, val, l, h in zip(fc.index, np.asarray(fc), np.asarray(lo), np.asarray(hi))
    ]

    return {
        "validation_method": validation_method,
        "origins": origins,
        "horizon": horizon,
        "best_model": best_model,
        "residual_rmse": round(safe_float(resid_sd), 2),
        "empirical_coverage_pct": empirical_coverage,
        "model_comparison": model_table,
        "forecast_points": forecast_points,
        "model_forecasts": model_forecasts,
        "forecast_total": round(safe_float(fc.sum()), 2),
    }, warnings_out


def node_forecast(state: Dict[str, Any]) -> Dict[str, Any]:
    """LangGraph forecast node executing rolling-origin model selection and forecasting."""
    results = dict(state.get("results", {}))
    monthly_records = results.get("monthly_series", [])
    if not monthly_records:
        raise ValueError("forecast node requires monthly_series computed by monthly_revenue.")

    idx = pd.to_datetime([r["date"] for r in monthly_records])
    series = pd.Series([float(r["value"]) for r in monthly_records], index=idx)
    horizon = int(state.get("horizon", 6))

    fc_payload, fc_warnings = run_rolling_origin_forecast(series, horizon=horizon)
    results["forecast"] = fc_payload
    results["kpis"] = {
        **results.get("kpis", {}),
        "best_forecast_model": fc_payload["best_model"],
        "forecast_horizon_months": fc_payload["horizon"],
        "forecast_total": fc_payload["forecast_total"],
    }

    warnings = list(state.get("warnings", []))
    for w in fc_warnings:
        warnings = append_warning({"warnings": warnings}, w)

    best_name = fc_payload["best_model"]
    best_mape = fc_payload["model_comparison"].get(best_name, {}).get("MAPE", 0.0)
    return {
        "results": results,
        "warnings": warnings,
        "log": append_log(
            state,
            f"forecast: selected {best_name} (walk-forward MAPE {best_mape:.1f}%); next {horizon} months total {fc_payload['forecast_total']:,.0f}",
        ),
    }
