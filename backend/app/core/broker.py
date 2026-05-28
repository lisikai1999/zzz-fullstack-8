from typing import List, Optional

from app.core.event import (
    MarketEvent, OrderEvent, FillEvent, OrderType, Direction,
)
from app.core.commission import CommissionModel, PercentageCommission, SlippageModel, FixedBpsSlippage


class SimulatedBroker:
    """
    Matching engine with strict anti-look-ahead rules:
    - Market orders placed at bar[t] fill at bar[t+1] open
    - Limit orders fill if price is within bar's [low, high] range
    - Stop orders trigger when price crosses stop level
    """

    def __init__(
        self,
        commission: Optional[CommissionModel] = None,
        slippage: Optional[SlippageModel] = None,
    ):
        self._commission = commission or PercentageCommission()
        self._slippage = slippage or FixedBpsSlippage()
        self._pending_orders: List[OrderEvent] = []
        self._order_submission_bar: dict[str, int] = {}

    def submit_order(self, order: OrderEvent, current_bar_index: int):
        self._pending_orders.append(order)
        self._order_submission_bar[order.order_id] = current_bar_index

    def match_orders(self, market_event: MarketEvent, current_bar_index: int) -> List[FillEvent]:
        fills = []
        remaining = []

        for order in self._pending_orders:
            if order.symbol != market_event.symbol:
                remaining.append(order)
                continue
            submission_bar = self._order_submission_bar[order.order_id]
            fill = self._try_fill(order, market_event, submission_bar, current_bar_index)
            if fill:
                fills.append(fill)
                del self._order_submission_bar[order.order_id]
            else:
                remaining.append(order)

        self._pending_orders = remaining
        return fills

    def cancel_order(self, order_id: str) -> bool:
        for i, order in enumerate(self._pending_orders):
            if order.order_id == order_id:
                self._pending_orders.pop(i)
                del self._order_submission_bar[order_id]
                return True
        return False

    @property
    def pending_orders(self) -> List[OrderEvent]:
        return list(self._pending_orders)

    def _try_fill(
        self,
        order: OrderEvent,
        bar: MarketEvent,
        submission_bar: int,
        current_bar_index: int,
    ) -> Optional[FillEvent]:
        if order.order_type == OrderType.MARKET:
            if current_bar_index <= submission_bar:
                return None
            raw_price = bar.open
            slip = self._slippage.calculate(order.direction, raw_price, bar.volume)
            fill_price = raw_price + slip
            commission = self._commission.calculate(fill_price, order.quantity)
            return FillEvent(
                symbol=order.symbol,
                timestamp=bar.timestamp,
                direction=order.direction,
                quantity=order.quantity,
                fill_price=fill_price,
                commission=commission,
                slippage=abs(slip),
                order_id=order.order_id,
            )

        elif order.order_type == OrderType.LIMIT:
            if current_bar_index <= submission_bar:
                return None
            if order.direction == Direction.BUY and bar.low <= order.limit_price:
                fill_price = min(order.limit_price, bar.open)
                slip = self._slippage.calculate(order.direction, fill_price, bar.volume)
                fill_price = min(fill_price + slip, order.limit_price)
            elif order.direction == Direction.SELL and bar.high >= order.limit_price:
                fill_price = max(order.limit_price, bar.open)
                slip = self._slippage.calculate(order.direction, fill_price, bar.volume)
                fill_price = max(fill_price + slip, order.limit_price)
            else:
                return None
            commission = self._commission.calculate(fill_price, order.quantity)
            return FillEvent(
                symbol=order.symbol,
                timestamp=bar.timestamp,
                direction=order.direction,
                quantity=order.quantity,
                fill_price=fill_price,
                commission=commission,
                slippage=abs(slip),
                order_id=order.order_id,
            )

        elif order.order_type == OrderType.STOP:
            if current_bar_index <= submission_bar:
                return None
            triggered = False
            if order.direction == Direction.SELL and bar.low <= order.stop_price:
                raw_price = min(order.stop_price, bar.open)
                triggered = True
            elif order.direction == Direction.BUY and bar.high >= order.stop_price:
                raw_price = max(order.stop_price, bar.open)
                triggered = True

            if not triggered:
                return None

            slip = self._slippage.calculate(order.direction, raw_price, bar.volume)
            fill_price = raw_price + slip
            commission = self._commission.calculate(fill_price, order.quantity)
            return FillEvent(
                symbol=order.symbol,
                timestamp=bar.timestamp,
                direction=order.direction,
                quantity=order.quantity,
                fill_price=fill_price,
                commission=commission,
                slippage=abs(slip),
                order_id=order.order_id,
            )

        return None
