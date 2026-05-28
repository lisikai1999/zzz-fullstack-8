from pydantic import BaseModel
from typing import List, Optional
from datetime import date


class BacktestCreate(BaseModel):
    strategy_version_id: str
    symbol: Optional[str] = None
    symbols: Optional[List[str]] = None
    start_date: date
    end_date: date
    initial_capital: float = 1_000_000.0
    commission_rate: float = 0.0003
    slippage_bps: float = 1.0
    params: Optional[dict] = None


class WalkForwardCreate(BaseModel):
    strategy_version_id: str
    symbol: str
    start_date: date
    end_date: date
    is_window_days: int = 252
    oos_window_days: int = 63
    step_days: int = 63
    anchored: bool = False
    commission_rate: float = 0.0003
    slippage_bps: float = 1.0
