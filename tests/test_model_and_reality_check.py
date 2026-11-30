import numpy as np
import pandas as pd
import pytest

from bt import engine_cpp
from bt.config import ExecConfig, StrategyConfig, TSMOM
from bt.metrics import summarize
from bt.reality_check import reality_check
from bt.survival_model import evaluate, neighbor_stats, period_features
from bt.synthetic import make_bars


def test_break_even_fee_roughly_zeroes_the_sharpe():
    b = make_bars(n=20000, seed=11, ar1=0.05)
    s = StrategyConfig(TSMOM, (5, 1))
    free = engine_cpp.run_backtest(b["open"], b["close"], b["volume"], s, ExecConfig())
    m = summarize(free.equity, free.turnover, free.n_trades, 8760)
    r = free.equity[1:] / free.equity[:-1] - 1
    vol = r.std(ddof=1) * np.sqrt(8760)
    rc = reality_check(m["sharpe"], years=len(r) / 8760, periods_per_year=8760,
                       ann_vol=vol, ann_turnover=m["ann_turnover"])
    assert m["sharpe"] > 1.0
    paid = engine_cpp.run_backtest(b["open"], b["close"], b["volume"], s,
                                   ExecConfig(fee_bps=rc["break_even_fee_bps"]))
    m2 = summarize(paid.equity, paid.turnover, paid.n_trades, 8760)
    assert abs(m2["sharpe"]) < 0.25 * m["sharpe"]


def test_more_trials_lower_dsr():
    a = reality_check(1.5, years=3, periods_per_year=252, n_trials=1)
    b = reality_check(1.5, years=3, periods_per_year=252, n_trials=1000)
    assert a["dsr"] == pytest.approx(a["psr"])
    assert b["dsr"] < a["dsr"] and b["luck_sharpe_ann"] > 1.0


def _fake_tables(n_assets=6, seed=0):
    """Train/test tables where survival depends on cost sensitivity, not on the in-sample Sharpe."""
    rng = np.random.default_rng(seed)
    def one(asset, label_name):
        n = 60
        fam = np.where(np.arange(n) % 2 == 0, "tsmom", "ma_cross")
        cost = rng.uniform(-1.5, 0.0, n)                 # cost_slope: more negative = trades more
        df = pd.DataFrame({"asset": asset, "config": [f"{f}({i}, 1)" for i, f in enumerate(fam)], "family": fam,
                           "sharpe": rng.normal(0, 1, n), "psr0": 0.5, "vol": 0.2, "max_dd": 0.3, "exposure": 0.5,
                           "cost_slope": cost, "neighbor_sharpe": 0.0, "neighbor_gap": 0.0})
        later = 1.5 * (cost + 0.75) + rng.normal(0, 0.3, n)
        df[label_name] = later
        df["survive"] = (later > 0).astype(int)
        return df
    train = pd.concat([one(f"A{i}", "label_sharpe") for i in range(n_assets)], ignore_index=True)
    test = pd.concat([one(f"A{i}", "oos_sharpe") for i in range(n_assets)], ignore_index=True)
    return train, test


def test_model_ladder_finds_a_planted_signal():
    """Survival here depends only on cost sensitivity: the models should beat the naive in-sample Sharpe."""
    train, test = _fake_tables()
    res, scored = evaluate(train, test)
    assert set(res.index) == {"naive_is_sharpe", "cost_only", "logistic", "boosted_trees"}
    assert abs(res.loc["naive_is_sharpe", "test_auc"] - 0.5) < 0.15          # Sharpe carries no signal here
    assert res.loc["logistic", "test_auc"] > 0.85
    assert res.loc["logistic", "top10pct_oos_sharpe"] > res.loc["naive_is_sharpe", "top10pct_oos_sharpe"]
    assert res.loc["logistic", "assets_beating_naive"] >= 5
    assert {"score_naive_is_sharpe", "score_logistic", "score_boosted_trees"} <= set(scored.columns)


