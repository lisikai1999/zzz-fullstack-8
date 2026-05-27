"""
Critical tests proving no look-ahead bias in the backtest engine.
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List

from app.core.event import MarketEvent, SignalEvent, Direction, OrderType
from app.core.data_handler import HistoricalDataHandler
from app.core.broker import SimulatedBroker
from app.core.portfolio import Portfolio
from app.core.engine import BacktestEngine
from app.core.strategy_base import StrategyBase
from app.core.commission import PercentageCommission, FixedBpsSlippage


def _make_bars(n: int = 50, base_price: float = 10.0) -> pd.DataFrame:
    """Generate synthetic OHLCV bars."""
    dates = [datetime(2023, 1, 1) + timedelta(days=i) for i in range(n)]
    np.random.seed(42)
    closes = base_price + np.cumsum(np.random.randn(n) * 0.5)
    closes = np.maximum(closes, 1.0)
    return pd.DataFrame({
        "trade_date": dates,
        "open": closes * (1 + np.random.uniform(-0.01, 0.01, n)),
        "high": closes * (1 + np.random.uniform(0.005, 0.03, n)),
        "low": closes * (1 - np.random.uniform(0.005, 0.03, n)),
        "close": closes,
        "volume": np.random.randint(100000, 1000000, n),
    })


class TestDataHandlerLookAhead:
    """Verify DataHandler never exposes future bars."""

    def test_latest_bars_never_exceeds_current_index(self):
        bars = _make_bars(100)
        handler = HistoricalDataHandler("TEST", bars)

        for i in range(100):
            handler.update_bars()
            latest = handler.latest_bars(200)
            assert len(latest) <= i + 1
            assert latest.iloc[-1]["trade_date"] == bars.iloc[i]["trade_date"]

    def test_latest_bars_n_capped(self):
        bars = _make_bars(10)
        handler = HistoricalDataHandler("TEST", bars)

        for _ in range(5):
            handler.update_bars()

        latest = handler.latest_bars(3)
        assert len(latest) == 3
        assert latest.iloc[-1]["trade_date"] == bars.iloc[4]["trade_date"]
        assert latest.iloc[0]["trade_date"] == bars.iloc[2]["trade_date"]

    def test_cannot_access_future_by_internal_index(self):
        bars = _make_bars(20)
        handler = HistoricalDataHandler("TEST", bars)
        handler.update_bars()
        handler.update_bars()

        latest = handler.latest_bars(100)
        assert len(latest) == 2


class TestBrokerFillTiming:
    """Verify market orders fill at NEXT bar's open, not current bar."""

    def test_market_order_fills_at_next_bar_open(self):
        bars = _make_bars(5)
        handler = HistoricalDataHandler("TEST", bars)
        broker = SimulatedBroker(
            commission=PercentageCommission(rate=0.0, min_commission=0.0),
            slippage=FixedBpsSlippage(bps=0.0),
        )

        event0 = handler.update_bars()
        from app.core.event import OrderEvent
        order = OrderEvent(
            symbol="TEST",
            timestamp=event0.timestamp,
            direction=Direction.BUY,
            order_type=OrderType.MARKET,
            quantity=100,
        )
        broker.submit_order(order, current_bar_index=0)

        fills_bar0 = broker.match_orders(event0, current_bar_index=0)
        assert len(fills_bar0) == 0, "Market order must NOT fill on submission bar"

        event1 = handler.update_bars()
        fills_bar1 = broker.match_orders(event1, current_bar_index=1)
        assert len(fills_bar1) == 1, "Market order must fill on next bar"
        assert fills_bar1[0].fill_price == event1.open, "Fill price must be next bar's open"

    def test_market_order_does_not_fill_same_bar(self):
        bars = _make_bars(3)
        handler = HistoricalDataHandler("TEST", bars)
        broker = SimulatedBroker(
            commission=PercentageCommission(rate=0.0, min_commission=0.0),
            slippage=FixedBpsSlippage(bps=0.0),
        )

        event0 = handler.update_bars()
        from app.core.event import OrderEvent
        order = OrderEvent(
            symbol="TEST",
            timestamp=event0.timestamp,
            direction=Direction.BUY,
            order_type=OrderType.MARKET,
            quantity=100,
        )
        broker.submit_order(order, current_bar_index=0)
        fills = broker.match_orders(event0, current_bar_index=0)
        assert len(fills) == 0

    def test_limit_order_fills_when_price_in_range(self):
        bars = pd.DataFrame({
            "trade_date": [datetime(2023, 1, i) for i in range(1, 5)],
            "open": [10.0, 10.0, 9.0, 10.0],
            "high": [11.0, 11.0, 10.5, 11.0],
            "low": [9.0, 9.0, 8.5, 9.5],
            "close": [10.5, 10.5, 9.5, 10.5],
            "volume": [100000] * 4,
        })
        handler = HistoricalDataHandler("TEST", bars)
        broker = SimulatedBroker(
            commission=PercentageCommission(rate=0.0, min_commission=0.0),
            slippage=FixedBpsSlippage(bps=0.0),
        )

        event0 = handler.update_bars()
        from app.core.event import OrderEvent
        order = OrderEvent(
            symbol="TEST",
            timestamp=event0.timestamp,
            direction=Direction.BUY,
            order_type=OrderType.LIMIT,
            quantity=100,
            limit_price=8.8,
        )
        broker.submit_order(order, current_bar_index=0)

        event1 = handler.update_bars()
        fills = broker.match_orders(event1, current_bar_index=1)
        assert len(fills) == 0, "Limit 8.8 shouldn't fill when low=9.0"

        event2 = handler.update_bars()
        fills = broker.match_orders(event2, current_bar_index=2)
        assert len(fills) == 1, "Limit 8.8 should fill when low=8.5"
        assert fills[0].fill_price <= 8.8

    def test_stop_order_triggers_correctly(self):
        bars = pd.DataFrame({
            "trade_date": [datetime(2023, 1, i) for i in range(1, 5)],
            "open": [10.0, 10.0, 10.0, 10.0],
            "high": [11.0, 10.5, 10.2, 11.0],
            "low": [9.5, 9.8, 9.0, 9.5],
            "close": [10.5, 10.0, 9.5, 10.0],
            "volume": [100000] * 4,
        })
        handler = HistoricalDataHandler("TEST", bars)
        broker = SimulatedBroker(
            commission=PercentageCommission(rate=0.0, min_commission=0.0),
            slippage=FixedBpsSlippage(bps=0.0),
        )

        event0 = handler.update_bars()
        from app.core.event import OrderEvent
        order = OrderEvent(
            symbol="TEST",
            timestamp=event0.timestamp,
            direction=Direction.SELL,
            order_type=OrderType.STOP,
            quantity=100,
            stop_price=9.2,
        )
        broker.submit_order(order, current_bar_index=0)

        event1 = handler.update_bars()
        fills = broker.match_orders(event1, current_bar_index=1)
        assert len(fills) == 0, "Stop at 9.2 shouldn't trigger when low=9.8"

        event2 = handler.update_bars()
        fills = broker.match_orders(event2, current_bar_index=2)
        assert len(fills) == 1, "Stop at 9.2 should trigger when low=9.0"


