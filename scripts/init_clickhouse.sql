CREATE DATABASE IF NOT EXISTS market;

CREATE TABLE IF NOT EXISTS market.ohlcv_daily (
    symbol       LowCardinality(String),
    trade_date   Date,
    open         Float64,
    high         Float64,
    low          Float64,
    close        Float64,
    volume       UInt64,
    amount       Float64,
    adj_factor   Float64 DEFAULT 1.0,
    ts_updated   DateTime DEFAULT now()
) ENGINE = ReplacingMergeTree(ts_updated)
PARTITION BY toYYYYMM(trade_date)
ORDER BY (symbol, trade_date);

CREATE TABLE IF NOT EXISTS market.ohlcv_minute (
    symbol       LowCardinality(String),
    trade_time   DateTime,
    open         Float64,
    high         Float64,
    low          Float64,
    close        Float64,
    volume       UInt64,
    amount       Float64,
    ts_updated   DateTime DEFAULT now()
) ENGINE = ReplacingMergeTree(ts_updated)
PARTITION BY toYYYYMMDD(trade_time)
ORDER BY (symbol, trade_time);

CREATE TABLE IF NOT EXISTS market.sw_industry (
    symbol          LowCardinality(String),
    industry_code   LowCardinality(String),
    industry_name   String,
    level           UInt8,
    effective_date  Date,
    expire_date     Nullable(Date)
) ENGINE = ReplacingMergeTree()
ORDER BY (symbol, level, effective_date);

CREATE TABLE IF NOT EXISTS market.factor_exposures (
    symbol       LowCardinality(String),
    trade_date   Date,
    size         Float64,
    momentum     Float64,
    volatility   Float64,
    value        Float64,
    quality      Float64,
    liquidity    Float64
) ENGINE = ReplacingMergeTree()
PARTITION BY toYYYYMM(trade_date)
ORDER BY (symbol, trade_date);

CREATE TABLE IF NOT EXISTS market.data_quality_log (
    symbol       LowCardinality(String),
    trade_date   Date,
    issue_type   LowCardinality(String),
    description  String,
    detected_at  DateTime DEFAULT now()
) ENGINE = MergeTree()
ORDER BY (symbol, trade_date, issue_type);
