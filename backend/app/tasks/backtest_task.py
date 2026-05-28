from datetime import datetime, date

from sqlmodel import Session

from app.tasks.celery_app import celery_app
from app.models.base import engine
from app.models.backtest import BacktestRun, WalkForwardRun
from app.models.strategy import StrategyVersion
from app.core.data_handler import HistoricalDataHandler
from app.core.broker import SimulatedBroker
from app.core.portfolio import Portfolio
from app.core.engine import BacktestEngine
from app.core.commission import PercentageCommission, FixedBpsSlippage
from app.sandbox.executor import compile_strategy, execute_strategy_with_limits, SandboxError
from app.analytics.metrics import compute_metrics
from app.analytics.walk_forward import walk_forward_analysis
from app.analytics.overfitting import deflated_sharpe_ratio
from app.data.clickhouse import ch_client


@celery_app.task(bind=True, name="run_backtest")
def run_backtest_task(self, run_id: str):
    with Session(engine) as session:
        run = session.get(BacktestRun, run_id)
        if not run:
            return

        run.status = "running"
        session.add(run)
        session.commit()

        try:
            version = session.get(StrategyVersion, run.strategy_version_id)
            if not version:
                raise SandboxError("Strategy version not found")

            strategy_class = compile_strategy(version.code)
            strategy = execute_strategy_with_limits(strategy_class, run.params)

            symbols = run.symbols or ([run.symbol] if run.symbol else [])
            handlers = []
            for sym in symbols:
                bars_df = ch_client.get_daily_bars(sym, run.start_date, run.end_date)
                if bars_df.empty:
                    raise ValueError(f"No data for {sym} in date range")
                handlers.append(HistoricalDataHandler(sym, bars_df))

            portfolio = Portfolio(run.initial_capital)
            broker = SimulatedBroker(
                commission=PercentageCommission(rate=run.commission_rate),
                slippage=FixedBpsSlippage(bps=run.slippage_bps),
            )

            data_handler = handlers if len(handlers) > 1 else handlers[0]
            bt_engine = BacktestEngine(data_handler, strategy, portfolio, broker)
            result = bt_engine.run()

            metrics = compute_metrics(result.equity_curve, result.trades)

            run.status = "completed"
            run.result_metrics = metrics
            run.equity_curve = result.equity_curve
            run.trades = result.trades
            run.completed_at = datetime.utcnow()

        except Exception as e:
            run.status = "failed"
            run.error_message = str(e)
            run.completed_at = datetime.utcnow()

        session.add(run)
        session.commit()


@celery_app.task(bind=True, name="run_walk_forward")
def run_walk_forward_task(self, wf_id: str):
    with Session(engine) as session:
        wf_run = session.get(WalkForwardRun, wf_id)
        if not wf_run:
            return

        wf_run.status = "running"
        session.add(wf_run)
        session.commit()

        try:
            version = session.get(StrategyVersion, wf_run.strategy_version_id)
            if not version:
                raise SandboxError("Strategy version not found")

            strategy_class = compile_strategy(version.code)

            bars_df = ch_client.get_daily_bars(wf_run.symbol, wf_run.start_date, wf_run.end_date)
            if bars_df.empty:
                raise ValueError(f"No data for {wf_run.symbol}")

            def strategy_factory():
                return execute_strategy_with_limits(strategy_class)

            wfa_result = walk_forward_analysis(
                bars_df=bars_df,
                symbol=wf_run.symbol,
                strategy_factory=strategy_factory,
                is_window_days=wf_run.is_window_days,
                oos_window_days=wf_run.oos_window_days,
                step_days=wf_run.step_days,
                anchored=wf_run.anchored,
                initial_capital=1_000_000.0,
                commission_rate=wf_run.commission_rate,
                slippage_bps=wf_run.slippage_bps,
            )

            segments_data = []
            for seg in wfa_result.segments:
                segments_data.append({
                    "is_start": str(seg.is_start),
                    "is_end": str(seg.is_end),
                    "oos_start": str(seg.oos_start),
                    "oos_end": str(seg.oos_end),
                    "is_metrics": seg.is_metrics,
                    "oos_metrics": seg.oos_metrics,
                })

            num_trials = max(len(wfa_result.segments), 1)
            if wfa_result.avg_is_sharpe != 0:
                is_sharpes = [s.is_metrics.get("sharpe_ratio", 0) for s in wfa_result.segments]
                skew = wfa_result.segments[0].is_metrics.get("skewness", 0) if wfa_result.segments else 0
                kurt = wfa_result.segments[0].is_metrics.get("kurtosis", 0) if wfa_result.segments else 0
                n_obs = 252
                dsr = deflated_sharpe_ratio(
                    observed_sharpe=wfa_result.avg_is_sharpe,
                    num_trials=num_trials,
                    returns_skewness=skew,
                    returns_kurtosis=kurt,
                    num_observations=n_obs,
                )
                deflated = dsr["deflated_sharpe"]
            else:
                deflated = 0.0

            wf_run.status = "completed"
            wf_run.segments = segments_data
            wf_run.deflated_sharpe = deflated
            wf_run.is_overfit = wfa_result.is_overfit
            wf_run.completed_at = datetime.utcnow()

        except Exception as e:
            wf_run.status = "failed"
            wf_run.completed_at = datetime.utcnow()

        session.add(wf_run)
        session.commit()


@celery_app.task(name="fetch_data")
def fetch_data_task(symbol: str, start_date: str, end_date: str, freq: str = "daily"):
    from app.data.fetcher import fetch_daily_bars, fetch_minute_bars
    from app.data.quality import check_data_quality

    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)

    if freq == "daily":
        df = fetch_daily_bars(symbol, start, end)
        issues = check_data_quality(df, symbol)
        ch_client.insert_daily_bars(df)
    else:
        df = fetch_minute_bars(symbol, start, end)
        issues = check_data_quality(df, symbol)
        ch_client.insert_minute_bars(df)

    return {"rows_inserted": len(df), "quality_issues": len(issues)}
