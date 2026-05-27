from datetime import date
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query

from app.api.v1.schemas.data import FetchDataRequest
from app.data.clickhouse import ch_client
from app.data.quality import check_data_quality
from app.tasks.backtest_task import fetch_data_task

router = APIRouter()


@router.get("/symbols")
def list_symbols():
    try:
        symbols = ch_client.get_symbols()
        return {"symbols": symbols}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"ClickHouse unavailable: {e}")


@router.get("/ohlcv/{symbol}")
def get_ohlcv(
    symbol: str,
    start_date: date = Query(...),
    end_date: date = Query(...),
    freq: str = Query("daily"),
):
    try:
        if freq == "minute":
            df = ch_client.get_minute_bars(symbol, start_date, end_date)
        else:
            df = ch_client.get_daily_bars(symbol, start_date, end_date)
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))

    if df.empty:
        raise HTTPException(status_code=404, detail=f"No data for {symbol}")

    records = df.to_dict(orient="records")
    for r in records:
        if "trade_date" in r:
            r["trade_date"] = str(r["trade_date"])
    return {"symbol": symbol, "freq": freq, "count": len(records), "data": records}


@router.post("/fetch")
def trigger_fetch(req: FetchDataRequest):
    task = fetch_data_task.delay(
        symbol=req.symbol,
        start_date=req.start_date.isoformat(),
        end_date=req.end_date.isoformat(),
        freq=req.freq,
    )
    return {"task_id": task.id, "status": "submitted"}


@router.get("/quality/{symbol}")
def get_quality(
    symbol: str,
    start_date: date = Query(...),
    end_date: date = Query(...),
):
    df = ch_client.get_daily_bars(symbol, start_date, end_date)
    if df.empty:
        return {"symbol": symbol, "issues": [], "status": "no_data"}
    issues = check_data_quality(df, symbol)
    return {"symbol": symbol, "issues": issues, "total_bars": len(df)}


@router.get("/sw-industry/{symbol}")
def get_sw_industry(symbol: str):
    df = ch_client.get_sw_industry(symbol)
    if df.empty:
        raise HTTPException(status_code=404, detail="No industry data")
    return df.to_dict(orient="records")
