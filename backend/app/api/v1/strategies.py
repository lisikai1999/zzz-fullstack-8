from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Depends
from sqlmodel import Session, select

from app.models.base import get_session
from app.models.strategy import Strategy, StrategyVersion
from app.api.v1.schemas.strategy import StrategyCreate, StrategyUpdate, VersionCreate

router = APIRouter()

STRATEGY_TEMPLATES = {
    "ma_crossover": {
        "name": "MA Crossover",
        "description": "Double moving average crossover strategy",
        "code": '''from app.core.strategy_base import StrategyBase
from app.core.event import SignalEvent, Direction

class Strategy(StrategyBase):
    def on_start(self):
        self.fast_period = self.params.get("fast_period", 5)
        self.slow_period = self.params.get("slow_period", 20)

    def on_bar(self, event, data, portfolio):
        bars = data.latest_bars(self.slow_period)
        if len(bars) < self.slow_period:
            return []

        fast_ma = bars["close"].iloc[-self.fast_period:].mean()
        slow_ma = bars["close"].mean()

        signals = []
        pos = portfolio.positions.get(event.symbol)
        is_flat = pos is None or pos.is_flat

        if fast_ma > slow_ma and is_flat:
            signals.append(SignalEvent(
                symbol=event.symbol,
                timestamp=event.timestamp,
                direction=Direction.BUY,
                strength=0.95,
            ))
        elif fast_ma < slow_ma and pos and pos.is_long:
            signals.append(SignalEvent(
                symbol=event.symbol,
                timestamp=event.timestamp,
                direction=Direction.SELL,
                strength=1.0,
            ))
        return signals
''',
    },
    "momentum": {
        "name": "Momentum Breakout",
        "description": "Buy on N-day high breakout, sell on trailing stop",
        "code": '''from app.core.strategy_base import StrategyBase
from app.core.event import SignalEvent, Direction

class Strategy(StrategyBase):
    def on_start(self):
        self.lookback = self.params.get("lookback", 20)
        self.trailing_pct = self.params.get("trailing_pct", 0.05)
        self.highest_since_entry = 0.0

    def on_bar(self, event, data, portfolio):
        bars = data.latest_bars(self.lookback)
        if len(bars) < self.lookback:
            return []

        highest_high = bars["high"].max()
        signals = []
        pos = portfolio.positions.get(event.symbol)
        is_flat = pos is None or pos.is_flat

        if event.high >= highest_high and is_flat:
            self.highest_since_entry = event.high
            signals.append(SignalEvent(
                symbol=event.symbol,
                timestamp=event.timestamp,
                direction=Direction.BUY,
                strength=0.95,
            ))
        elif pos and pos.is_long:
            self.highest_since_entry = max(self.highest_since_entry, event.high)
            stop_level = self.highest_since_entry * (1 - self.trailing_pct)
            if event.close < stop_level:
                signals.append(SignalEvent(
                    symbol=event.symbol,
                    timestamp=event.timestamp,
                    direction=Direction.SELL,
                    strength=1.0,
                ))
        return signals
''',
    },
    "mean_reversion": {
        "name": "Bollinger Mean Reversion",
        "description": "Buy at lower band, sell at upper band",
        "code": '''from app.core.strategy_base import StrategyBase
from app.core.event import SignalEvent, Direction
import numpy as np

class Strategy(StrategyBase):
    def on_start(self):
        self.period = self.params.get("period", 20)
        self.num_std = self.params.get("num_std", 2.0)

    def on_bar(self, event, data, portfolio):
        bars = data.latest_bars(self.period)
        if len(bars) < self.period:
            return []

        closes = bars["close"].values
        ma = np.mean(closes)
        std = np.std(closes, ddof=1)
        upper = ma + self.num_std * std
        lower = ma - self.num_std * std

        signals = []
        pos = portfolio.positions.get(event.symbol)
        is_flat = pos is None or pos.is_flat

        if event.close <= lower and is_flat:
            signals.append(SignalEvent(
                symbol=event.symbol,
                timestamp=event.timestamp,
                direction=Direction.BUY,
                strength=0.95,
            ))
        elif event.close >= upper and pos and pos.is_long:
            signals.append(SignalEvent(
                symbol=event.symbol,
                timestamp=event.timestamp,
                direction=Direction.SELL,
                strength=1.0,
            ))
        return signals
''',
    },
}


