from datetime import date
from typing import Optional

import pandas as pd

from app.config import settings


def fetch_daily_bars(symbol: str, start_date: date, end_date: date) -> pd.DataFrame:
    """Fetch daily bars from akshare (fallback) or tushare."""
    try:
        return _fetch_from_akshare_daily(symbol, start_date, end_date)
    except Exception:
        if settings.tushare_token:
            return _fetch_from_tushare_daily(symbol, start_date, end_date)
        raise


def fetch_minute_bars(symbol: str, start_date: date, end_date: date) -> pd.DataFrame:
    try:
        return _fetch_from_akshare_minute(symbol, start_date, end_date)
    except Exception:
        if settings.tushare_token:
            return _fetch_from_tushare_minute(symbol, start_date, end_date)
        raise


def fetch_sw_industry() -> pd.DataFrame:
    """Fetch Shenwan industry classification from akshare."""
    import akshare as ak
    df = ak.index_class_sw()
    df = df.rename(columns={
        "股票代码": "symbol",
        "行业代码": "industry_code",
        "行业名称": "industry_name",
    })
    if "symbol" in df.columns:
        df["level"] = 1
        df["effective_date"] = date.today()
    return df


def _fetch_from_akshare_daily(symbol: str, start_date: date, end_date: date) -> pd.DataFrame:
    import akshare as ak

    code = symbol.split(".")[0] if "." in symbol else symbol
    df = ak.stock_zh_a_hist(
        symbol=code,
        period="daily",
        start_date=start_date.strftime("%Y%m%d"),
        end_date=end_date.strftime("%Y%m%d"),
        adjust="qfq",
    )
    df = df.rename(columns={
        "日期": "trade_date",
        "开盘": "open",
        "最高": "high",
        "最低": "low",
        "收盘": "close",
        "成交量": "volume",
        "成交额": "amount",
    })
    df["symbol"] = symbol
    df["adj_factor"] = 1.0
    df["trade_date"] = pd.to_datetime(df["trade_date"])
    return df[["symbol", "trade_date", "open", "high", "low", "close", "volume", "amount", "adj_factor"]]


def _fetch_from_akshare_minute(symbol: str, start_date: date, end_date: date) -> pd.DataFrame:
    import akshare as ak

    code = symbol.split(".")[0] if "." in symbol else symbol
    df = ak.stock_zh_a_hist_min_em(symbol=code, period="1", adjust="qfq")
    df = df.rename(columns={
        "时间": "trade_time",
        "开盘": "open",
        "最高": "high",
        "最低": "low",
        "收盘": "close",
        "成交量": "volume",
        "成交额": "amount",
    })
    df["symbol"] = symbol
    df["trade_time"] = pd.to_datetime(df["trade_time"])
    mask = (df["trade_time"].dt.date >= start_date) & (df["trade_time"].dt.date <= end_date)
    return df.loc[mask, ["symbol", "trade_time", "open", "high", "low", "close", "volume", "amount"]]


def _fetch_from_tushare_daily(symbol: str, start_date: date, end_date: date) -> pd.DataFrame:
    import tushare as ts

    pro = ts.pro_api(settings.tushare_token)
    df = pro.daily(
        ts_code=symbol,
        start_date=start_date.strftime("%Y%m%d"),
        end_date=end_date.strftime("%Y%m%d"),
    )
    df = df.rename(columns={
        "ts_code": "symbol",
        "trade_date": "trade_date",
        "vol": "volume",
    })
    df["trade_date"] = pd.to_datetime(df["trade_date"])
    df["adj_factor"] = 1.0
    df = df.sort_values("trade_date")
    return df[["symbol", "trade_date", "open", "high", "low", "close", "volume", "amount", "adj_factor"]]


def _fetch_from_tushare_minute(symbol: str, start_date: date, end_date: date) -> pd.DataFrame:
    import tushare as ts

    pro = ts.pro_api(settings.tushare_token)
    df = pro.stk_mins(
        ts_code=symbol,
        start_date=start_date.strftime("%Y%m%d %H:%M:%S"),
        end_date=end_date.strftime("%Y%m%d %H:%M:%S"),
        freq="1min",
    )
    df = df.rename(columns={"ts_code": "symbol", "trade_time": "trade_time", "vol": "volume"})
    df["trade_time"] = pd.to_datetime(df["trade_time"])
    return df[["symbol", "trade_time", "open", "high", "low", "close", "volume", "amount"]]
