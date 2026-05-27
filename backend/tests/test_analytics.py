"""Tests for analytics: metrics computation and overfitting detection."""
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

from app.analytics.metrics import compute_metrics
from app.analytics.overfitting import deflated_sharpe_ratio


class TestMetrics:
    def test_basic_metrics_computation(self):
        equity_curve = []
        equity = 1000000.0
        for i in range(252):
            equity *= (1 + np.random.normal(0.0004, 0.01))
            equity_curve.append({
                "timestamp": (datetime(2023, 1, 1) + timedelta(days=i)).isoformat(),
                "equity": equity,
                "cash": equity * 0.1,
            })

        trades = [
            {"direction": "BUY", "price": 10.0, "quantity": 100, "timestamp": "2023-01-05"},
            {"direction": "SELL", "price": 11.0, "quantity": 100, "timestamp": "2023-01-20"},
        ]

        metrics = compute_metrics(equity_curve, trades)

        assert "sharpe_ratio" in metrics
        assert "max_drawdown" in metrics
        assert "total_return" in metrics
        assert "sortino_ratio" in metrics
        assert "calmar_ratio" in metrics
        assert metrics["max_drawdown"] <= 0

    def test_empty_equity_curve(self):
        assert compute_metrics([], []) == {}

    def test_constant_equity(self):
        equity_curve = [
            {"timestamp": f"2023-01-0{i+1}", "equity": 1000000.0, "cash": 1000000.0}
            for i in range(5)
        ]
        metrics = compute_metrics(equity_curve, [])
        assert metrics["total_return"] == 0.0


class TestDeflatedSharpe:
    def test_single_trial_no_deflation(self):
        result = deflated_sharpe_ratio(
            observed_sharpe=2.0,
            num_trials=1,
            returns_skewness=0.0,
            returns_kurtosis=0.0,
            num_observations=252,
        )
        assert result["expected_max_sharpe"] == 0.0
        assert result["deflated_sharpe"] > 0

    def test_many_trials_deflates_sharpe(self):
        result_few = deflated_sharpe_ratio(
            observed_sharpe=1.5,
            num_trials=5,
            returns_skewness=0.0,
            returns_kurtosis=0.0,
            num_observations=252,
        )
        result_many = deflated_sharpe_ratio(
            observed_sharpe=1.5,
            num_trials=100,
            returns_skewness=0.0,
            returns_kurtosis=0.0,
            num_observations=252,
        )
        assert result_many["deflated_sharpe"] < result_few["deflated_sharpe"]
        assert result_many["expected_max_sharpe"] > result_few["expected_max_sharpe"]

    def test_low_sharpe_many_trials_not_significant(self):
        result = deflated_sharpe_ratio(
            observed_sharpe=0.5,
            num_trials=50,
            returns_skewness=-0.5,
            returns_kurtosis=3.0,
            num_observations=252,
        )
        assert result["is_significant"] == False

    def test_high_sharpe_few_trials_significant(self):
        result = deflated_sharpe_ratio(
            observed_sharpe=3.0,
            num_trials=3,
            returns_skewness=0.0,
            returns_kurtosis=0.0,
            num_observations=504,
        )
        assert result["is_significant"] == True
