from dataclasses import dataclass
from typing import List, Optional, Union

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


class BacktestEngine:
    """
    Main event loop. Bar-by-bar, strict ordering:
    1. Advance data -> MarketEvent
    2. Broker matches pending orders against new bar
    3. Portfolio processes fills
    4. Strategy on_bar (sees only current + past)
    5. Portfolio generates orders from signals
    6. Orders submitted to broker (market orders fill next bar)

    Accepts either a single HistoricalDataHandler or a list of handlers
    for multi-symbol backtests.  When given a list, bars from all handlers
    are merged in timestamp order so each symbol is mark-to-marketed as
    its own bar arrives.
    """

    def __init__(
        self,
        data_handler: Union[HistoricalDataHandler, List[HistoricalDataHandler]],
        strategy: StrategyBase,
        portfolio: Portfolio,
        broker: SimulatedBroker,
    ):
        if isinstance(data_handler, (list, tuple)):
            self._handlers: List[HistoricalDataHandler] = list(data_handler)
        else:
            self._handlers = [data_handler]
        self.data_handler = self._handlers[0]
        self.strategy = strategy
        self.portfolio = portfolio
        self.broker = broker

    # ------------------------------------------------------------------
    # Multi-symbol helpers
    # ------------------------------------------------------------------

    def _prefetch(self) -> dict:
        """Pre-fetch one event per handler. Returns {handler_id: (handler, event)}."""
        buf: dict = {}
        for h in self._handlers:
            evt = h.update_bars() if h.continue_backtest else None
            if evt is not None:
                buf[id(h)] = (h, evt)
        return buf

    @staticmethod
    def _pick_earliest(buf: dict):
        """Return (handler, event) with the earliest timestamp, or None."""
        best = None
        for key, (h, evt) in buf.items():
            if best is None or evt.timestamp < best[1].timestamp:
                best = (h, evt)
        return best

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------

    def run(self) -> BacktestResult:
        self.strategy.on_start()

        buf = self._prefetch()
        bar_index = 0

        while buf:
            handler, market_event = self._pick_earliest(buf)
            del buf[id(handler)]

            # 2. Broker matches pending orders against the new bar
            fills = self.broker.match_orders(market_event, bar_index)

            # 3. Portfolio processes fills
            for fill in fills:
                self.portfolio.on_fill(fill)

            # 4. Strategy on_bar — receives the handler that produced this
            #    event so that latest_bars() returns bars for the correct
            #    symbol in multi-symbol runs.
            snapshot = self.portfolio.snapshot()
            signals = self.strategy.on_bar(market_event, handler, snapshot)

            # 5. Portfolio generates orders from signals
            for signal in signals:
                order = self.portfolio.generate_order(
                    signal,
                    order_type=OrderType.MARKET,
                    current_price=market_event.close,
                )
                if order:
                    self.broker.submit_order(order, bar_index)

            # 6. Mark-to-market
            self.portfolio.update_market_value(market_event)
            bar_index += 1

            # Advance this handler AFTER processing so that the strategy
            # and portfolio see a consistent view (handler._current_index
            # still points at the bar we just processed).
            if handler.continue_backtest:
                evt = handler.update_bars()
                if evt is not None:
                    buf[id(handler)] = (handler, evt)

        self.strategy.on_end()

        return BacktestResult(
            equity_curve=self.portfolio.equity_curve,
            trades=self.portfolio.trades,
            initial_capital=self.portfolio.initial_capital,
            final_equity=self.portfolio.current_equity,
            total_bars=bar_index,
        )
