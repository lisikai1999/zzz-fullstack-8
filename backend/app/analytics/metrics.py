from typing import List
import numpy as np
import pandas as pd


def compute_metrics(equity_curve: List[dict], trades: List[dict], risk_free_rate: float = 0.03) -> dict:
    if not equity_curve:
        return {}

    df = pd.DataFrame(equity_curve)
    equities = df["equity"].values
    returns = np.diff(equities) / equities[:-1]

    if len(returns) == 0:
        return {}

    trading_days = 252
    rf_daily = risk_free_rate / trading_days

    excess_returns = returns - rf_daily
    mean_excess = np.mean(excess_returns)
    std_returns = np.std(returns, ddof=1)

    sharpe = (mean_excess / std_returns * np.sqrt(trading_days)) if std_returns > 0 else 0.0

    downside = returns[returns < 0]
    downside_std = np.std(downside, ddof=1) if len(downside) > 1 else 1e-10
    sortino = mean_excess / downside_std * np.sqrt(trading_days) if downside_std > 0 else 0.0

    running_max = np.maximum.accumulate(equities)
    drawdowns = (equities - running_max) / running_max
    max_drawdown = float(np.min(drawdowns))
    max_dd_abs = abs(max_drawdown) if max_drawdown != 0 else 1e-10

    annual_return = (equities[-1] / equities[0]) ** (trading_days / len(returns)) - 1
    calmar = annual_return / max_dd_abs

    total_return = (equities[-1] - equities[0]) / equities[0]

    if trades:
        trade_df = pd.DataFrame(trades)
        if "direction" in trade_df.columns and "price" in trade_df.columns:
            win_trades, loss_trades = _compute_round_trips(trades)
            total_trades = len(win_trades) + len(loss_trades)
            win_rate = len(win_trades) / total_trades if total_trades > 0 else 0.0
            gross_profit = sum(win_trades) if win_trades else 0.0
            gross_loss = abs(sum(loss_trades)) if loss_trades else 1e-10
            profit_factor = gross_profit / gross_loss if gross_loss > 0 else float("inf")
        else:
            win_rate = 0.0
            profit_factor = 0.0
            total_trades = len(trades)
    else:
        win_rate = 0.0
        profit_factor = 0.0
        total_trades = 0

    dd_start = None
    max_dd_duration = 0
    for i in range(len(equities)):
        if equities[i] >= running_max[i]:
            if dd_start is not None:
                max_dd_duration = max(max_dd_duration, i - dd_start)
                dd_start = None
        elif dd_start is None:
            dd_start = i
    if dd_start is not None:
        max_dd_duration = max(max_dd_duration, len(equities) - dd_start)

    return {
        "total_return": round(total_return, 6),
        "annual_return": round(annual_return, 6),
        "sharpe_ratio": round(sharpe, 4),
        "sortino_ratio": round(sortino, 4),
        "calmar_ratio": round(calmar, 4),
        "max_drawdown": round(max_drawdown, 6),
        "max_drawdown_duration": max_dd_duration,
        "win_rate": round(win_rate, 4),
        "profit_factor": round(profit_factor, 4),
        "total_trades": total_trades,
        "volatility": round(std_returns * np.sqrt(trading_days), 6),
        "skewness": round(float(pd.Series(returns).skew()), 4),
        "kurtosis": round(float(pd.Series(returns).kurtosis()), 4),
    }


def _compute_round_trips(trades: List[dict]) -> tuple:
    win_pnls = []
    loss_pnls = []
    position = 0
    entry_cost = 0.0

    for t in trades:
        qty = t["quantity"]
        price = t["price"]
        if t["direction"] == "BUY":
            if position >= 0:
                entry_cost += price * qty
                position += qty
            else:
                close_qty = min(qty, abs(position))
                pnl = close_qty * (entry_cost / abs(position) - price) if position != 0 else 0
                if pnl >= 0:
                    win_pnls.append(pnl)
                else:
                    loss_pnls.append(pnl)
                position += qty
                if position > 0:
                    entry_cost = price * position
        else:
            if position <= 0:
                entry_cost += price * qty
                position -= qty
            else:
                close_qty = min(qty, position)
                avg_entry = entry_cost / position if position != 0 else 0
                pnl = close_qty * (price - avg_entry)
                if pnl >= 0:
                    win_pnls.append(pnl)
                else:
                    loss_pnls.append(pnl)
                position -= qty
                if position < 0:
                    entry_cost = price * abs(position)

    return win_pnls, loss_pnls
