from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, Query
from sqlmodel import Session, select

from app.models.base import get_session
from app.models.backtest import BacktestRun, WalkForwardRun
from app.api.v1.schemas.backtest import BacktestCreate, WalkForwardCreate
from app.tasks.backtest_task import run_backtest_task, run_walk_forward_task

router = APIRouter()


@router.post("")
def submit_backtest(req: BacktestCreate, session: Session = Depends(get_session)):
    symbols = req.symbols or ([req.symbol] if req.symbol else [])
    if not symbols:
        raise HTTPException(status_code=400, detail="symbol or symbols is required")
    run = BacktestRun(
        strategy_version_id=req.strategy_version_id,
        symbol=symbols[0],
        symbols=symbols,
        start_date=req.start_date,
        end_date=req.end_date,
        initial_capital=req.initial_capital,
        commission_rate=req.commission_rate,
        slippage_bps=req.slippage_bps,
        params=req.params,
    )
    session.add(run)
    session.commit()
    session.refresh(run)

    run_backtest_task.delay(run.id)
    return {"run_id": run.id, "status": "pending"}


@router.get("")
def list_backtests(
    strategy_id: Optional[str] = Query(None),
    session: Session = Depends(get_session),
):
    stmt = select(BacktestRun).order_by(BacktestRun.created_at.desc())
    if strategy_id:
        from app.models.strategy import StrategyVersion
        version_ids = session.exec(
            select(StrategyVersion.id).where(StrategyVersion.strategy_id == strategy_id)
        ).all()
        stmt = stmt.where(BacktestRun.strategy_version_id.in_(version_ids))
    runs = session.exec(stmt.limit(50)).all()
    return {"runs": runs}


@router.get("/{run_id}")
def get_backtest(run_id: str, session: Session = Depends(get_session)):
    run = session.get(BacktestRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Backtest run not found")
    return run


@router.get("/{run_id}/trades")
def get_trades(run_id: str, session: Session = Depends(get_session)):
    run = session.get(BacktestRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Backtest run not found")
    return {"trades": run.trades or []}


@router.get("/{run_id}/equity")
def get_equity(run_id: str, session: Session = Depends(get_session)):
    run = session.get(BacktestRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Backtest run not found")
    return {"equity_curve": run.equity_curve or []}


@router.delete("/{run_id}")
def delete_backtest(run_id: str, session: Session = Depends(get_session)):
    run = session.get(BacktestRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Backtest run not found")
    session.delete(run)
    session.commit()
    return {"status": "deleted"}


@router.post("/walk-forward")
def submit_walk_forward(req: WalkForwardCreate, session: Session = Depends(get_session)):
    wf = WalkForwardRun(
        strategy_version_id=req.strategy_version_id,
        symbol=req.symbol,
        start_date=req.start_date,
        end_date=req.end_date,
        is_window_days=req.is_window_days,
        oos_window_days=req.oos_window_days,
        step_days=req.step_days,
        anchored=req.anchored,
        commission_rate=req.commission_rate,
        slippage_bps=req.slippage_bps,
    )
    session.add(wf)
    session.commit()
    session.refresh(wf)

    run_walk_forward_task.delay(wf.id)
    return {"wf_id": wf.id, "status": "pending"}


@router.get("/walk-forward/{wf_id}")
def get_walk_forward(wf_id: str, session: Session = Depends(get_session)):
    wf = session.get(WalkForwardRun, wf_id)
    if not wf:
        raise HTTPException(status_code=404, detail="Walk-forward run not found")
    return wf
