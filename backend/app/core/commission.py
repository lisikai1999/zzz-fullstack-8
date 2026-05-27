from abc import ABC, abstractmethod

from app.core.event import Direction


class CommissionModel(ABC):
    @abstractmethod
    def calculate(self, price: float, quantity: int) -> float:
        pass


class PercentageCommission(CommissionModel):
    def __init__(self, rate: float = 0.0003, min_commission: float = 5.0):
        self.rate = rate
        self.min_commission = min_commission

    def calculate(self, price: float, quantity: int) -> float:
        return max(price * quantity * self.rate, self.min_commission)


class SlippageModel(ABC):
    @abstractmethod
    def calculate(self, direction: Direction, price: float, volume: int) -> float:
        pass


class FixedBpsSlippage(SlippageModel):
    def __init__(self, bps: float = 1.0):
        self.bps = bps

    def calculate(self, direction: Direction, price: float, volume: int) -> float:
        slip = price * self.bps / 10000.0
        return slip if direction == Direction.BUY else -slip
