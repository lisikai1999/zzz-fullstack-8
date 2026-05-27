from abc import ABC, abstractmethod
from typing import List

from app.core.event import MarketEvent, SignalEvent
from app.core.data_handler import HistoricalDataHandler
from app.core.portfolio import PortfolioSnapshot


class StrategyBase(ABC):
    """
    Base class for user strategies.

    on_bar receives:
    - event: current bar OHLCV
    - data: handler providing latest_bars(N) lookback (never future)
    - portfolio: frozen snapshot of current state
    """

    def __init__(self, params: dict = None):
        self.params = params or {}

    @abstractmethod
    def on_bar(
        self,
        event: MarketEvent,
        data: HistoricalDataHandler,
        portfolio: PortfolioSnapshot,
    ) -> List[SignalEvent]:
        pass

    def on_start(self):
        pass

    def on_end(self):
        pass
