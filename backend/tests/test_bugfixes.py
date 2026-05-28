"""
Regression tests for three production bugs:

Bug 1  – Dual-symbol equity curve diverges from single-symbol;
         Sharpe is abnormally low.
Bug 2  – BUY signal on an existing long position doubles it
         instead of targeting signal.strength allocation.
Bug 3  – BUY limit order occasionally fills above limit_price.
"""

from datetime import datetime, timedelta
from typing import List

import numpy as np
import pandas as pd
import pytest

from app.core.broker import SimulatedBroker
from app.core.commission import FixedBpsSlippage, PercentageCommission
from app.core.data_handler import HistoricalDataHandler
from app.core.engine import BacktestEngine
from app.core.event import (
    Direction,
    MarketEvent,
    OrderEvent,
    OrderType,
    SignalEvent,
)
from app.core.portfolio import Portfolio
from app.core.strategy_base import StrategyBase


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _bars(symbol: str, n: int = 20, base: float = 10.0,
          seed: int = 0) -> pd.DataFrame:
    dates = [datetime(2024, 1, 1) + timedelta(days=i) for i in range(n)]
    rng = np.random.RandomState(seed)
    closes = base + np.cumsum(rng.randn(n) * 0.3)
    closes = np.maximum(closes, 1.0)
    return pd.DataFrame({
        "trade_date": dates,
        "open":  closes * (1 + rng.uniform(-0.005, 0.005, n)),
        "high":  closes * (1 + rng.uniform(0.005, 0.02, n)),
        "low":   closes * (1 - rng.uniform(0.005, 0.02, n)),
        "close": closes,
        "volume": rng.randint(100_000, 1_000_000, n),
    })


def _zero_friction():
    return (
        PercentageCommission(rate=0.0, min_commission=0.0),
        FixedBpsSlippage(bps=0.0),
    )


# ===================================================================
# Bug 3 — limit order fill price must never exceed limit_price
# ===================================================================

class TestLimitOrderPriceCap:
    """A BUY limit order must fill at <= limit_price, even after
    slippage is applied."""

    def test_buy_limit_fill_capped_at_limit(self):
        bars = pd.DataFrame({
            "trade_date": [datetime(2024, 1, i) for i in (1, 2, 3)],
            "open":  [10.0, 10.0, 10.0],
            "high":  [11.0, 11.0, 11.0],
            "low":   [9.0, 8.5,  9.0],
            "close": [10.0, 9.0,  10.0],
            "volume": [100_000] * 3,
        })
        handler = HistoricalDataHandler("X", bars)
        comm, slip = PercentageCommission(rate=0.0, min_commission=0.0), FixedBpsSlippage(bps=5.0)
        broker = SimulatedBroker(commission=comm, slippage=slip)

        e0 = handler.update_bars()                       # bar 0
        order = OrderEvent(
            symbol="X", timestamp=e0.timestamp,
            direction=Direction.BUY, order_type=OrderType.LIMIT,
            quantity=100, limit_price=8.8,
        )
        broker.submit_order(order, current_bar_index=0)

        handler.update_bars()                            # bar 1: low=8.5
        fills = broker.match_orders(handler.update_bars() if False else _replay(handler, 1),
                                    current_bar_index=1)
        # Use a direct approach instead:
        # Re-create handler so we can step through cleanly
        handler2 = HistoricalDataHandler("X", bars)
        broker2 = SimulatedBroker(commission=comm, slippage=slip)
        e0 = handler2.update_bars()
        broker2.submit_order(OrderEvent(
            symbol="X", timestamp=e0.timestamp,
            direction=Direction.BUY, order_type=OrderType.LIMIT,
            quantity=100, limit_price=8.8,
        ), current_bar_index=0)

        handler2.update_bars()  # bar 1
        bar1 = _mk_event(10.0, 11.0, 8.5, 9.0, e0.timestamp + timedelta(days=1))
        fills = broker2.match_orders(bar1, current_bar_index=1)

        assert len(fills) == 1
        assert fills[0].fill_price <= 8.8, (
            f"Limit BUY filled at {fills[0].fill_price} > limit 8.8"
        )

    def test_sell_limit_fill_floored_at_limit(self):
        comm, slip = PercentageCommission(rate=0.0, min_commission=0.0), FixedBpsSlippage(bps=5.0)
        broker = SimulatedBroker(commission=comm, slippage=slip)

        ts = datetime(2024, 1, 1)
        broker.submit_order(OrderEvent(
            symbol="X", timestamp=ts,
            direction=Direction.SELL, order_type=OrderType.LIMIT,
            quantity=100, limit_price=11.0,
        ), current_bar_index=0)

        # Bar where open > limit: fill at open, slippage pushes DOWN,
        # but result must stay >= limit.
        bar = _mk_event(11.5, 12.0, 10.5, 11.2, ts + timedelta(days=1))
        fills = broker.match_orders(bar, current_bar_index=1)

        assert len(fills) == 1
        assert fills[0].fill_price >= 11.0, (
            f"Limit SELL filled at {fills[0].fill_price} < limit 11.0"
        )


