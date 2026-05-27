from pydantic import BaseModel
from typing import Optional


class StrategyCreate(BaseModel):
    name: str
    description: str = ""
    code: str


class StrategyUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None


class VersionCreate(BaseModel):
    code: str
    commit_message: str = ""
