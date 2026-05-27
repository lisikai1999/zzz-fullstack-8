from typing import List
import numpy as np
import pandas as pd


BARRA_FACTORS = ["size", "momentum", "volatility", "value", "quality", "liquidity"]


def factor_attribution(
    equity_curve: List[dict],
    factor_exposures: pd.DataFrame,
    symbol: str,
) -> dict:
    """
    Barra-style factor attribution via cross-sectional regression.

    factor_exposures: DataFrame with columns [symbol, trade_date] + BARRA_FACTORS
    Returns: dict with factor contributions and residual (alpha).
    """
    if len(equity_curve) < 10:
        return {}

    eq_df = pd.DataFrame(equity_curve)
    eq_df["return"] = eq_df["equity"].pct_change()
    eq_df = eq_df.dropna()

    if "timestamp" in eq_df.columns:
        eq_df["trade_date"] = pd.to_datetime(eq_df["timestamp"])
    else:
        return {}

    factors = factor_exposures[factor_exposures["symbol"] == symbol].copy()
    if factors.empty:
        return {}

    factors["trade_date"] = pd.to_datetime(factors["trade_date"])
    merged = eq_df.merge(factors, on="trade_date", how="inner")

    if len(merged) < 10:
        return {}

    available_factors = [f for f in BARRA_FACTORS if f in merged.columns]
    if not available_factors:
        return {}

    X = merged[available_factors].values
    y = merged["return"].values

    X_with_const = np.column_stack([np.ones(len(X)), X])
    try:
        betas, residuals, _, _ = np.linalg.lstsq(X_with_const, y, rcond=None)
    except np.linalg.LinAlgError:
        return {}

    alpha = betas[0]
    factor_betas = betas[1:]

    factor_means = merged[available_factors].mean().values
    factor_contributions = factor_betas * factor_means * 252

    total_return = (eq_df["equity"].iloc[-1] / eq_df["equity"].iloc[0] - 1)
    explained = float(np.sum(factor_contributions))
    residual_return = total_return - explained

    result = {
        "factors": {},
        "alpha_annualized": round(float(alpha * 252), 6),
        "total_return": round(float(total_return), 6),
        "explained_return": round(explained, 6),
        "residual_return": round(residual_return, 6),
    }

    for i, factor in enumerate(available_factors):
        result["factors"][factor] = {
            "beta": round(float(factor_betas[i]), 4),
            "contribution": round(float(factor_contributions[i]), 6),
            "contribution_pct": round(
                float(factor_contributions[i] / abs(total_return) * 100)
                if total_return != 0 else 0.0, 2
            ),
        }

    return result
