from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    clickhouse_host: str = "localhost"
    clickhouse_port: int = 9000
    clickhouse_db: str = "market"
    redis_url: str = "redis://localhost:6379/0"
    metadata_db_url: str = "sqlite:///./metadata.db"
    tushare_token: str = ""
    secret_key: str = "change-me-in-production"
    backtest_timeout_seconds: int = 30
    backtest_memory_limit_mb: int = 512

    # CORS & server settings
    cors_origins: List[str] = ["http://localhost", "http://localhost:80", "http://localhost:5173"]
    backend_port: int = 8000

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
