from fastapi import APIRouter, HTTPException, Depends
from sqlmodel import Session

from app.models.base import get_session
from app.models.backtest import BacktestRun
from app.analytics.metrics import compute_metrics
from app.analytics.sector_attribution import sector_attribution
from app.analytics.factor_attribution import factor_attribution
from app.data.clickhouse import ch_client

router = APIRouter()


@router.get("/{run_id}/metrics")
def get_metrics(run_id: str, session: Session = Depends(get_session)):
    run = session.get(BacktestRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    if run.status != "completed":
        raise HTTPException(status_code=400, detail=f"Run status: {run.status}")
    return {"metrics": run.result_metrics}


@router.get("/{run_id}/sector")
def get_sector_attribution(run_id: str, session: Session = Depends(get_session)):
    run = session.get(BacktestRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    if run.status != "completed":
        raise HTTPException(status_code=400, detail=f"Run status: {run.status}")

    try:
        industry_df = ch_client.get_sw_industry(run.symbol)
    except Exception:
        industry_df = None

    if industry_df is None or industry_df.empty:
        return {"attribution": {}, "message": "No industry data available"}

    result = sector_attribution(run.trades or [], run.equity_curve or [], industry_df)
    return {"attribution": result}


@router.get("/{run_id}/factor")
def get_factor_attribution(run_id: str, session: Session = Depends(get_session)):
    run = session.get(BacktestRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    if run.status != "completed":
        raise HTTPException(status_code=400, detail=f"Run status: {run.status}")

    try:
        factor_df = ch_client.get_factor_exposures(run.symbol, run.start_date, run.end_date)
    except Exception:
        factor_df = None

    if factor_df is None or factor_df.empty:
        return {"attribution": {}, "message": "No factor data available"}

    result = factor_attribution(run.equity_curve or [], factor_df, run.symbol)
    return {"attribution": result}
