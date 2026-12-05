"""Modeling Question: can in-sample traits predict which strategies survive out of sample
better than the in-sample Sharpe alone? (The model itself is in bt/survival_model.py.)

Run AFTER `make analyze` (it uses out-of-sample results). For every asset it re-runs all
182 configurations at headline costs and with free trading, on real prices and on the main
study's shuffled-price placebo (same seed), and builds two tables per cost setting:

    train   features from period A, label = Sharpe above zero in period B
    test    features from the whole in-sample period (A + B), label = out of sample

A and B split the in-sample period at a fixed date (crypto 2021-01-01, ETFs 2011-07-01), so
every training label comes from before the out-of-sample start. Assets with less than a
year in A or in B are left out of training but still predicted. The model ladder is fitted
on `train` and scored on `test`; the placebo shows how much a model "finds" in data with no
real predictability (for example, that cheap strategies lose less to costs). Each asset's
spread is measured on its whole in-sample period, as in the sweep: a cost parameter of a
few basis points at most, not a signal. Buy-and-hold comes from the main study's own
function (oos_analysis.oos_buy_and_hold), so its numbers match Core Part 2 exactly.

With --placebo N (N > 1), the placebo rows pool all N shuffled copies, and
model_summary.json also fits and scores the ladder on each copy alone and keeps the range
across copies ("placebo_<setting>_by_copy"), to show how much the placebo baseline moves from
one shuffle to the next. Copy 0 alone is exactly the one-copy run's placebo.

Writes, in results/<run>/:
  model_results.csv       one row per (data, cost setting, model)
  model_predictions.csv   every out-of-sample prediction, for checking
  model_summary.json      every number quoted in notes/results.md
and figures/<run>_model.png; appends to results/experiment_log.jsonl.

    python experiments/train_survival_model.py --market crypto --long-only
    python experiments/train_survival_model.py --market etf
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from bt import engine_cpp  # noqa: E402
from bt import plotstyle as ps  # noqa: E402
from bt.config import FAMILY_NAMES  # noqa: E402
from bt.costs import spread_for_asset  # noqa: E402
from bt.data import market_files, read_bars, to_arrays  # noqa: E402
from bt.grids import realism_grid, strategy_grid  # noqa: E402
from bt.markets import MARKETS  # noqa: E402
from bt.paths import figures_dir, results_dir  # noqa: E402
from bt.stats import block_shuffle_bars  # noqa: E402
from bt.survival_model import (annual_sharpe, evaluate, log_experiment, logistic_coefficients,  # noqa: E402
                               period_features)
from oos_analysis import oos_buy_and_hold  # noqa: E402  (the main study's own buy-and-hold numbers)

FREE = "fee0_none_lat0"                                     # free trading: the zero setting of realism_grid
CUT = {"crypto": "2021-01-01", "etf": "2011-07-01"}         # splits the in-sample period into A and B
TARGETS = ("headline", "free_trading")
COPY_STATS = ("train_auc", "test_auc", "oos_sharpe", "assets_beating_naive", "assets_compared")  # spread per copy


def tables(asset, names, fams, bars, split, mid, ex_head, ex_free, ppy, min_bars):
    """Train and test rows for one asset (real or shuffled bars), for both cost settings."""
    _, R_head = engine_cpp.sweep(bars["open"], bars["close"], bars["volume"], *ex_head, return_series=True)
    _, R_free = engine_cpp.sweep(bars["open"], bars["close"], bars["volume"], *ex_free, return_series=True)
    # R[:, j] is the return INTO bar j + 1: in-sample = [:split - 1], out of sample = [split - 1:].
    A, B, IS, OOS = slice(0, mid - 1), slice(mid - 1, split - 1), slice(0, split - 1), slice(split - 1, None)
    out = {}
    for key, R in (("headline", R_head), ("free_trading", R_free)):
        train = None
        if mid - 1 >= min_bars and split - mid >= min_bars:
            train = period_features(asset, names, fams, R[:, A], R_free[:, A], R_head[:, A], ppy)
            train["label_sharpe"] = annual_sharpe(R[:, B], ppy)
            train["survive"] = (train.label_sharpe > 0).astype(int)
        test = period_features(asset, names, fams, R[:, IS], R_free[:, IS], R_head[:, IS], ppy)
        test["oos_sharpe"] = annual_sharpe(R[:, OOS], ppy)
        test["survive"] = (test.oos_sharpe > 0).astype(int)
        out[key] = (train, test)
    return out


def chart(run: str, res: pd.DataFrame, hold: float, top: str, path: Path):
    """Out-of-sample Sharpe of each rung's top picks, at headline costs and with free trading."""
    labels = {"naive_is_sharpe": "In-sample Sharpe\n(naive)", "cost_only": "Cost sensitivity\nonly",
              "logistic": "Logistic\nregression", "boosted_trees": "Boosted\ntrees"}
    real = res[res.data == "real"]
    x = np.arange(len(labels))
    fig, ax = ps.figure(11.4, 6.0)
    ax.axhline(0, color=ps.GRID, lw=1)
    ax.axhline(hold, color=ps.INK, ls="--", lw=1.6, label=f"Buy and hold, median asset ({hold:.2f})", zorder=1)
    allv = [hold, 0.0]
    for i, (key, color, name) in enumerate((("headline", ps.BLUE, "Headline costs"),
                                            ("free_trading", ps.ORANGE, "Free trading"))):
        v = real[real.target == key].set_index("model").loc[list(labels), f"{top}_oos_sharpe"].to_numpy()
        allv += list(v)
        bars = ax.bar(x + (i - 0.5) * 0.36, v, width=0.36, color=color, label=name, zorder=2)
        for b, val in zip(bars, v):
            ax.annotate(f"{val:.2f}", (b.get_x() + b.get_width() / 2, val), xytext=(0, 4 if val >= 0 else -4),
                        textcoords="offset points", ha="center", va="bottom" if val >= 0 else "top",
                        fontsize=12, color=ps.INK, zorder=3, bbox=dict(facecolor=ps.BG, edgecolor="none", pad=0.5))
    lo, hi = min(allv), max(allv)
    pad = 0.15 * (hi - lo if hi > lo else 1.0)
    ax.set_ylim(lo - (pad if lo < 0 else 0), hi + pad)
    ax.set_xticks(x, list(labels.values()))
    ax.set_ylabel("Out-of-sample Sharpe, top 10% picks\n(median of assets)")
    ax.set_title(f"Can a model pick the survivors? ({run})", loc="left", color=ps.INK)
    ax.legend(frameon=False, fontsize=11, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.16))
    ps.save(fig, path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--market", choices=MARKETS, required=True)
    ap.add_argument("--long-only", action="store_true")
    ap.add_argument("--impact-k", type=float, default=0.5)
    ap.add_argument("--placebo", type=int, default=1, help="shuffled copies per asset (control)")
    ap.add_argument("--top-frac", type=float, default=0.1)
    ap.add_argument("--min-period-years", type=float, default=1.0, help="minimum length of A and of B")
    ap.add_argument("--grid-step", type=int, default=1, help="keep every n-th configuration (quick tests only)")
    ap.add_argument("--notes", default="")
    a = ap.parse_args()

    cfg = MARKETS[a.market]
    ppy = cfg["ppy"]
    run = a.market + ("_long_only" if a.long_only else "")
    grid = strategy_grid(a.grid_step)
    names = [s.name for s in grid]
    fams = [FAMILY_NAMES[s.family] for s in grid]
    oos_start, cut = pd.Timestamp(cfg["oos_start"], tz="UTC"), pd.Timestamp(CUT[a.market], tz="UTC")
    min_bars = int(a.min_period_years * ppy)

    rows = {(d, t): {"train": [], "test": []} for d in ("real", "placebo") for t in TARGETS}
    by_copy = {(t, k): {"train": [], "test": []} for t in TARGETS for k in range(a.placebo)}
    predicted, trained_assets = [], []
    for path in market_files(a.market):
        asset = path.stem
        df = read_bars(path)
        bars = to_arrays(df)
        split, mid = int((df.ts < oos_start).sum()), int((df.ts < cut).sum())
        if split < min_bars or len(df) - split < 50:
            print(f"{asset}: skipped (too little history)")
            continue
        hs = spread_for_asset(cfg, bars, until=split, asset=asset)["half_spread_bps"]   # same model as the sweep
        realism = dict(realism_grid(hs, a.impact_k, long_only=a.long_only))
        ex_head, ex_free = (grid, realism[cfg["headline"]], ppy), (grid, realism[FREE], ppy)
        data = {"real": [tables(asset, names, fams, bars, split, mid, ex_head, ex_free, ppy, min_bars)]}
        data["placebo"] = []
        for k in range(a.placebo):        # the main study's shuffled copies (same seeds and blocks)
            o, cl, v = block_shuffle_bars(bars["open"], bars["close"], bars["volume"], block=cfg["shuffle_block"],
                                          rng=np.random.default_rng(k), split=split)
            data["placebo"].append(tables(f"{asset}__placebo{k}", names, fams, {"open": o, "close": cl, "volume": v},
                                          split, mid, ex_head, ex_free, ppy, min_bars))
        for d, copies in data.items():
            for tb in copies:
                for t in TARGETS:
                    train, test = tb[t]
                    if train is not None:
                        rows[(d, t)]["train"].append(train)
                    rows[(d, t)]["test"].append(test)
        for k, tb in enumerate(data["placebo"]):
            for t in TARGETS:
                train, test = tb[t]
                if train is not None:
                    by_copy[(t, k)]["train"].append(train)
                by_copy[(t, k)]["test"].append(test)
        predicted.append(asset)
        if data["real"][0]["headline"][0] is not None:
            trained_assets.append(asset)
        print(f"{asset}: tables built" + ("" if asset in trained_assets else " (prediction only: A or B too short)"))

    if not trained_assets:
        sys.exit("no asset has a long enough in-sample period: run `make data snapshot` first")
    out = results_dir() / run
    out.mkdir(parents=True, exist_ok=True)
    top = f"top{int(round(a.top_frac * 100))}pct"
    hold = oos_buy_and_hold(a.market, predicted)
    hold_med = float(np.median(list(hold.values())))
    summary = {"run": run, "n_configs": len(grid), "split_date": CUT[a.market], "oos_start": cfg["oos_start"],
               "trained_assets": trained_assets, "predicted_assets": predicted, "top_frac": a.top_frac,
               "placebo_copies": a.placebo, "buy_and_hold_median_oos_sharpe": round(hold_med, 3)}
    all_res, all_pred = [], []
    for (d, t), r in rows.items():
        if d == "placebo" and not a.placebo:
            continue
        train, test = pd.concat(r["train"], ignore_index=True), pd.concat(r["test"], ignore_index=True)
        res, scored = evaluate(train, test, a.top_frac, hold=hold if d == "real" else None)
        all_res.append(res.reset_index().assign(data=d, target=t))
        all_pred.append(scored.assign(data=d, target=t))
        summary[f"{d}_{t}"] = {"train_rows": len(train), "test_rows": len(test),
                               "train_base_rate": round(float(train.survive.mean()), 3),
                               "test_base_rate": round(float(test.survive.mean()), 3),
                               "results": json.loads(res.round(3).to_json(orient="index"))}
        if d == "real":
            summary[f"{d}_{t}"]["logistic_coefficients"] = logistic_coefficients(train)
            log_experiment(results_dir() / "experiment_log.jsonl", f"survival_{run}_{t}", res, notes=a.notes,
                           target=t, split_date=CUT[a.market], top_frac=a.top_frac)
        label = f"{run}, {t.replace('_', ' ')}, {'real prices' if d == 'real' else 'PLACEBO (shuffled prices)'}"
        print(f"\n=== {label} ===")
        print(f"Train: {len(train):,} rows (features before {CUT[a.market]}, label after; {train.survive.mean():.0%} "
              f"survive). Test: {len(test):,} rows (features: whole in-sample period; label: out of sample; "
              f"{test.survive.mean():.0%} survive).")
        short = {"train_auc": "auc_train", "test_auc": "auc_test", "spearman_within_asset": "rho_test", f"{top}_hit_rate": "top_hit", f"{top}_oos_sharpe": "top_sharpe",
                 f"{top}_beat_hold": "top_beat_hold", "assets_beating_naive": "beat_naive", "assets_compared": "of",
                 "sign_test_p": "p"}
        table = res[list(short)].rename(columns=short).round(3)
        table[["beat_naive", "of"]] = table[["beat_naive", "of"]].astype(int)
        with pd.option_context("display.width", 200, "display.max_columns", 20):
            print(table.to_string())
        if d == "real":
            coef = summary[f"{d}_{t}"]["logistic_coefficients"]
            print("Logistic coefficients (on within-asset ranks; + = more likely to survive): "
                  + ", ".join(f"{k} {v:+.2f}" for k, v in list(coef.items())[:6]))

    if a.placebo > 1:
        for t in TARGETS:
            per = []
            for k in range(a.placebo):
                r = by_copy[(t, k)]
                res, _ = evaluate(pd.concat(r["train"], ignore_index=True), pd.concat(r["test"], ignore_index=True),
                                  a.top_frac)
                per.append(res.rename(columns={f"{top}_oos_sharpe": "oos_sharpe"}))
            spread = {m: {c: {"values": [round(float(p.loc[m, c]), 3) for p in per],
                              "min": round(float(min(p.loc[m, c] for p in per)), 3),
                              "median": round(float(np.median([p.loc[m, c] for p in per])), 3),
                              "max": round(float(max(p.loc[m, c] for p in per)), 3)} for c in COPY_STATS}
                      for m in per[0].index}
            summary[f"placebo_{t}_by_copy"] = {"copies": a.placebo, "results": spread}
            print(f"\n=== {run}, {t.replace('_', ' ')}, PLACEBO: each of the {a.placebo} copies alone "
                  f"(min-max, median) ===")
            for m, v in spread.items():
                print(f"{m:>16}: test AUC {v['test_auc']['min']:.3f}-{v['test_auc']['max']:.3f} "
                      f"({v['test_auc']['median']:.3f}); top-{a.top_frac:.0%} Sharpe "
                      f"{v['oos_sharpe']['min']:.2f}-{v['oos_sharpe']['max']:.2f} ({v['oos_sharpe']['median']:.2f}); "
                      f"beat naive on {v['assets_beating_naive']['min']:.0f}-{v['assets_beating_naive']['max']:.0f} "
                      f"of {v['assets_compared']['max']:.0f}")

    res_all = pd.concat(all_res, ignore_index=True)
    res_all.to_csv(out / "model_results.csv", index=False)
    pd.concat(all_pred, ignore_index=True).to_csv(out / "model_predictions.csv", index=False)
    (out / "model_summary.json").write_text(json.dumps(summary, indent=2))
    print(f"\nBuy-and-hold, median asset, out of sample: {hold_med:.3f}")
    print("Columns (ranking metrics are within each asset, then averaged): auc_train = how well the score ranked "
          "period-B survival from period-A features (for fitted models this is their fit, so a big gap to auc_test "
          "means overfitting); auc_test = the same out of sample (0.5 = no better than chance); rho_test = rank "
          f"correlation with the out-of-sample Sharpe; top_* = the top {a.top_frac:.0%} per asset by score: share "
          "surviving, median across assets of their mean out-of-sample Sharpe, share beating buy-and-hold; "
          "beat_naive of = assets where those picks beat the naive picks (p = one-sided sign test).")
    chart(run, res_all, hold_med, top, figures_dir() / f"{run}_model.png")
    print(f"saved {out}/model_results.csv, model_predictions.csv, model_summary.json and figures/{run}_model.png")


if __name__ == "__main__":
    main()
