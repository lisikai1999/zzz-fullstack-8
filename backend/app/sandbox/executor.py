import signal
import resource
import traceback
from typing import Type, Optional

from RestrictedPython import compile_restricted, safe_globals
from RestrictedPython.Guards import guarded_unpack_sequence, safer_getattr

from app.core.strategy_base import StrategyBase
from app.sandbox.whitelist import ALLOWED_MODULES, ALLOWED_BUILTINS, FORBIDDEN_BUILTINS
from app.config import settings


class SandboxError(Exception):
    pass


class TimeoutError(SandboxError):
    pass


def _timeout_handler(signum, frame):
    raise TimeoutError("Strategy execution timed out")


FRAMEWORK_MODULES = {
    "app", "app.core", "app.core.strategy_base", "app.core.event",
    "app.core.data_handler", "app.core.portfolio",
}


def _safe_import(name, *args, **kwargs):
    if name in ALLOWED_MODULES or name in FRAMEWORK_MODULES:
        return __import__(name, *args, **kwargs)
    raise ImportError(f"Import of '{name}' is not allowed. Allowed: {ALLOWED_MODULES}")


def compile_strategy(code: str) -> Type[StrategyBase]:
    """
    Compile user strategy code in a restricted environment.
    Returns the Strategy class defined in the code.
    """
    try:
        compiled = compile_restricted(code, filename="<strategy>", mode="exec")
    except SyntaxError as e:
        raise SandboxError(f"Syntax error in strategy code: {e}")

    if hasattr(compiled, 'errors') and compiled.errors:
        raise SandboxError(f"Compilation errors: {compiled.errors}")

    import builtins as _builtins
    safe_builtins = {k: getattr(_builtins, k) for k in dir(_builtins)
                     if not k.startswith('_') or k == '__build_class__'}
    for dangerous in ('open', 'exec', 'eval', 'compile', '__import__',
                      'globals', 'locals', 'vars', 'breakpoint', 'input'):
        safe_builtins.pop(dangerous, None)
    safe_builtins['__import__'] = _safe_import
    safe_builtins['__name__'] = '__main__'
    safe_builtins['__build_class__'] = _builtins.__build_class__

    restricted_globals = {
        '__builtins__': safe_builtins,
        '__metaclass__': type,
        '_getattr_': safer_getattr,
        '_getiter_': iter,
        '_getitem_': lambda obj, key: obj[key],
        '_unpack_sequence_': guarded_unpack_sequence,
        '_write_': lambda obj: obj,
        '_inplacevar_': lambda op, x, y: op(x, y),
    }

    import numpy as np
    import pandas as pd
    from app.core.event import SignalEvent, Direction, MarketEvent
    from app.core.strategy_base import StrategyBase as SB
    from app.core.data_handler import HistoricalDataHandler
    from app.core.portfolio import PortfolioSnapshot

    restricted_globals["np"] = np
    restricted_globals["numpy"] = np
    restricted_globals["pd"] = pd
    restricted_globals["pandas"] = pd
    restricted_globals["StrategyBase"] = SB
    restricted_globals["SignalEvent"] = SignalEvent
    restricted_globals["Direction"] = Direction
    restricted_globals["MarketEvent"] = MarketEvent
    restricted_globals["HistoricalDataHandler"] = HistoricalDataHandler
    restricted_globals["PortfolioSnapshot"] = PortfolioSnapshot

    local_ns = {}
    try:
        exec(compiled, restricted_globals, local_ns)
    except Exception as e:
        raise SandboxError(f"Error executing strategy code: {e}")

    strategy_class = None
    for obj in local_ns.values():
        if isinstance(obj, type) and issubclass(obj, SB) and obj is not SB:
            strategy_class = obj
            break

    if strategy_class is None:
        raise SandboxError("No class inheriting from StrategyBase found in strategy code")

    return strategy_class


def execute_strategy_with_limits(strategy_class: Type[StrategyBase], params: dict = None):
    """Create strategy instance with resource limits."""
    try:
        soft, hard = resource.getrlimit(resource.RLIMIT_AS)
        memory_bytes = settings.backtest_memory_limit_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (memory_bytes, hard))
    except (ValueError, resource.error):
        pass

    signal.signal(signal.SIGALRM, _timeout_handler)
    signal.alarm(settings.backtest_timeout_seconds)

    try:
        instance = strategy_class(params=params or {})
        return instance
    except TimeoutError:
        raise
    except Exception as e:
        raise SandboxError(f"Error instantiating strategy: {e}")
    finally:
        signal.alarm(0)
        try:
            resource.setrlimit(resource.RLIMIT_AS, (soft, hard))
        except (UnboundLocalError, resource.error):
            pass
