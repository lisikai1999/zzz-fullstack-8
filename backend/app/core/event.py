from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional
import uuid


class OrderType(Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"


class Direction(Enum):
    BUY = "BUY"
    SELL = "SELL"


@dataclass(frozen=True)
class MarketEvent:
    symbol: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    amount: float = 0.0


@dataclass(frozen=True)
class SignalEvent:
    symbol: str
    timestamp: datetime
    direction: Direction
    strength: float = 1.0


@dataclass
class OrderEvent:
    symbol: str
    timestamp: datetime
    direction: Direction
    order_type: OrderType
    quantity: int
    limit_price: Optional[float] = None
    stop_price: Optional[float] = None
    order_id: str = field(default_factory=lambda: str(uuid.uuid4()))


@dataclass(frozen=True)
class FillEvent:
    symbol: str
    timestamp: datetime
    direction: Direction
    quantity: int
    fill_price: float
    commission: float
    slippage: float
    order_id: str
