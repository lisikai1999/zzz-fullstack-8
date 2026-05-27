import uuid
from datetime import datetime, date
from typing import Optional

from sqlmodel import SQLModel, Field, Column, JSON


class Strategy(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    name: str = Field(index=True)
    description: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    current_version_id: Optional[str] = None
    is_deleted: bool = False


class StrategyVersion(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    strategy_id: str = Field(foreign_key="strategy.id", index=True)
    version_number: int
    code: str
    commit_message: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    parent_version_id: Optional[str] = None
