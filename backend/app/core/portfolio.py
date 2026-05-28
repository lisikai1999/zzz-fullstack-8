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
        # 各标的最近一次收盘价，保证多标的回测时所有持仓均按市价估值，
        # 而非对非当前事件 symbol 冻结在 avg_cost。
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
        # 更新该 symbol 的最新价；其余 symbol 使用缓存的最近一次收盘价，
        # 避免多标的回测时非当前事件的 symbol 被错误地冻结在 avg_cost 上。
        self._last_prices[event.symbol] = event.close
        equity = self._cash
        for pos in self._positions.values():
            price = self._last_prices.get(pos.symbol, pos.avg_cost)
            equity += pos.market_value(price)
        self._current_equity = equity
        self._equity_curve.append({
            "timestamp": event.timestamp,
            "equity": equity,
            "cash": self._cash,
        })

    def generate_order(
        self,
        signal: SignalEvent,
        order_type: OrderType = OrderType.MARKET,
        current_price: float = 0.0,
    ) -> Optional[OrderEvent]:
        """Generate an order that drives the position toward the target allocation.

        ``signal.strength`` is interpreted as the *target fraction of equity* to
        hold, not an incremental add. The order quantity is the delta between
        the target position and the current position, so repeated same-direction
        signals do **not** keep stacking the position.
        """
        if current_price <= 0:
            return None

        # 当前持仓（多头正数，空头负数，空仓为 0）
        pos = self._positions.get(signal.symbol)
        current_qty = pos.quantity if pos else 0

        # 目标持仓张数，strength 表示占权益比例
        target_value = self._current_equity * signal.strength
        target_qty_abs = int(target_value / current_price / 100) * 100
        if target_qty_abs <= 0:
            return None

        # 按信号方向决定目标符号：BUY -> 多头，SELL -> 空头
        if signal.direction == Direction.BUY:
            target_qty = target_qty_abs
        else:
            target_qty = -target_qty_abs

        delta = target_qty - current_qty
        if delta == 0:
            return None

        # 下单方向由 delta 符号决定，数量为 |delta|
        direction = Direction.BUY if delta > 0 else Direction.SELL
        quantity = abs(delta)

        return OrderEvent(
            symbol=signal.symbol,
            timestamp=signal.timestamp,
            direction=direction,
            order_type=order_type,
            quantity=quantity,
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