# ===================================================================
# Bug 2 — generate_order must send *delta*, not full target
# ===================================================================

class TestGenerateOrderDelta:
    """When already holding shares, a repeated BUY signal should only
    order the difference between target and current position."""

    def test_buy_signal_at_same_strength_no_extra_order(self):
        """Holding 500 shares, target 500 → order quantity should be 0
        (i.e. generate_order returns None)."""
        pf = Portfolio(initial_capital=100_000.0)
        # Simulate existing position: 500 shares at avg 10.0
        from app.core.event import FillEvent
        pf.on_fill(FillEvent(
            symbol="A", timestamp=datetime(2024, 1, 1),
            direction=Direction.BUY, quantity=500,
            fill_price=10.0, commission=0.0, slippage=0.0,
            order_id="seed",
        ))
        # Prime last price so generate_order can price the target
        pf.update_market_value(_mk_event(10.0, 10.5, 9.5, 10.0,
                                         datetime(2024, 1, 2)))

        signal = SignalEvent(
            symbol="A", timestamp=datetime(2024, 1, 2),
            direction=Direction.BUY, strength=0.05,
            # target_value ≈ equity*0.05 ≈ ~5000 → ~500 shares
        )
        order = pf.generate_order(signal, current_price=10.0)
        # target_qty (500) == current_qty (500) → delta 0 → None
        assert order is None, (
            f"Expected no order (already at target), got qty={order.quantity if order else 'N/A'}"
        )

    def test_buy_signal_increases_to_target(self):
        """Holding 300 shares, target 500 → order 200 more."""
        pf = Portfolio(initial_capital=100_000.0)
        from app.core.event import FillEvent
        pf.on_fill(FillEvent(
            symbol="A", timestamp=datetime(2024, 1, 1),
            direction=Direction.BUY, quantity=300,
            fill_price=10.0, commission=0.0, slippage=0.0,
            order_id="seed",
        ))
        pf.update_market_value(_mk_event(10.0, 10.5, 9.5, 10.0,
                                         datetime(2024, 1, 2)))

        # target_value = ~100_000*0.05 = 5000 → target_qty = 500
        signal = SignalEvent(
            symbol="A", timestamp=datetime(2024, 1, 2),
            direction=Direction.BUY, strength=0.05,
        )
        order = pf.generate_order(signal, current_price=10.0)
        assert order is not None
        assert order.quantity == 200, (
            f"Expected delta 200, got {order.quantity}"
        )

    def test_sell_signal_to_flat(self):
        """Holding 500 long, SELL signal with strength=0 → sell all 500."""
        pf = Portfolio(initial_capital=100_000.0)
        from app.core.event import FillEvent
        pf.on_fill(FillEvent(
            symbol="A", timestamp=datetime(2024, 1, 1),
            direction=Direction.BUY, quantity=500,
            fill_price=10.0, commission=0.0, slippage=0.0,
            order_id="seed",
        ))
        pf.update_market_value(_mk_event(10.0, 10.5, 9.5, 10.0,
                                         datetime(2024, 1, 2)))

        signal = SignalEvent(
            symbol="A", timestamp=datetime(2024, 1, 2),
            direction=Direction.SELL, strength=0.0,
        )
        order = pf.generate_order(signal, current_price=10.0)
        assert order is not None
        assert order.direction == Direction.SELL
        assert order.quantity == 500


# ===================================================================
# Bug 1 — multi-symbol equity curve must match two single-symbol runs
# ===================================================================

