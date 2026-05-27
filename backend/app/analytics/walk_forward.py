from dataclasses import dataclass
from datetime import date, timedelta
from typing import List, Optional

import pandas as pd

from app.core.data_handler import HistoricalDataHandler
from app.core.broker import SimulatedBroker
from app.core.portfolio import Portfolio
from app.core.engine import BacktestEngine
from app.core.strategy_base import StrategyBase
from app.core.commission import PercentageCommission, FixedBpsSlippage
from app.analytics.metrics import compute_metrics


@dataclass
class WFASegment:
    is_start: date
    is_end: date
    oos_start: date
    oos_end: date
    is_metrics: dict
    oos_metrics: dict


@dataclass
class WFAResult:
    segments: List[WFASegment]
    avg_is_sharpe: float
    avg_oos_sharpe: float
    degradation_ratio: float
    is_overfit: bool


def walk_forward_analysis(
    bars_df: pd.DataFrame,
    symbol: str,
    strategy_factory: callable,
    is_window_days: int = 252,
    oos_window_days: int = 63,
    step_days: int = 63,
    anchored: bool = False,
    initial_capital: float = 1_000_000.0,
    commission_rate: float = 0.0003,
    slippage_bps: float = 1.0,
) -> WFAResult:
    """
    Walk-Forward Analysis: rolling IS/OOS windows.

    anchored=False: rolling window (IS slides forward)
    anchored=True: IS always starts from the beginning, grows over time
    """
    bars_df = bars_df.sort_values("trade_date").reset_index(drop=True)
    dates = pd.to_datetime(bars_df["trade_date"])
    start_date = dates.iloc[0]
    end_date = dates.iloc[-1]

    segments = []
    current_is_start = start_date

    while True:
        is_end = current_is_start + timedelta(days=is_window_days)
        oos_start = is_end + timedelta(days=1)
        oos_end = oos_start + timedelta(days=oos_window_days)

        if oos_end > end_date:
            break

        is_bars = bars_df[(dates >= current_is_start) & (dates <= is_end)]
        oos_bars = bars_df[(dates >= oos_start) & (dates <= oos_end)]

        if len(is_bars) < 20 or len(oos_bars) < 5:
            break

        is_metrics = _run_segment(
            is_bars, symbol, strategy_factory, initial_capital,
            commission_rate, slippage_bps,
        )
        oos_metrics = _run_segment(
            oos_bars, symbol, strategy_factory, initial_capital,
            commission_rate, slippage_bps,
        )

        segments.append(WFASegment(
            is_start=current_is_start.date() if hasattr(current_is_start, 'date') else current_is_start,
            is_end=is_end.date() if hasattr(is_end, 'date') else is_end,
            oos_start=oos_start.date() if hasattr(oos_start, 'date') else oos_start,
            oos_end=oos_end.date() if hasattr(oos_end, 'date') else oos_end,
            is_metrics=is_metrics,
            oos_metrics=oos_metrics,
        ))

        if anchored:
            current_is_start = start_date
        else:
            current_is_start = current_is_start + timedelta(days=step_days)

        if not anchored:
            pass
        else:
            is_window_days += step_days

    if not segments:
        return WFAResult(
            segments=[], avg_is_sharpe=0.0, avg_oos_sharpe=0.0,
            degradation_ratio=0.0, is_overfit=False,
        )

    is_sharpes = [s.is_metrics.get("sharpe_ratio", 0) for s in segments]
    oos_sharpes = [s.oos_metrics.get("sharpe_ratio", 0) for s in segments]

    avg_is = sum(is_sharpes) / len(is_sharpes)
    avg_oos = sum(oos_sharpes) / len(oos_sharpes)
    degradation = avg_oos / avg_is if avg_is != 0 else 0.0

    return WFAResult(
        segments=segments,
        avg_is_sharpe=round(avg_is, 4),
        avg_oos_sharpe=round(avg_oos, 4),
        degradation_ratio=round(degradation, 4),
        is_overfit=degradation < 0.5,
    )


def _run_segment(
    bars: pd.DataFrame,
    symbol: str,
    strategy_factory: callable,
    initial_capital: float,
    commission_rate: float,
    slippage_bps: float,
) -> dict:
    handler = HistoricalDataHandler(symbol, bars.reset_index(drop=True))
    strategy = strategy_factory()
    portfolio = Portfolio(initial_capital)
    broker = SimulatedBroker(
        commission=PercentageCommission(rate=commission_rate),
        slippage=FixedBpsSlippage(bps=slippage_bps),
    )
    engine = BacktestEngine(handler, strategy, portfolio, broker)
    result = engine.run()
    return compute_metrics(result.equity_curve, result.trades)
