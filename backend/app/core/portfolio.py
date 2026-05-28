from dataclasses import dataclass, field
from typing import List, Optional

from app.core.event import (
    MarketEvent, SignalEvent, OrderEvent, FillEvent,
    Direction, OrderType,
)


@dataclass
class Position:
    symbol: str
    quantity: int = 0
    avg_cost: float = 0.0
    realized_pnl: float = 0.0

    @property
    def is_long(self) -> bool:
        return self.quantity > 0

    @property
    def is_short(self) -> bool:
        return self.quantity < 0

    @property
    def is_flat(self) -> bool:
        return self.quantity == 0

    def market_value(self, price: float) -> float:
        return self.quantity * price

    def unrealized_pnl(self, price: float) -> float:
        if self.quantity == 0:
            return 0.0
        return self.quantity * (price - self.avg_cost)


@dataclass(frozen=True)
class PortfolioSnapshot:
    cash: float
    positions: dict
    equity: float
    timestamp: object


class Portfolio:
    def __init__(self, initial_capital: float = 1_000_000.0):
        self._initial_capital = initial_capital
        self._cash = initial_capital
        self._positions: dict[str, Position] = {}
        self._equity_curve: List[dict] = []
        self._trades: List[dict] = []
        self._current_equity = initial_capital
        self._last_prices: dict[str, float] = {}

    def on_fill(self, fill: FillEvent):
        symbol = fill.symbol
        if symbol not in self._positions:
            self._positions[symbol] = Position(symbol=symbol)

        pos = self._positions[symbol]
        cost = fill.fill_price * fill.quantity + fill.commission

        if fill.direction == Direction.BUY:
            if pos.quantity >= 0:
                new_qty = pos.quantity + fill.quantity
                pos.avg_cost = (
                    (pos.avg_cost * pos.quantity + fill.fill_price * fill.quantity) / new_qty
                    if new_qty > 0 else 0.0
                )
                pos.quantity = new_qty
            else:
                close_qty = min(fill.quantity, abs(pos.quantity))
                pnl = close_qty * (pos.avg_cost - fill.fill_price)
                pos.realized_pnl += pnl
                pos.quantity += fill.quantity
                if pos.quantity > 0:
                    pos.avg_cost = fill.fill_price
            self._cash -= cost
        else:
            if pos.quantity <= 0:
                new_qty = pos.quantity - fill.quantity
                pos.avg_cost = (
                    (pos.avg_cost * abs(pos.quantity) + fill.fill_price * fill.quantity) / abs(new_qty)
                    if new_qty != 0 else 0.0
                )
                pos.quantity = new_qty
            else:
                close_qty = min(fill.quantity, pos.quantity)
                pnl = close_qty * (fill.fill_price - pos.avg_cost)
                pos.realized_pnl += pnl
                pos.quantity -= fill.quantity
                if pos.quantity < 0:
                    pos.avg_cost = fill.fill_price
            self._cash += fill.fill_price * fill.quantity - fill.commission

        self._trades.append({
            "timestamp": fill.timestamp,
            "symbol": fill.symbol,
            "direction": fill.direction.value,
            "quantity": fill.quantity,
            "price": fill.fill_price,
            "commission": fill.commission,
            "slippage": fill.slippage,
            "order_id": fill.order_id,
        })

    def update_market_value(self, event: MarketEvent):
        self._last_prices[event.symbol] = event.close
        equity = self._cash
        for pos in self._positions.values():
            price = self._last_prices.get(pos.symbol, pos.avg_cost)
            equity += pos.market_value(price)
        self._current_equity = equity
        entry = {
            "timestamp": event.timestamp,
            "equity": equity,
            "cash": self._cash,
        }
        if self._equity_curve and self._equity_curve[-1]["timestamp"] == event.timestamp:
            self._equity_curve[-1] = entry
        else:
            self._equity_curve.append(entry)

    def generate_order(
        self,
        signal: SignalEvent,
        order_type: OrderType = OrderType.MARKET,
        current_price: float = 0.0,
    ) -> Optional[OrderEvent]:
        price = self._last_prices.get(signal.symbol, current_price)
        if price <= 0:
            return None
        target_value = self._current_equity * signal.strength
        target_qty = int(target_value / price / 100) * 100

        current_pos = self._positions.get(signal.symbol)
        current_qty = current_pos.quantity if current_pos else 0

        if signal.direction == Direction.BUY:
            delta = target_qty - current_qty
            if delta <= 0:
                return None
            order_qty = delta
        else:
            delta = current_qty + target_qty
            if delta <= 0:
                return None
            order_qty = delta

        return OrderEvent(
            symbol=signal.symbol,
            timestamp=signal.timestamp,
            direction=signal.direction,
            order_type=order_type,
            quantity=order_qty,
        )

    def snapshot(self) -> PortfolioSnapshot:
        positions_copy = {}
        for k, v in self._positions.items():
            positions_copy[k] = Position(
                symbol=v.symbol,
                quantity=v.quantity,
                avg_cost=v.avg_cost,
                realized_pnl=v.realized_pnl,
            )
        return PortfolioSnapshot(
            cash=self._cash,
            positions=positions_copy,
            equity=self._current_equity,
            timestamp=None,
        )

    @property
    def equity_curve(self) -> List[dict]:
        return self._equity_curve

    @property
    def trades(self) -> List[dict]:
        return self._trades

    @property
    def cash(self) -> float:
        return self._cash

    @property
    def current_equity(self) -> float:
        return self._current_equity

    @property
    def initial_capital(self) -> float:
        return self._initial_capital

    @property
    def positions(self) -> dict[str, Position]:
        return self._positions
