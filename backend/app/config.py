from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    clickhouse_host: str = "localhost"
    clickhouse_port: int = 9000
    clickhouse_db: str = "market"
    redis_url: str = "redis://localhost:6379/0"
    metadata_db_url: str = "sqlite:///./metadata.db"
    tushare_token: str = ""
    secret_key: str = "change-me"
    backtest_timeout_seconds: int = 30
    backtest_memory_limit_mb: int = 512

    clickhouse_user: str = "default"
    clickhouse_password: str = ""
    cors_origins: str = "http://localhost:5173"
    redis_password: str = ""

    class Config:
        env_file = ".env"


settings = Settings()
