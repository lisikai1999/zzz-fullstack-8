from dataclasses import dataclass
from typing import List, Optional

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
    1. Advance data -> MarketEvent
    2. Broker matches pending orders against new bar
    3. Portfolio processes fills
    4. Strategy on_bar (sees only current + past)
    5. Portfolio generates orders from signals
    6. Orders submitted to broker (market orders fill next bar)
    """

    def __init__(
        self,
        data_handler: HistoricalDataHandler,
        strategy: StrategyBase,
        portfolio: Portfolio,
        broker: SimulatedBroker,
    ):
        self.data_handler = data_handler
        self.strategy = strategy
        self.portfolio = portfolio
        self.broker = broker

    def run(self) -> BacktestResult:
        self.strategy.on_start()
        bar_index = 0

        while self.data_handler.continue_backtest:
            market_event = self.data_handler.update_bars()
            if market_event is None:
                break

            fills = self.broker.match_orders(market_event, bar_index)

            for fill in fills:
                self.portfolio.on_fill(fill)

            snapshot = self.portfolio.snapshot()
            signals = self.strategy.on_bar(market_event, self.data_handler, snapshot)

            for signal in signals:
                order = self.portfolio.generate_order(
                    signal,
                    order_type=OrderType.MARKET,
                    current_price=market_event.close,
                )
                if order:
                    self.broker.submit_order(order, bar_index)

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