def test_scores_never_use_out_of_sample_labels():
    """Shuffling the out-of-sample labels must not change a single prediction: the models are fitted
    on the training table only."""
    train, test = _fake_tables(seed=1)
    _, a = evaluate(train, test)
    shuffled = test.assign(oos_sharpe=np.random.default_rng(2).permutation(test.oos_sharpe.to_numpy()))
    shuffled["survive"] = (shuffled.oos_sharpe > 0).astype(int)
    _, b = evaluate(train, shuffled)
    for c in ("score_naive_is_sharpe", "score_cost_only", "score_logistic", "score_boosted_trees"):
        assert np.array_equal(a[c].to_numpy(), b[c].to_numpy())


def test_period_features_on_known_returns():
    """A strategy that never trades has zero Sharpe, exposure and drawdown; a steadily rising one has
    a positive Sharpe and no drawdown; costs show up as a negative cost slope."""
    n = 500
    flat = np.zeros(n)
    rising = 0.001 + 0.0001 * np.sin(np.arange(n))
    R = np.vstack([flat, rising])
    R_head = R - np.array([[0.0], [0.0005]])             # costs only hit the strategy that trades
    f = period_features("X", ["tsmom(1, 1)", "tsmom(2, 1)"], ["tsmom", "tsmom"], R, R, R_head, 252)
    flat_row, rise_row = f.iloc[0], f.iloc[1]
    assert flat_row.sharpe == 0 and flat_row.exposure == 0 and flat_row.max_dd == 0
    assert rise_row.sharpe > 10 and rise_row.max_dd == 0 and rise_row.exposure == 1
    assert rise_row.cost_slope < 0 and flat_row.cost_slope == 0


def test_neighbors_flag_isolated_peaks():
    df = pd.DataFrame({"asset": "A", "family": "f",
                       "config": [f"f({i}, 0)" for i in range(6)],
                       "is_sharpe": [0, 0, 0, 3.0, 0, 0]})
    nb = neighbor_stats(df).set_index("config")
    assert nb.loc["f(3, 0)", "neighbor_gap"] > 2.5


def test_js_matches_python():
    """site/reality_check.js must give the same numbers as bt/reality_check.py."""
    import json
    import shutil
    import subprocess
    from pathlib import Path

    node = shutil.which("node")
    if node is None:
        pytest.skip("node not installed")
    js = Path(__file__).resolve().parents[1] / "site" / "reality_check.js"
    cases = [[1.5, 3, 252, 1, 0.2, 4], [1.5, 3, 252, 1000, 0.2, 4], [2.2, 2, 8760, 182, 0.6, 40]]
    script = (f"const {{realityCheck}} = require({json.dumps(str(js))});"
              f"console.log(JSON.stringify({json.dumps(cases)}.map(c => realityCheck({{sharpeAnn:c[0], years:c[1],"
              f" periodsPerYear:c[2], nTrials:c[3], annVol:c[4], annTurnover:c[5]}}))));")
    out = json.loads(subprocess.run([node, "-e", script], capture_output=True, text=True, check=True).stdout)
    for c, j in zip(cases, out):
        p = reality_check(c[0], c[1], c[2], n_trials=c[3], ann_vol=c[4], ann_turnover=c[5])
        assert j["psr"] == pytest.approx(p["psr"], abs=1e-6)
        assert j["dsr"] == pytest.approx(p["dsr"], abs=1e-6)
        assert j["luckSharpeAnn"] == pytest.approx(p["luck_sharpe_ann"], rel=1e-6)


def test_model_features_are_ranks_within_asset():
    """Two assets whose features differ only in scale (a calm and a wild period) look the same to the model."""
    from bt.survival_model import NUMERIC, _X
    base = pd.DataFrame({c: np.arange(5, dtype=float) for c in NUMERIC})
    calm = base.assign(asset="calm", family="tsmom")
    wild = (base * 10 - 3).assign(asset="wild", family="tsmom")
    X = _X(pd.concat([calm, wild], ignore_index=True), ["tsmom"])
    assert np.array_equal(X.iloc[:5].to_numpy(), X.iloc[5:].to_numpy())
    assert X[NUMERIC].min().min() > 0 and X[NUMERIC].max().max() == 1
