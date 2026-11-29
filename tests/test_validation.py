"""The building blocks of experiments/validation.py: bootstrap, walk-forward, portfolio."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from validation import block_bootstrap_sharpe, equal_weight, walk_forward  # noqa: E402


def test_paired_rows_share_the_same_resamples():
    """Identical rows must give identical bootstrap Sharpes, so a paired difference is exactly 0."""
    r = np.random.default_rng(1).normal(0.001, 0.01, 2000)
    boot = block_bootstrap_sharpe(np.vstack([r, r]), block=20, n_boot=250, ppy=252,
                                  rng=np.random.default_rng(2), chunk=100)
    assert boot.shape == (2, 250)                        # chunks of 100, 100 and 50 add up
    assert np.array_equal(boot[0], boot[1])


def test_range_covers_the_true_sharpe():
    """For independent returns with a known Sharpe, the 95% range contains it and the sample estimate."""
    rng = np.random.default_rng(3)
    true_annual = 1.0
    r = rng.normal(true_annual / np.sqrt(252), 1.0, 252 * 20)          # 20 years of daily returns
    boot = block_bootstrap_sharpe(r, block=21, n_boot=2000, ppy=252, rng=np.random.default_rng(4))[0]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    sample = r.mean() / r.std(ddof=1) * np.sqrt(252)
    assert lo < true_annual < hi and lo < sample < hi
    assert 0.6 < hi - lo < 1.2                           # about 2 x 1.96 / sqrt(20 years) = 0.88


def test_noise_rarely_looks_significant():
    """With no edge, about 5% of 95% ranges should exclude zero (checked loosely: at most 12 of 100)."""
    rng = np.random.default_rng(5)
    excl = 0
    for _ in range(100):
        r = rng.normal(0.0, 1.0, 252 * 4)
        lo, hi = np.percentile(block_bootstrap_sharpe(r, 21, 300, 252, rng)[0], [2.5, 97.5])
        excl += lo > 0 or hi < 0
    assert excl <= 12


def test_walk_forward_picks_on_earlier_years_only():
    """Config A wins in the training years, config B only in the test year. The past winner must be A:
    if the test year leaked into the choice, B would be picked."""
    ts = pd.Series(pd.bdate_range("2019-01-01", "2021-12-31", tz="UTC"))
    year = ts.dt.year.to_numpy()
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 0.01, (2, len(ts)))
    R = noise + np.where(year == 2021, [[-0.002], [0.004]], [[0.002], [-0.002]])
    hold = rng.normal(0, 0.01, len(ts))
    rows = walk_forward("X", R, hold, ts, 252, np.array(["A", "B"]), pd.Timestamp("2021-01-01", tz="UTC"), 2.0)
    assert [r["test_year"] for r in rows] == [2021]      # needs 2 years of training: 2019-2020
    assert rows[0]["winner"] == "A" and not rows[0]["winner_beats_median"] and rows[0]["official_oos"]


def test_equal_weight_uses_common_bars():
    """The portfolio averages only the bars every asset has, and reports how many were dropped."""
    idx = pd.date_range("2023-01-01", periods=4, freq="h", tz="UTC")
    a = pd.Series([0.01, 0.02, 0.03, 0.04], index=idx)
    b = pd.Series([0.03, 0.04, 0.05], index=idx[1:])
    avg, dropped = equal_weight({"a": a, "b": b})
    assert dropped == 1 and np.allclose(avg, [0.025, 0.035, 0.045])
