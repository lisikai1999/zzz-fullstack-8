from pydantic import BaseModel
from typing import Optional
from datetime import date


class FetchDataRequest(BaseModel):
    symbol: str
    start_date: date
    end_date: date
    freq: str = "daily"


class OHLCVQuery(BaseModel):
    start_date: date
    end_date: date
    freq: str = "daily"
