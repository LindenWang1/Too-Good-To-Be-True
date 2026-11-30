"""Modeling Question: can in-sample traits predict which strategies survive out of sample
better than the in-sample Sharpe alone?

One row per (asset, configuration). "Survive" = Sharpe above zero in the next period, at
a given cost setting (headline costs, or free trading).

Time-honest design. The model is trained ONLY on data from before the out-of-sample start:
the in-sample period is cut in two (A, then B), features come from A and the label from B.
The fitted model is then applied to features from the whole in-sample period (A and B) to
predict out-of-sample survival. So no out-of-sample outcome, from any asset, is ever used
to fit it. (A cross-asset split over the same out-of-sample period would leak that
period's market regime from the training assets into the held-out one.)

Features (all from returns over the feature period, at the target cost setting unless noted):
    sharpe, psr0          annualized Sharpe; probability the true Sharpe is above zero
    vol, max_dd           annualized volatility; maximum drawdown
    exposure              share of bars with a non-zero return (time in the market)
    cost_slope            Sharpe at headline costs minus Sharpe with free trading (cost
                          sensitivity: a measure of turnover that uses no later data)
    neighbor_sharpe/gap   mean Sharpe of the 4 nearest settings of the same family, and the
                          config's lead over them (an isolated peak is an overfitting sign)
    family                one 0/1 column per strategy family
The fitted models see each numeric feature as its rank within the asset (0 to 1), not its raw
value. Feature levels shift with the period (a two-year window has smaller drawdowns than a
four-year one; 2019-20 crypto was calmer than 2021-22), but the question is which strategies
to pick within an asset, and ranks carry that across periods and assets.

Model ladder (each rung must beat the ones before it to earn its place):
    0. naive          score = in-sample Sharpe (what most people do)
    0b. cost only     score = cost slope (prefer the strategies costs hurt least). Not a
                      fitted model: it shows how much of any gain is just "avoid heavy traders"
    1. logistic       standardized features, L2
    2. boosted trees  sklearn HistGradientBoosting, shallow and regularized

Scoring. The question is which strategies to pick WITHIN an asset, so ranking metrics are
computed within each asset and averaged: AUC (does the score rank survivors above the rest?)
and Spearman with the out-of-sample Sharpe. Then the "filter test": in each asset, trade the
top 10% by score; report the median across assets of their mean out-of-sample Sharpe (against
the top 10% by in-sample Sharpe), on how many assets the model's picks beat the naive picks
(sign test), and how often the picks beat simply holding the asset.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as st
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .stats import psr_vec, sharpe_per_period

NUMERIC = ["sharpe", "psr0", "vol", "max_dd", "exposure", "cost_slope", "neighbor_sharpe", "neighbor_gap"]


def _params(config: str) -> np.ndarray:
    """Parse a config name like 'ma_cross(20, 100)' into its numbers [20, 100]."""
    inside = config[config.index("(") + 1: config.rindex(")")]
    return np.array([float(x) for x in inside.split(",") if x.strip()])


def neighbor_stats(df: pd.DataFrame, k: int = 4, col: str = "is_sharpe") -> pd.DataFrame:
    """For each config, the mean `col` (a Sharpe) of its k nearest neighbours in parameter
    space (same asset, same family, params scaled to [0, 1]).
    An isolated peak (high Sharpe, weak neighbours) is a classic overfitting sign."""
    out = []
    for (_, _), g in df.groupby(["asset", "family"]):
        P = np.vstack([_params(c) for c in g.config])
        rng = P.max(0) - P.min(0)
        P = (P - P.min(0)) / np.where(rng > 0, rng, 1)
        D = np.linalg.norm(P[:, None, :] - P[None, :, :], axis=2)
        np.fill_diagonal(D, np.inf)
        idx = np.argsort(D, axis=1)[:, : min(k, len(g) - 1)]
        s = g[col].to_numpy()
        nb = s[idx].mean(1) if idx.shape[1] else np.full(len(g), np.nan)
        out.append(pd.DataFrame({"asset": g.asset.values, "config": g.config.values,
                                 "neighbor_sharpe": nb, "neighbor_gap": s - nb}))
    return pd.concat(out)


def annual_sharpe(R: np.ndarray, ppy: float) -> np.ndarray:
    return sharpe_per_period(R) * np.sqrt(ppy)


def period_features(asset: str, configs, families, R: np.ndarray, R_free: np.ndarray, R_head: np.ndarray,
                    ppy: float) -> pd.DataFrame:
    """Features of every configuration over one period.
    R: per-bar returns at the target setting, shape (configs, bars); R_free / R_head: the same
    configurations and bars with free trading / at headline costs (for the cost slope)."""
    sr = sharpe_per_period(R)
    with np.errstate(all="ignore"):
        sk = np.nan_to_num(st.skew(R, axis=1), nan=0.0)
        ku = np.nan_to_num(st.kurtosis(R, axis=1, fisher=False), nan=3.0)
        psr0 = np.nan_to_num(psr_vec(sr, R.shape[1], sk, ku, 0.0), nan=0.5)
    eq = np.cumprod(1.0 + R, axis=1)
    with np.errstate(all="ignore"):     # a strategy ruined on its first bar has a peak of 0
        max_dd = np.nan_to_num(np.max(1.0 - eq / np.maximum.accumulate(eq, axis=1), axis=1), nan=1.0)
    df = pd.DataFrame({"asset": asset, "config": list(configs), "family": list(families),
                       "sharpe": sr * np.sqrt(ppy), "psr0": psr0, "vol": R.std(axis=1) * np.sqrt(ppy),
                       "max_dd": max_dd, "exposure": (R != 0).mean(axis=1),
                       "cost_slope": annual_sharpe(R_head, ppy) - annual_sharpe(R_free, ppy)})
    return df.merge(neighbor_stats(df, col="sharpe"), on=["asset", "config"])


def _X(df: pd.DataFrame, families: list[str]) -> pd.DataFrame:
    """Feature matrix: each numeric feature as its rank within the asset (0 to 1), plus one
    0/1 column per strategy family."""
    X = df.groupby("asset")[NUMERIC].rank(pct=True).fillna(0.5)
    for f in families:
        X[f"fam_{f}"] = (df.family == f).astype(float)
    return X


# The ladder. A string = no training: the score is that feature column.
MODELS = {
    "naive_is_sharpe": "sharpe",
    "cost_only": "cost_slope",
    "logistic": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000)),
    "boosted_trees": lambda: HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200,
                                                            l2_regularization=1.0, random_state=0),
}


def _auc(y, s) -> float:
    return float(roc_auc_score(y, s)) if len(np.unique(y)) > 1 else np.nan


def _spearman(y, s) -> float:
    if np.ptp(s) == 0 or np.ptp(y) == 0:
        return np.nan
    return float(st.spearmanr(s, y).statistic)


def _within(d: pd.DataFrame, label: str, fn) -> float:
    """Mean of fn(label, score) over assets where it is defined."""
    vals = [fn(g[label].to_numpy(), g.score.to_numpy()) for _, g in d.groupby("asset")]
    vals = [v for v in vals if np.isfinite(v)]
    return float(np.mean(vals)) if vals else np.nan


def evaluate(train: pd.DataFrame, test: pd.DataFrame, top_frac: float = 0.1,
             hold: dict | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Fit every rung on `train` (features from period A, label from period B), score `test`
    (features from the whole in-sample period, label out of sample).

    Both tables need the feature columns plus `survive` (0/1); `test` also needs `oos_sharpe`.
    hold: optional {asset: buy-and-hold out-of-sample Sharpe}, to count picks that beat holding.
    Returns (one row per model, the test table with one score column per model).
    """
    families = sorted(set(train.family) | set(test.family))
    Xtr, Xte = _X(train, families), _X(test, families)
    ytr, yte = train.survive.to_numpy(), test.survive.to_numpy()
    top = f"top{int(round(top_frac * 100))}pct"
    scored, picks_by_model, rows = test.copy(), {}, []
    for name, make in MODELS.items():
        if isinstance(make, str):
            s_tr, s_te = train[make].to_numpy(), test[make].to_numpy()
        elif len(np.unique(ytr)) < 2:
            # Every training row has the same label: nothing to learn, predict the base rate.
            s_tr, s_te = np.full(len(train), ytr.mean()), np.full(len(test), ytr.mean())
        else:
            m = make().fit(Xtr, ytr)
            s_tr, s_te = m.predict_proba(Xtr)[:, 1], m.predict_proba(Xte)[:, 1]
        scored[f"score_{name}"] = s_te
        d = test.assign(score=s_te)
        picks = pd.concat([g.nlargest(max(1, int(round(len(g) * top_frac))), "score") for _, g in d.groupby("asset")])
        picks_by_model[name] = picks.groupby("asset").oos_sharpe.mean()
        beat_hold = (float((picks.oos_sharpe > picks.asset.map(hold)).mean())
                     if hold and picks.asset.isin(list(hold)).all() else np.nan)
        rows.append({"model": name,
                     "train_auc": _within(train.assign(score=s_tr), "survive", _auc),
                     "test_auc": _within(d, "survive", _auc),
                     "test_auc_pooled": _auc(yte, s_te),
                     "spearman_within_asset": _within(d, "oos_sharpe", _spearman),
                     f"{top}_hit_rate": float(picks.survive.mean()),
                     f"{top}_oos_sharpe": float(picks_by_model[name].median()),
                     f"{top}_beat_hold": beat_hold})
    out = pd.DataFrame(rows).set_index("model")
    out["train_test_gap"] = out.train_auc - out.test_auc
    # Per asset: did the model's picks beat the naive picks? (one-sided sign test; ties don't count)
    base = picks_by_model["naive_is_sharpe"]
    for name, p in picks_by_model.items():
        diff = (p - base).dropna()
        wins, n = int((diff > 0).sum()), int((diff != 0).sum())
        out.loc[name, "assets_beating_naive"] = wins
        out.loc[name, "assets_compared"] = n
        out.loc[name, "sign_test_p"] = (st.binomtest(wins, n, 0.5, alternative="greater").pvalue
                                        if name != "naive_is_sharpe" and n else np.nan)
    return out, scored


def logistic_coefficients(train: pd.DataFrame) -> dict:
    """Logistic coefficients (on standardized within-asset ranks) fitted on the training table:
    what the model leans on. Positive = more likely to survive."""
    if train.survive.nunique() < 2:
        return {}
    X = _X(train, sorted(set(train.family)))
    m = MODELS["logistic"]().fit(X, train.survive)
    coef = m[-1].coef_[0]
    return {k: float(v) for k, v in sorted(zip(X.columns, np.round(coef, 3)), key=lambda kv: -abs(kv[1]))}


def log_experiment(path: Path, name: str, results: pd.DataFrame, notes: str = "", **params):
    """Append one line per run, so the deck's 'what helped / what didn't' slide writes itself."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rec = {"time": time.strftime("%Y-%m-%d %H:%M"), "name": name, "notes": notes, "params": params,
           "results": json.loads(results.round(4).to_json(orient="index"))}
    with open(path, "a") as f:
        f.write(json.dumps(rec) + "\n")