class TestEngineIntegration:
    """Full engine run with known strategy, verify against hand-calculated results."""

    def test_buy_and_hold_strategy(self):
        """A strategy that buys on bar 0 should fill at bar 1 open."""
        bars = pd.DataFrame({
            "trade_date": [datetime(2023, 1, i) for i in range(1, 11)],
            "open": [10.0, 10.5, 11.0, 10.8, 11.2, 11.5, 11.0, 11.8, 12.0, 12.5],
            "high": [11.0, 11.5, 11.5, 11.5, 12.0, 12.0, 11.5, 12.5, 12.5, 13.0],
            "low": [9.5, 10.0, 10.5, 10.5, 11.0, 11.0, 10.5, 11.5, 11.5, 12.0],
            "close": [10.5, 11.0, 10.8, 11.2, 11.5, 11.0, 11.8, 12.0, 12.5, 12.8],
            "volume": [100000] * 10,
        })

        class BuyOnceStrategy(StrategyBase):
            def on_start(self):
                self.bought = False

            def on_bar(self, event, data, portfolio):
                if not self.bought:
                    self.bought = True
                    return [SignalEvent(
                        symbol=event.symbol,
                        timestamp=event.timestamp,
                        direction=Direction.BUY,
                        strength=0.5,
                    )]
                return []

        handler = HistoricalDataHandler("TEST", bars)
        strategy = BuyOnceStrategy()
        portfolio = Portfolio(initial_capital=100000.0)
        broker = SimulatedBroker(
            commission=PercentageCommission(rate=0.0, min_commission=0.0),
            slippage=FixedBpsSlippage(bps=0.0),
        )

        engine = BacktestEngine(handler, strategy, portfolio, broker)
        result = engine.run()

        assert result.total_bars == 10
        assert len(result.trades) == 1
        assert result.trades[0]["price"] == 10.5, "Should fill at bar[1] open=10.5"
        assert result.final_equity > result.initial_capital

    def test_strategy_cannot_see_future(self):
        """Strategy that tries to peek ahead should only see current + past."""
        bars = _make_bars(20)
        max_bars_seen = []

        class PeekStrategy(StrategyBase):
            def on_bar(self, event, data, portfolio):
                visible = data.latest_bars(1000)
                max_bars_seen.append(len(visible))
                return []

        handler = HistoricalDataHandler("TEST", bars)
        strategy = PeekStrategy()
        portfolio = Portfolio(100000.0)
        broker = SimulatedBroker()

        engine = BacktestEngine(handler, strategy, portfolio, broker)
        engine.run()

        for i, count in enumerate(max_bars_seen):
            assert count == i + 1, f"At bar {i}, strategy saw {count} bars, expected {i+1}"

    def test_sma_crossover_correctness(self):
        """Verify SMA crossover signals are correct given known data."""
        np.random.seed(123)
        n = 30
        prices = np.concatenate([
            np.linspace(10, 8, 10),
            np.linspace(8, 14, 10),
            np.linspace(14, 12, 10),
        ])
        bars = pd.DataFrame({
            "trade_date": [datetime(2023, 1, 1) + timedelta(days=i) for i in range(n)],
            "open": prices,
            "high": prices * 1.01,
            "low": prices * 0.99,
            "close": prices,
            "volume": [100000] * n,
        })

        class SMAStrategy(StrategyBase):
            def on_bar(self, event, data, portfolio):
                lookback = data.latest_bars(10)
                if len(lookback) < 10:
                    return []
                fast = lookback["close"].iloc[-3:].mean()
                slow = lookback["close"].mean()
                pos = portfolio.positions.get(event.symbol)
                is_flat = pos is None or pos.is_flat
                if fast > slow and is_flat:
                    return [SignalEvent(event.symbol, event.timestamp, Direction.BUY, 0.9)]
                elif fast < slow and pos and pos.quantity > 0:
                    return [SignalEvent(event.symbol, event.timestamp, Direction.SELL, 1.0)]
                return []

        handler = HistoricalDataHandler("TEST", bars)
        strategy = SMAStrategy()
        portfolio = Portfolio(100000.0)
        broker = SimulatedBroker(
            commission=PercentageCommission(rate=0.0, min_commission=0.0),
            slippage=FixedBpsSlippage(bps=0.0),
        )

        engine = BacktestEngine(handler, strategy, portfolio, broker)
        result = engine.run()

        assert result.total_bars == 30
        assert len(result.trades) >= 2
        for trade in result.trades:
            trade_bar_idx = next(
                i for i, d in enumerate(bars["trade_date"])
                if d == trade["timestamp"]
            )
            assert trade_bar_idx >= 1, "Trade should fill at bar after signal"
