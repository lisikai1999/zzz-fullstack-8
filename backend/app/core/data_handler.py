from typing import Optional

import pandas as pd

from app.core.event import MarketEvent


class HistoricalDataHandler:
    """Bar-by-bar data feeder. Strictly prevents access to future bars."""

    def __init__(self, symbol: str, bars_df: pd.DataFrame):
        self._symbol = symbol
        required = {"trade_date", "open", "high", "low", "close", "volume"}
        if not required.issubset(bars_df.columns):
            raise ValueError(f"bars_df must contain columns: {required}")
        self._all_bars = bars_df.sort_values("trade_date").reset_index(drop=True)
        self._current_index = -1
        self._continue_backtest = True

    def update_bars(self) -> Optional[MarketEvent]:
        self._current_index += 1
        if self._current_index >= len(self._all_bars):
            self._continue_backtest = False
            return None
        row = self._all_bars.iloc[self._current_index]
        return MarketEvent(
            symbol=self._symbol,
            timestamp=row["trade_date"],
            open=float(row["open"]),
            high=float(row["high"]),
            low=float(row["low"]),
            close=float(row["close"]),
            volume=int(row["volume"]),
            amount=float(row.get("amount", 0.0)),
        )

    def latest_bars(self, n: int = 1) -> pd.DataFrame:
        """Return up to N most recent bars, ending at current. Never returns future data."""
        if self._current_index < 0:
            return pd.DataFrame()
        start = max(0, self._current_index - n + 1)
        end = self._current_index + 1
        return self._all_bars.iloc[start:end].copy()

    @property
    def current_bar(self) -> Optional[pd.Series]:
        if self._current_index < 0 or self._current_index >= len(self._all_bars):
            return None
        return self._all_bars.iloc[self._current_index]

    @property
    def current_index(self) -> int:
        return self._current_index

    @property
    def continue_backtest(self) -> bool:
        return self._continue_backtest

    @property
    def symbol(self) -> str:
        return self._symbol

    def __len__(self) -> int:
        return len(self._all_bars)