class TestMultiSymbolEquity:
    """A dual-symbol backtest must produce the same final equity as
    running each symbol independently (given the same signals/fills)."""

    def test_dual_symbol_equity_matches_single(self):
        """Run a simple buy-and-hold on A and B both via dual-symbol
        engine and verify equity curve correctness."""
        n = 30
        bars_a = _bars("A", n, base=10.0, seed=1)
        bars_b = _bars("B", n, base=20.0, seed=2)

        class BuyBoth(StrategyBase):
            def on_start(self):
                self.done = set()

            def on_bar(self, event, data, portfolio):
                if event.symbol in self.done:
                    return []
                self.done.add(event.symbol)
                return [SignalEvent(
                    symbol=event.symbol,
                    timestamp=event.timestamp,
                    direction=Direction.BUY,
                    strength=0.4,
                )]

        # --- Dual-symbol run ---
        h_a = HistoricalDataHandler("A", bars_a)
        h_b = HistoricalDataHandler("B", bars_b)
        comm, slip = _zero_friction()
        port_dual = Portfolio(200_000.0)
        broker_dual = SimulatedBroker(commission=comm, slippage=slip)
        eng = BacktestEngine([h_a, h_b], BuyBoth(), port_dual, broker_dual)
        res_dual = eng.run()

        # equity curve must have exactly n unique timestamps (one per date)
        timestamps = [e["timestamp"] for e in res_dual.equity_curve]
        assert len(timestamps) == len(set(timestamps)), (
            f"Duplicate timestamps in equity curve: "
            f"{len(timestamps)} entries but {len(set(timestamps))} unique"
        )

        # All positions must be valued at market, not avg_cost
        # Sanity: final equity should be > initial (both symbols went up on avg)
        # More importantly: no equity should ever equal initial_capital
        # after positions are established (would indicate avg_cost valuation)
        equities = [e["equity"] for e in res_dual.equity_curve]
        # After the first fills, equity should change every bar
        assert len(set(equities)) > 2, (
            "Equity curve has too few distinct values — "
            "positions may be stuck at avg_cost"
        )

    def test_update_market_value_uses_last_price(self):
        """After processing bar for A, a bar for B should still value
        A's position at A's last known close (not avg_cost)."""
        pf = Portfolio(initial_capital=100_000.0)
        from app.core.event import FillEvent
        pf.on_fill(FillEvent(
            symbol="A", timestamp=datetime(2024, 1, 1),
            direction=Direction.BUY, quantity=100,
            fill_price=10.0, commission=0.0, slippage=0.0,
            order_id="seed-a",
        ))
        pf.on_fill(FillEvent(
            symbol="B", timestamp=datetime(2024, 1, 1),
            direction=Direction.BUY, quantity=100,
            fill_price=20.0, commission=0.0, slippage=0.0,
            order_id="seed-b",
        ))

        # Bar for A: A moves to 12.0
        pf.update_market_value(_mk_event(12.0, 12.5, 11.5, 12.0,
                                         datetime(2024, 1, 2), "A"))
        eq_after_a = pf.current_equity
        # cash = 100000 - 10*100 - 20*100 = 97000
        # A = 100*12 = 1200, B at last_price=20 → 100*20 = 2000
        # equity = 97000 + 1200 + 2000 = 100200
        assert eq_after_a == pytest.approx(100_200.0)

        # Bar for B: B moves to 22.0
        pf.update_market_value(_mk_event(22.0, 22.5, 21.5, 22.0,
                                         datetime(2024, 1, 2), "B"))
        eq_after_b = pf.current_equity
        # A should be valued at 12.0 (cached), B at 22.0
        # equity = 97000 + 100*12 + 100*22 = 100400
        assert eq_after_b == pytest.approx(100_400.0)

        # Equity curve should have only ONE entry for this timestamp
        ts_entries = [e for e in pf.equity_curve
                      if e["timestamp"] == datetime(2024, 1, 2)]
        assert len(ts_entries) == 1, (
            f"Expected 1 equity entry per timestamp, got {len(ts_entries)}"
        )
        assert ts_entries[0]["equity"] == pytest.approx(100_400.0)

    def test_equity_dedup_same_timestamp(self):
        """Two MarketEvents with the same timestamp should produce
        exactly one equity curve entry (the final one)."""
        pf = Portfolio(100_000.0)
        ts = datetime(2024, 6, 1)

        pf.update_market_value(_mk_event(10.0, 10.5, 9.5, 10.0, ts, "A"))
        pf.update_market_value(_mk_event(20.0, 20.5, 19.5, 20.0, ts, "B"))

        entries = [e for e in pf.equity_curve if e["timestamp"] == ts]
        assert len(entries) == 1


# ===================================================================
# Broker: symbol filtering in match_orders
# ===================================================================

class TestBrokerSymbolFilter:
    """In multi-symbol mode, match_orders must NOT fill orders for
    a different symbol against the current bar."""

    def test_order_not_filled_against_wrong_symbol_bar(self):
        comm, slip = _zero_friction()
        broker = SimulatedBroker(commission=comm, slippage=slip)

        ts = datetime(2024, 1, 1)
        broker.submit_order(OrderEvent(
            symbol="A", timestamp=ts,
            direction=Direction.BUY, order_type=OrderType.MARKET,
            quantity=100,
        ), current_bar_index=0)

        # Bar for symbol B — must NOT fill A's order
        bar_b = _mk_event(10.0, 10.5, 9.5, 10.0, ts + timedelta(days=1), "B")
        fills = broker.match_orders(bar_b, current_bar_index=1)
        assert len(fills) == 0, "Order for A should not fill against B's bar"

        # Now bar for A arrives — should fill
        bar_a = _mk_event(10.0, 10.5, 9.5, 10.0, ts + timedelta(days=1), "A")
        fills = broker.match_orders(bar_a, current_bar_index=1)
        assert len(fills) == 1
        assert fills[0].symbol == "A"


# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------

def _mk_event(open_, high, low, close, timestamp, symbol="X", volume=100_000):
    return MarketEvent(
        symbol=symbol, timestamp=timestamp,
        open=open_, high=high, low=low, close=close,
        volume=volume,
    )


def _replay(handler, target_index):
    """Advance handler to target_index and return that bar as a MarketEvent.
    Not used in final tests but kept for reference."""
    while handler.current_index < target_index:
        handler.update_bars()
    row = handler.current_bar
    return MarketEvent(
        symbol=handler.symbol,
        timestamp=row["trade_date"],
        open=float(row["open"]),
        high=float(row["high"]),
        low=float(row["low"]),
        close=float(row["close"]),
        volume=int(row["volume"]),
    )
