import uuid
from datetime import datetime, date
from typing import Optional

from sqlmodel import SQLModel, Field, Column, JSON


class BacktestRun(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    strategy_version_id: str = Field(foreign_key="strategyversion.id", index=True)
    status: str = "pending"
    symbol: Optional[str] = None
    symbols: Optional[list] = Field(default=None, sa_column=Column(JSON))
    start_date: date
    end_date: date
    initial_capital: float = 1_000_000.0
    commission_rate: float = 0.0003
    slippage_bps: float = 1.0
    params: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    result_metrics: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    equity_curve: Optional[list] = Field(default=None, sa_column=Column(JSON))
    trades: Optional[list] = Field(default=None, sa_column=Column(JSON))
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None


class WalkForwardRun(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    strategy_version_id: str = Field(foreign_key="strategyversion.id")
    status: str = "pending"
    symbol: str
    start_date: date
    end_date: date
    is_window_days: int = 252
    oos_window_days: int = 63
    step_days: int = 63
    anchored: bool = False
    commission_rate: float = 0.0003
    slippage_bps: float = 1.0
    segments: Optional[list] = Field(default=None, sa_column=Column(JSON))
    deflated_sharpe: Optional[float] = None
    is_overfit: Optional[bool] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
