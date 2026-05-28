from dataclasses import dataclass
import heapq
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
    Main event loop. Bar-by-bar, strict ordering (per symbol):
    1. Advance data -> MarketEvent
    2. Broker matches pending orders (filtered by symbol) against new bar
    3. Portfolio processes fills
    4. Strategy on_bar (sees only current + past for this symbol)
    5. Portfolio generates orders from signals
    6. Orders submitted to broker (market orders fill next bar of same symbol)

    Supports both single-symbol (one HistoricalDataHandler) and multi-symbol
    (List[HistoricalDataHandler]) backtests. When given a list, bars from all
    handlers are merged by timestamp via a k-way heap and dispatched one at a
    time; each symbol's handler tracks its own bar index independently.
    """

    def __init__(
        self,
        data_handler: Union[HistoricalDataHandler, List[HistoricalDataHandler]],
        strategy: StrategyBase,
        portfolio: Portfolio,
        broker: SimulatedBroker,
    ):
        # 归一化为列表；同时按 symbol 建索引，供 run() 中查找当前 bar 所属 handler。
        if isinstance(data_handler, list):
            self._handlers: List[HistoricalDataHandler] = list(data_handler)
        else:
            self._handlers = [data_handler]

        self._handler_by_symbol: dict[str, HistoricalDataHandler] = {
            h.symbol: h for h in self._handlers
        }
        # 向后兼容：暴露单个主 handler 供外部读取（例如单标的场景的策略代码）。
        self.data_handler: HistoricalDataHandler = self._handlers[0]
        self.strategy = strategy
        self.portfolio = portfolio
        self.broker = broker

    def run(self) -> BacktestResult:
        self.strategy.on_start()
        total_bars = 0

        if len(self._handlers) == 1:
            # 单标的快速路径：保持与原逻辑完全一致
            total_bars = self._run_single(self._handlers[0])
        else:
            total_bars = self._run_multi()

        self.strategy.on_end()

        return BacktestResult(
            equity_curve=self.portfolio.equity_curve,
            trades=self.portfolio.trades,
            initial_capital=self.portfolio.initial_capital,
            final_equity=self.portfolio.current_equity,
            total_bars=total_bars,
        )

    def _run_single(self, handler: HistoricalDataHandler) -> int:
        bar_index = 0
        while handler.continue_backtest:
            market_event = handler.update_bars()
            if market_event is None:
                break

            fills = self.broker.match_orders(market_event, bar_index)
            for fill in fills:
                self.portfolio.on_fill(fill)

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

            self.portfolio.update_market_value(market_event)
            bar_index += 1
        return bar_index

    def _run_multi(self) -> int:
        # K-way 归并：按 timestamp 升序逐 bar 派发，每个 symbol 的 handler
        # 独立推进其 current_index。优先队列元素：
        # (timestamp_iso, insertion_order, event, symbol, handler)
        heap: list[tuple] = []
        counter = 0

        def _advance_into_heap(h: HistoricalDataHandler):
            nonlocal counter
            ev = h.update_bars()
            if ev is not None:
                # 使用 isoformat 作为可比较的时间键（兼容 datetime / str 类型）
                key = ev.timestamp.isoformat() if hasattr(ev.timestamp, "isoformat") else str(ev.timestamp)
                heapq.heappush(heap, (key, counter, ev, h.symbol, h))
                counter += 1

        # 每个 handler 预取首根 bar
        for h in self._handlers:
            _advance_into_heap(h)

        total_bars = 0
        last_bar_index_by_symbol: dict[str, int] = {h.symbol: 0 for h in self._handlers}

        while heap:
            _key, _cnt, market_event, symbol, handler = heapq.heappop(heap)
            # 该 symbol 已经处理过的 bar 数，作为当前 broker 撮合用的 bar index
            bar_index = last_bar_index_by_symbol[symbol]

            fills = self.broker.match_orders(market_event, bar_index)
            for fill in fills:
                self.portfolio.on_fill(fill)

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

            self.portfolio.update_market_value(market_event)

            last_bar_index_by_symbol[symbol] = bar_index + 1
            total_bars += 1

            # 推进同一 handler 读取下一根 bar 回堆
            _advance_into_heap(handler)

        return total_bars
