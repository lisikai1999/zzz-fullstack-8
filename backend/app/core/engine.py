from dataclasses import dataclass
from itertools import groupby
from typing import List, Union

from app.core.data_handler import HistoricalDataHandler
from app.core.broker import SimulatedBroker
from app.core.portfolio import Portfolio
from app.core.strategy_base import StrategyBase
from app.core.event import MarketEvent, OrderType


@dataclass
class BacktestResult:
    equity_curve: List[dict]
    trades: List[dict]
    initial_capital: float
    final_equity: float
    total_bars: int


def _peek_all_events(handler: HistoricalDataHandler, handler_idx: int):
    """Read all bars from the handler's DataFrame without advancing its cursor."""
    events = []
    df = handler._all_bars
    for i in range(len(df)):
        row = df.iloc[i]
        event = MarketEvent(
            symbol=handler.symbol,
            timestamp=row["trade_date"],
            open=float(row["open"]),
            high=float(row["high"]),
            low=float(row["low"]),
            close=float(row["close"]),
            volume=int(row["volume"]),
            amount=float(row.get("amount", 0.0)),
        )
        events.append((event.timestamp, handler_idx, i, event))
    return events


class BacktestEngine:
    """
    Main event loop. Bar-by-bar, strict ordering:
    1. Advance data -> MarketEvent
    2. Broker matches pending orders against new bar
    3. Portfolio processes fills
    4. Strategy on_bar (sees only current + past)
    5. Portfolio generates orders from signals
    6. Orders submitted to broker (market orders fill next bar)
    """

    def __init__(
        self,
        data_handler: Union[HistoricalDataHandler, List[HistoricalDataHandler]],
        strategy: StrategyBase,
        portfolio: Portfolio,
        broker: SimulatedBroker,
    ):
        if isinstance(data_handler, list):
            self._handlers = data_handler
        else:
            self._handlers = [data_handler]
        self.data_handler = self._handlers[0]
        self.strategy = strategy
        self.portfolio = portfolio
        self.broker = broker

    def run(self) -> BacktestResult:
        self.strategy.on_start()

        all_events = []
        for idx, handler in enumerate(self._handlers):
            all_events.extend(_peek_all_events(handler, idx))
        all_events.sort(key=lambda x: (x[0], x[1]))

        unique_timestamps = 0

        for timestamp, group_iter in groupby(all_events, key=lambda x: x[0]):
            group = list(group_iter)
            unique_timestamps += 1

            for _, handler_idx, bar_idx, event in group:
                handler = self._handlers[handler_idx]
                handler._current_index = bar_idx

            for _, handler_idx, bar_idx, event in group:
                fills = self.broker.match_orders(event, bar_idx)
                for fill in fills:
                    self.portfolio.on_fill(fill)

            for _, handler_idx, bar_idx, event in group:
                snapshot = self.portfolio.snapshot()
                signals = self.strategy.on_bar(
                    event, self._handlers[handler_idx], snapshot,
                )
                for signal in signals:
                    order = self.portfolio.generate_order(
                        signal,
                        order_type=OrderType.MARKET,
                        current_price=event.close,
                    )
                    if order:
                        self.broker.submit_order(order, bar_idx)

            for _, handler_idx, bar_idx, event in group:
                self.portfolio.record_price(event)
            self.portfolio.snapshot_equity(timestamp)

        self.strategy.on_end()

        return BacktestResult(
            equity_curve=self.portfolio.equity_curve,
            trades=self.portfolio.trades,
            initial_capital=self.portfolio.initial_capital,
            final_equity=self.portfolio.current_equity,
            total_bars=unique_timestamps,
        )