@router.get("")
def list_strategies(session: Session = Depends(get_session)):
    strategies = session.exec(
        select(Strategy).where(Strategy.is_deleted == False)
    ).all()
    return {"strategies": strategies}


@router.post("")
def create_strategy(req: StrategyCreate, session: Session = Depends(get_session)):
    strategy = Strategy(name=req.name, description=req.description)
    session.add(strategy)
    session.flush()

    version = StrategyVersion(
        strategy_id=strategy.id,
        version_number=1,
        code=req.code,
        commit_message="Initial version",
    )
    session.add(version)
    session.flush()

    strategy.current_version_id = version.id
    session.add(strategy)
    session.commit()
    session.refresh(strategy)
    session.refresh(version)

    return {"strategy": strategy, "version": version}


@router.get("/templates")
def list_templates():
    return {
        "templates": [
            {"key": k, "name": v["name"], "description": v["description"]}
            for k, v in STRATEGY_TEMPLATES.items()
        ]
    }


@router.get("/templates/{name}")
def get_template(name: str):
    if name not in STRATEGY_TEMPLATES:
        raise HTTPException(status_code=404, detail="Template not found")
    return STRATEGY_TEMPLATES[name]


@router.get("/{strategy_id}")
def get_strategy(strategy_id: str, session: Session = Depends(get_session)):
    strategy = session.get(Strategy, strategy_id)
    if not strategy or strategy.is_deleted:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return strategy


@router.put("/{strategy_id}")
def update_strategy(
    strategy_id: str, req: StrategyUpdate, session: Session = Depends(get_session)
):
    strategy = session.get(Strategy, strategy_id)
    if not strategy or strategy.is_deleted:
        raise HTTPException(status_code=404, detail="Strategy not found")

    if req.name is not None:
        strategy.name = req.name
    if req.description is not None:
        strategy.description = req.description
    strategy.updated_at = datetime.utcnow()

    session.add(strategy)
    session.commit()
    session.refresh(strategy)
    return strategy


@router.delete("/{strategy_id}")
def delete_strategy(strategy_id: str, session: Session = Depends(get_session)):
    strategy = session.get(Strategy, strategy_id)
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    strategy.is_deleted = True
    session.add(strategy)
    session.commit()
    return {"status": "deleted"}


@router.get("/{strategy_id}/versions")
def list_versions(strategy_id: str, session: Session = Depends(get_session)):
    versions = session.exec(
        select(StrategyVersion)
        .where(StrategyVersion.strategy_id == strategy_id)
        .order_by(StrategyVersion.version_number.desc())
    ).all()
    return {"versions": versions}


@router.post("/{strategy_id}/versions")
def create_version(
    strategy_id: str, req: VersionCreate, session: Session = Depends(get_session)
):
    strategy = session.get(Strategy, strategy_id)
    if not strategy or strategy.is_deleted:
        raise HTTPException(status_code=404, detail="Strategy not found")

    latest = session.exec(
        select(StrategyVersion)
        .where(StrategyVersion.strategy_id == strategy_id)
        .order_by(StrategyVersion.version_number.desc())
    ).first()

    next_version = (latest.version_number + 1) if latest else 1

    version = StrategyVersion(
        strategy_id=strategy_id,
        version_number=next_version,
        code=req.code,
        commit_message=req.commit_message,
        parent_version_id=latest.id if latest else None,
    )
    session.add(version)
    session.flush()

    strategy.current_version_id = version.id
    strategy.updated_at = datetime.utcnow()
    session.add(strategy)
    session.commit()
    session.refresh(version)

    return version


@router.get("/{strategy_id}/versions/{version_number}")
def get_version(
    strategy_id: str, version_number: int, session: Session = Depends(get_session)
):
    version = session.exec(
        select(StrategyVersion)
        .where(StrategyVersion.strategy_id == strategy_id)
        .where(StrategyVersion.version_number == version_number)
    ).first()
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    return version
