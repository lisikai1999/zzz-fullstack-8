"""Tests for the strategy sandbox."""
import pytest
from app.sandbox.executor import compile_strategy, SandboxError


class TestSandbox:
    def test_valid_strategy_compiles(self):
        code = '''
from app.core.strategy_base import StrategyBase
from app.core.event import SignalEvent, Direction

class MyStrategy(StrategyBase):
    def on_bar(self, event, data, portfolio):
        return []
'''
        cls = compile_strategy(code)
        assert cls is not None
        instance = cls()
        assert hasattr(instance, "on_bar")

    def test_import_os_blocked(self):
        code = '''
import os
from app.core.strategy_base import StrategyBase

class MyStrategy(StrategyBase):
    def on_bar(self, event, data, portfolio):
        os.system("echo hacked")
        return []
'''
        with pytest.raises(SandboxError):
            compile_strategy(code)

    def test_open_file_blocked(self):
        code = '''
from app.core.strategy_base import StrategyBase

class MyStrategy(StrategyBase):
    def on_bar(self, event, data, portfolio):
        f = open("/etc/passwd")
        return []
'''
        cls = compile_strategy(code)
        instance = cls()
        from app.core.event import MarketEvent, Direction
        from datetime import datetime
        event = MarketEvent("T", datetime.now(), 10, 11, 9, 10, 100)
        with pytest.raises(Exception):
            instance.on_bar(event, None, None)

    def test_no_strategy_class_raises(self):
        code = '''
x = 42
'''
        with pytest.raises(SandboxError, match="No class inheriting"):
            compile_strategy(code)

    def test_syntax_error_raises(self):
        code = '''
def broken(
'''
        with pytest.raises(SandboxError):
            compile_strategy(code)

    def test_numpy_pandas_allowed(self):
        code = '''
import numpy as np
import pandas as pd
from app.core.strategy_base import StrategyBase
from app.core.event import SignalEvent, Direction

class Strategy(StrategyBase):
    def on_bar(self, event, data, portfolio):
        bars = data.latest_bars(10)
        ma = np.mean(bars["close"].values)
        return []
'''
        cls = compile_strategy(code)
        assert cls is not None
