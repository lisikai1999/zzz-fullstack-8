from typing import List
import pandas as pd
import numpy as np


def check_data_quality(df: pd.DataFrame, symbol: str) -> List[dict]:
    """Run quality checks on OHLCV data. Returns list of issues found."""
    issues = []

    if df.empty:
        return [{"symbol": symbol, "issue_type": "empty", "description": "No data"}]

    dates = pd.to_datetime(df["trade_date"])
    date_diffs = dates.diff().dt.days

    gaps = date_diffs[date_diffs > 5]
    for idx in gaps.index:
        issues.append({
            "symbol": symbol,
            "trade_date": str(dates.iloc[idx]),
            "issue_type": "gap",
            "description": f"Gap of {int(date_diffs.iloc[idx])} days before {dates.iloc[idx].date()}",
        })

    daily_returns = df["close"].pct_change()
    spikes = daily_returns[daily_returns.abs() > 0.2]
    for idx in spikes.index:
        issues.append({
            "symbol": symbol,
            "trade_date": str(dates.iloc[idx]),
            "issue_type": "spike",
            "description": f"Return of {daily_returns.iloc[idx]:.2%} on {dates.iloc[idx].date()}",
        })

    invalid = df[(df["high"] < df["low"]) | (df["close"] < 0) | (df["volume"] < 0)]
    for idx in invalid.index:
        issues.append({
            "symbol": symbol,
            "trade_date": str(dates.iloc[idx]),
            "issue_type": "invalid",
            "description": f"Invalid OHLCV on {dates.iloc[idx].date()}",
        })

    if "adj_factor" in df.columns:
        adj_changes = df["adj_factor"].pct_change().abs()
        adj_breaks = adj_changes[adj_changes > 0.3]
        for idx in adj_breaks.index:
            issues.append({
                "symbol": symbol,
                "trade_date": str(dates.iloc[idx]),
                "issue_type": "adj_break",
                "description": f"Adj factor change of {adj_changes.iloc[idx]:.2%} on {dates.iloc[idx].date()}",
            })

    return issues
