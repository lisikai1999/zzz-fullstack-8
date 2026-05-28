from typing import List, Optional
from datetime import date

import pandas as pd
import clickhouse_connect

from app.config import settings


class ClickHouseClient:
    def __init__(self):
        self._client = None

    @property
    def client(self):
        if self._client is None:
            self._client = clickhouse_connect.get_client(
                host=settings.clickhouse_host,
                port=settings.clickhouse_port,
                database=settings.clickhouse_db,
                username=settings.clickhouse_user,
                password=settings.clickhouse_password,
            )
        return self._client

    def get_daily_bars(
        self, symbol: str, start_date: date, end_date: date
    ) -> pd.DataFrame:
        query = """
        SELECT symbol, trade_date, open, high, low, close, volume, amount, adj_factor
        FROM market.ohlcv_daily
        WHERE symbol = %(symbol)s
          AND trade_date >= %(start)s
          AND trade_date <= %(end)s
        ORDER BY trade_date
        """
        result = self.client.query(
            query,
            parameters={"symbol": symbol, "start": str(start_date), "end": str(end_date)},
        )
        df = pd.DataFrame(
            result.result_rows,
            columns=["symbol", "trade_date", "open", "high", "low", "close", "volume", "amount", "adj_factor"],
        )
        return df

    def get_minute_bars(
        self, symbol: str, start_date: date, end_date: date
    ) -> pd.DataFrame:
        query = """
        SELECT symbol, trade_time, open, high, low, close, volume, amount
        FROM market.ohlcv_minute
        WHERE symbol = %(symbol)s
          AND toDate(trade_time) >= %(start)s
          AND toDate(trade_time) <= %(end)s
        ORDER BY trade_time
        """
        result = self.client.query(
            query,
            parameters={"symbol": symbol, "start": str(start_date), "end": str(end_date)},
        )
        df = pd.DataFrame(
            result.result_rows,
            columns=["symbol", "trade_time", "open", "high", "low", "close", "volume", "amount"],
        )
        df.rename(columns={"trade_time": "trade_date"}, inplace=True)
        return df

    def insert_daily_bars(self, df: pd.DataFrame):
        self.client.insert_df("market.ohlcv_daily", df)

    def insert_minute_bars(self, df: pd.DataFrame):
        self.client.insert_df("market.ohlcv_minute", df)

    def get_symbols(self) -> List[str]:
        result = self.client.query(
            "SELECT DISTINCT symbol FROM market.ohlcv_daily ORDER BY symbol"
        )
        return [row[0] for row in result.result_rows]

    def get_sw_industry(self, symbol: str) -> pd.DataFrame:
        query = """
        SELECT symbol, industry_code, industry_name, level, effective_date
        FROM market.sw_industry
        WHERE symbol = %(symbol)s
        ORDER BY level, effective_date DESC
        """
        result = self.client.query(query, parameters={"symbol": symbol})
        return pd.DataFrame(
            result.result_rows,
            columns=["symbol", "industry_code", "industry_name", "level", "effective_date"],
        )

    def get_factor_exposures(self, symbol: str, start_date: date, end_date: date) -> pd.DataFrame:
        query = """
        SELECT symbol, trade_date, size, momentum, volatility, value, quality, liquidity
        FROM market.factor_exposures
        WHERE symbol = %(symbol)s
          AND trade_date >= %(start)s
          AND trade_date <= %(end)s
        ORDER BY trade_date
        """
        result = self.client.query(
            query,
            parameters={"symbol": symbol, "start": str(start_date), "end": str(end_date)},
        )
        return pd.DataFrame(
            result.result_rows,
            columns=["symbol", "trade_date", "size", "momentum", "volatility", "value", "quality", "liquidity"],
        )


ch_client = ClickHouseClient()
