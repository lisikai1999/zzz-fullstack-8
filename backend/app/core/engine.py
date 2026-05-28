from dataclasses import dataclass
from typing import List, Optional, Union

from app.core.data_handler import HistoricalDataHandler
from app.core.broker import SimulatedBroker
from app.core.portfolio import Portfolio
from app.core.strategy_base import StrategyBase
from app.core.event import OrderType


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

    Per time step (one bar from every data handler):
    1. Advance all data handlers -> MarketEvents
    2. Broker matches pending orders against each new bar (symbol-matched)
    3. Portfolio processes all fills
    4. For each symbol's bar: strategy.on_bar -> signals -> orders
    5. Portfolio updates market value for all symbols
    6. bar_index increments once per time step (anti-look-ahead)
    """

    def __init__(
        self,
        data_handler: Union[
            HistoricalDataHandler,
            List[HistoricalDataHandler],
            dict[str, HistoricalDataHandler],
        ],
        strategy: StrategyBase,
        portfolio: Portfolio,
        broker: SimulatedBroker,
    ):
        if isinstance(data_handler, dict):
            self._handlers: dict[str, HistoricalDataHandler] = data_handler
        elif isinstance(data_handler, list):
            self._handlers = {h.symbol: h for h in data_handler}
        else:
            self._handlers = {data_handler.symbol: data_handler}

        self.strategy = strategy
        self.portfolio = portfolio
        self.broker = broker

    @property
    def data_handler(self) -> HistoricalDataHandler:
        return next(iter(self._handlers.values()))

    @property
    def data_handlers(self) -> dict[str, HistoricalDataHandler]:
        return self._handlers

    def run(self) -> BacktestResult:
        self.strategy.on_start()
        bar_index = 0
        symbols = list(self._handlers.keys())

        while any(h.continue_backtest for h in self._handlers.values()):
            step_events: list[tuple] = []

            for symbol in symbols:
                handler = self._handlers[symbol]
                if not handler.continue_backtest:
                    continue
                market_event = handler.update_bars()
                if market_event is None:
                    continue
                step_events.append((market_event, handler))

            if not step_events:
                break

            # Phase 1: match pending orders and process fills for all symbols
            for market_event, _handler in step_events:
                fills = self.broker.match_orders(market_event, bar_index)
                for fill in fills:
                    self.portfolio.on_fill(fill)

            # Phase 2: strategy generates signals -> orders for each symbol
            for market_event, handler in step_events:
                snapshot = self.portfolio.snapshot()
                signals = self.strategy.on_bar(market_event, handler, snapshot)
                for signal in signals:
                    order = self.portfolio.generate_order(
                        signal,
                        order_type=OrderType.MARKET,
                        current_price=market_event.close,
                    )
                    if order:
                        self.broker.submit_order(order, bar_index)

            # Phase 3: update market value for all symbols
            for market_event, _handler in step_events:
                self.portfolio.update_market_value(market_event)

            bar_index += 1

        self.strategy.on_end()

        return BacktestResult(
            equity_curve=self.portfolio.equity_curve,
            trades=self.portfolio.trades,
            initial_capital=self.portfolio.initial_capital,
            final_equity=self.portfolio.current_equity,
            total_bars=bar_index,
        )
