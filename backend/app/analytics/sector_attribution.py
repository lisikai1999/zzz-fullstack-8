from typing import List, Optional
import numpy as np
import pandas as pd


def sector_attribution(
    trades: List[dict],
    equity_curve: List[dict],
    industry_map: pd.DataFrame,
) -> dict:
    """
    Decompose PnL by Shenwan industry classification.

    industry_map: DataFrame with columns [symbol, industry_code, industry_name]
    Returns: dict of industry_name -> {pnl, contribution_pct, trade_count}
    """
    if not trades:
        return {}

    trade_df = pd.DataFrame(trades)
    if "symbol" not in trade_df.columns:
        return {}

    total_pnl = _total_pnl_from_equity(equity_curve)
    if total_pnl == 0:
        total_pnl = 1e-10

    merged = trade_df.merge(
        industry_map[["symbol", "industry_name"]].drop_duplicates("symbol"),
        on="symbol",
        how="left",
    )
    merged["industry_name"] = merged["industry_name"].fillna("未知")

    result = {}
    buy_prices = {}
    for _, row in merged.iterrows():
        industry = row["industry_name"]
        if industry not in result:
            result[industry] = {"pnl": 0.0, "trade_count": 0}

        result[industry]["trade_count"] += 1
        symbol = row["symbol"]
        direction = row["direction"]
        price = row["price"]
        qty = row["quantity"]

        if direction == "BUY":
            buy_prices[symbol] = price
        elif direction == "SELL" and symbol in buy_prices:
            pnl = (price - buy_prices[symbol]) * qty
            result[industry]["pnl"] += pnl
            del buy_prices[symbol]

    for industry in result:
        result[industry]["contribution_pct"] = round(
            result[industry]["pnl"] / abs(total_pnl) * 100, 2
        )
        result[industry]["pnl"] = round(result[industry]["pnl"], 2)

    return dict(sorted(result.items(), key=lambda x: abs(x[1]["pnl"]), reverse=True))


def _total_pnl_from_equity(equity_curve: List[dict]) -> float:
    if len(equity_curve) < 2:
        return 0.0
    return equity_curve[-1]["equity"] - equity_curve[0]["equity"]
