import numpy as np
from scipy import stats


def deflated_sharpe_ratio(
    observed_sharpe: float,
    num_trials: int,
    returns_skewness: float,
    returns_kurtosis: float,
    num_observations: int,
    sharpe_std_error: float = None,
) -> dict:
    """
    Bailey & Lopez de Prado Deflated Sharpe Ratio.

    Adjusts the observed Sharpe ratio for multiple testing bias.
    Tests H0: true Sharpe <= 0, accounting for the number of strategy
    variants tested.

    Parameters:
        observed_sharpe: The best Sharpe ratio found
        num_trials: Number of strategy variants tested
        returns_skewness: Skewness of the strategy's returns
        returns_kurtosis: Excess kurtosis of the strategy's returns
        num_observations: Number of return observations (bars - 1)
        sharpe_std_error: Standard error of Sharpe (if None, estimated)

    Returns:
        dict with deflated_sharpe, p_value, is_significant, expected_max_sharpe
    """
    if num_trials < 1:
        num_trials = 1
    if num_observations < 10:
        return {
            "deflated_sharpe": 0.0,
            "p_value": 1.0,
            "is_significant": False,
            "expected_max_sharpe": 0.0,
        }

    e_max_sharpe = _expected_max_sharpe(num_trials, num_observations)

    if sharpe_std_error is None:
        sharpe_std_error = _sharpe_std_error(
            observed_sharpe, returns_skewness, returns_kurtosis, num_observations
        )

    if sharpe_std_error <= 0:
        sharpe_std_error = 1e-10

    dsr_stat = (observed_sharpe - e_max_sharpe) / sharpe_std_error

    p_value = 1.0 - stats.norm.cdf(dsr_stat)

    return {
        "deflated_sharpe": round(float(dsr_stat), 4),
        "p_value": round(float(p_value), 4),
        "is_significant": p_value < 0.05,
        "expected_max_sharpe": round(float(e_max_sharpe), 4),
        "observed_sharpe": round(observed_sharpe, 4),
        "num_trials": num_trials,
    }


def _expected_max_sharpe(num_trials: int, num_observations: int) -> float:
    """Expected maximum Sharpe under null (all strategies have SR=0)."""
    if num_trials <= 1:
        return 0.0
    euler_mascheroni = 0.5772156649
    z = stats.norm.ppf(1 - 1 / num_trials)
    e_max = z * (1 - euler_mascheroni) + euler_mascheroni * stats.norm.ppf(1 - 1 / (num_trials * np.e))
    return e_max


def _sharpe_std_error(
    sharpe: float, skewness: float, kurtosis: float, n: int
) -> float:
    """Standard error of Sharpe ratio accounting for non-normality."""
    se_sq = (
        1
        + 0.5 * sharpe**2
        - skewness * sharpe
        + (kurtosis / 4) * sharpe**2
    ) / n
    return np.sqrt(max(se_sq, 1e-10))
