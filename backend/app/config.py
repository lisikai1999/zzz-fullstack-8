from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    clickhouse_host: str = "localhost"
    clickhouse_port: int = 9000
    clickhouse_db: str = "market"
    clickhouse_user: str = "default"
    clickhouse_password: str = ""
    redis_url: str = "redis://localhost:6379/0"
    metadata_db_url: str = "sqlite:///./metadata.db"
    tushare_token: str = ""
    secret_key: str = "change-me"
    cors_origins: str = "*"
    backtest_timeout_seconds: int = 30
    backtest_memory_limit_mb: int = 512

    class Config:
        env_file = ".env"


settings = Settings()
