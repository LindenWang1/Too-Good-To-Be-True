"""Validation beyond the single split: walk-forward selection and bootstrap ranges.

Run AFTER `make analyze`: it uses out-of-sample data, which is unsealed by then. It adds
no stage or threshold to the main study; it asks how much the main study's answer depends
on its single split and on chance. Every check runs twice per asset, at the market's
headline cost setting and with free trading, because the main study found that costs,
not skill, decide most outcomes.

1. Walk-forward (does picking the past winner pay, year after year?). For each test year
   Y, pick the configuration with the best Sharpe on ALL data before Y (expanding window,
   at least 2 years), then score it in Y against:
     - the typical configuration (median of all configurations in Y),
     - its rank among all configurations in Y (0.5 = no better than a random pick),
     - buy-and-hold of the same asset in Y (no costs).
   A one-sided sign test asks whether the winner beat the typical configuration more
   often than a coin flip. Assets in the same year move together, so the test is also
   done with whole years as the unit (more conservative).
   Placebo control: the same walk-forward on block-shuffled prices (the main study's
   placebo, same seed), where no real predictability exists. At headline costs a past
   winner can beat the typical configuration for a reason that isn't skill: it tends to
   trade little, and heavy traders lose to costs every year. The placebo measures how
   much of the "beats the typical configuration" share that alone produces.

2. Block bootstrap (could the out-of-sample result be luck?). For each asset's in-sample
   winner (picked before the official out-of-sample start, as in the main study),
   resample its out-of-sample returns in blocks (keeping volatility clusters) 2,000 times
   for a 95% range of its annualized Sharpe. The same resampled blocks are applied to
   buy-and-hold (a paired bootstrap), giving a 95% range for winner minus buy-and-hold.
   With 10-20 assets, about 1 range in 20 excludes zero by luck alone, so the placebo's
   count is reported too.
   Portfolio: one combined answer that avoids picking the best asset. Trade every
   asset's in-sample winner with equal weight (and hold every asset with equal weight)
   over the common out-of-sample bars, and bootstrap that pair. Both sides are
   rebalanced to equal weights every bar with no charge for it, so the comparison is
   like for like; each winner's own trading costs are already in its returns. The range is shown for
   half, the default and double the block length, to show it doesn't hinge on that choice.

Notes: positions carry across year boundaries, as in live trading. Each asset's spread is
estimated from its in-sample data (as in the sweep), so early walk-forward years use a
spread measured partly on later in-sample years; it is a cost parameter (about 1 bp),
not a trading signal.

With --placebo N (N > 1), the placebo numbers above pool all N shuffled copies, and
validation_summary.json also holds each copy's own numbers and their range ("by_copy",
"range"), to show how much the placebo baseline moves from one shuffle to the next. Each
copy has its own random generator, so copy 0 reproduces the one-copy run exactly.

Writes, in results/<run>/:
  validation_walkforward.csv   one row per (cost setting, asset, test year), real data
  validation_bootstrap.csv     one row per (cost setting, asset), real data
  validation_summary.json      every number quoted in notes/results.md
and figures/<run>_walkforward.png.

    python experiments/validation.py --market crypto --long-only
    python experiments/validation.py --market etf
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bt import engine_cpp  # noqa: E402
from bt import plotstyle as ps  # noqa: E402
from bt.costs import spread_for_asset  # noqa: E402
from bt.data import market_files, read_bars, to_arrays  # noqa: E402
from bt.grids import realism_grid, strategy_grid  # noqa: E402
from bt.markets import MARKETS  # noqa: E402
from bt.paths import figures_dir, results_dir  # noqa: E402
from bt.stats import block_shuffle_bars, sharpe_per_period  # noqa: E402

# Bootstrap block length in bars: about a week of hours for crypto, a month of days for ETFs.
BLOCK = {"crypto": 168, "etf": 21}
BLOCK_SCALES = (0.5, 1.0, 2.0)   # sensitivity of the portfolio range to the block length
FREE = "fee0_none_lat0"          # free trading: the zero setting of realism_grid


def _r3(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 3)


def block_bootstrap_sharpe(series: np.ndarray, block: int, n_boot: int, ppy: float, rng,
                           chunk: int = 100) -> np.ndarray:
    """Annualized Sharpe of n_boot moving-block resamples of each row of `series`
    (shape (k, n), or one series of length n). Every row uses the SAME resampled
    blocks (a paired bootstrap), so differences between rows are fair.
    Returns shape (k, n_boot). Works in chunks to keep memory small on hourly data."""
    series = np.atleast_2d(np.asarray(series, dtype=float))
    n = series.shape[1]
    block = int(min(max(block, 1), n))
    n_blocks = int(np.ceil(n / block))
    out = []
    for start in range(0, n_boot, chunk):
        m = min(chunk, n_boot - start)
        starts = rng.integers(0, n - block + 1, size=(m, n_blocks))
        idx = (starts[:, :, None] + np.arange(block)).reshape(m, -1)[:, :n]
        out.append(sharpe_per_period(series[:, idx]) * np.sqrt(ppy))     # (k, m)
    return np.concatenate(out, axis=1)


def paired_ranges(strat: np.ndarray, hold: np.ndarray, block: int, n_boot: int, ppy: float, rng) -> dict:
    """Sharpe of the strategy and of buy-and-hold, with 95% ranges for the strategy's
    Sharpe and for strategy minus buy-and-hold (same resampled blocks for both)."""
    boot = block_bootstrap_sharpe(np.vstack([strat, hold]), block, n_boot, ppy, rng)
    lo, hi = np.percentile(boot[0], [2.5, 97.5])
    dlo, dhi = np.percentile(boot[0] - boot[1], [2.5, 97.5])
    return {"sharpe": float(sharpe_per_period(strat) * np.sqrt(ppy)),
            "hold_sharpe": float(sharpe_per_period(hold) * np.sqrt(ppy)),
            "ci_low": float(lo), "ci_high": float(hi), "diff_ci_low": float(dlo), "diff_ci_high": float(dhi)}


def walk_forward(asset: str, R: np.ndarray, hold: np.ndarray, ts: pd.Series, ppy: float, names: np.ndarray,
                 cut: pd.Timestamp, min_train_years: float) -> list[dict]:
    """One row per test year. R: (configs, bars - 1) per-bar returns; hold: buy-and-hold
    per-bar returns with the same alignment; ts: the timestamp of the bar each return is INTO."""
    rows = []
    years = ts.dt.year.to_numpy()
    for year in np.unique(years):
        train = (ts < pd.Timestamp(f"{year}-01-01", tz="UTC")).to_numpy()
        test = years == year
        if train.sum() / ppy < min_train_years or test.sum() < ppy / 4:
            continue
        best = int(np.argmax(sharpe_per_period(R[:, train])))      # chosen on earlier years only
        sr_test = sharpe_per_period(R[:, test]) * np.sqrt(ppy)
        hold_sr = float(sharpe_per_period(hold[test]) * np.sqrt(ppy))
        typical = float(np.median(sr_test))
        rows.append({"asset": asset, "test_year": int(year), "winner": names[best],
                     "winner_test_sharpe": float(sr_test[best]), "median_config_test_sharpe": typical,
                     "hold_test_sharpe": hold_sr,
                     "winner_percentile": float((sr_test < sr_test[best]).mean()),   # share of configs it beat
                     "winner_beats_median": bool(sr_test[best] > typical),
                     "winner_beats_hold": bool(sr_test[best] > hold_sr),
                     "winner_positive": bool(sr_test[best] > 0),
                     "official_oos": bool(year >= cut.year)})
    return rows


def bootstrap_winner(asset: str, R: np.ndarray, hold: np.ndarray, split: int, ppy: float, names: np.ndarray,
                     block: int, n_boot: int, rng) -> tuple[dict, int]:
    """Bootstrap the in-sample winner (same split as the main study) against buy-and-hold.
    Returns the row and the winner's index."""
    ins, oos = R[:, : split - 1], R[:, split - 1:]
    best = int(np.argmax(sharpe_per_period(ins)))
    p = paired_ranges(oos[best], hold[split - 1:], block, n_boot, ppy, rng)
    return {"asset": asset, "winner": names[best],
            "is_sharpe": float(sharpe_per_period(ins[best]) * np.sqrt(ppy)),
            "oos_sharpe": p["sharpe"], "oos_ci_low": p["ci_low"], "oos_ci_high": p["ci_high"],
            "ci_excludes_zero": bool(p["ci_low"] > 0 or p["ci_high"] < 0),
            "hold_oos_sharpe": p["hold_sharpe"], "diff_ci_low": p["diff_ci_low"], "diff_ci_high": p["diff_ci_high"],
            "beats_hold_clearly": bool(p["diff_ci_low"] > 0),
            "trails_hold_clearly": bool(p["diff_ci_high"] < 0)}, best


def equal_weight(series: dict[str, pd.Series]) -> tuple[pd.Series, int]:
    """Equal-weight average of per-bar returns over the bars every asset has (rebalanced each bar).
    Returns the average and the number of bars dropped because some asset was missing."""
    df = pd.concat(series, axis=1)
    kept = df.dropna(how="any")
    return kept.mean(axis=1), len(df) - len(kept)


def walkforward_summary(wf: pd.DataFrame) -> dict:
    k, n = int(wf.winner_beats_median.sum()), len(wf)
    by_year = wf.groupby("test_year").winner_percentile.mean()
    ky, ny = int((by_year > 0.5).sum()), len(by_year)
    oos = wf[wf.official_oos]
    return {
        "asset_years": n, "first_test_year": int(wf.test_year.min()), "last_test_year": int(wf.test_year.max()),
        "share_beating_typical": _r3(k / n),
        "sign_test_p": _r3(st.binomtest(k, n, 0.5, alternative="greater").pvalue),
        "mean_winner_percentile": _r3(wf.winner_percentile.mean()),
        "years_winner_above_middle": ky, "years": ny,
        "year_sign_test_p": _r3(st.binomtest(ky, ny, 0.5, alternative="greater").pvalue),
        "share_beating_hold": _r3(wf.winner_beats_hold.mean()),
        "share_positive": _r3(wf.winner_positive.mean()),
        "official_oos_years": {"asset_years": len(oos),
                               "share_beating_typical": _r3(oos.winner_beats_median.mean()) if len(oos) else None,
                               "share_beating_hold": _r3(oos.winner_beats_hold.mean()) if len(oos) else None},
        "median_winner_sharpe": _r3(wf.winner_test_sharpe.median()),
        "median_typical_sharpe": _r3(wf.median_config_test_sharpe.median()),
        "median_hold_sharpe": _r3(wf.hold_test_sharpe.median())}


def bootstrap_summary(bs: pd.DataFrame) -> dict:
    return {"assets": len(bs), "ci_excludes_zero": int(bs.ci_excludes_zero.sum()),
            "ci_above_zero": int((bs.oos_ci_low > 0).sum()),
            "beats_hold_clearly": int(bs.beats_hold_clearly.sum()),
            "trails_hold_clearly": int(bs.trails_hold_clearly.sum()),
            "median_oos_sharpe": _r3(bs.oos_sharpe.median()),
            "median_ci_width": _r3((bs.oos_ci_high - bs.oos_ci_low).median())}


def portfolio_summary(strat: dict, hold: dict, block: int, n_boot: int, ppy: float, rng) -> dict:
    """Equal-weight portfolio of every asset's in-sample winner vs. equal-weight buy-and-hold,
    bootstrapped at half, the default and double the block length."""
    s, dropped = equal_weight(strat)
    h, _ = equal_weight(hold)
    pair = pd.concat([s, h], axis=1).dropna().to_numpy().T
    out = {"assets": len(strat), "bars": int(pair.shape[1]), "bars_dropped": int(dropped), "by_block": {}}
    for scale in BLOCK_SCALES:
        b = max(1, int(round(block * scale)))
        p = paired_ranges(pair[0], pair[1], b, n_boot, ppy, rng)
        out["by_block"][str(b)] = {k: _r3(v) for k, v in p.items() if k not in ("sharpe", "hold_sharpe")}
        if scale == 1.0:
            out.update({k: _r3(v) for k, v in p.items()})
    return out


# The placebo numbers whose spread across shuffled copies is reported.
COPY_STATS = {"walkforward": ("share_beating_typical", "mean_winner_percentile", "share_beating_hold"),
              "bootstrap": ("ci_excludes_zero", "beats_hold_clearly", "trails_hold_clearly")}


def placebo_by_copy(wf: pd.DataFrame, bs: pd.DataFrame) -> tuple[list[dict], dict]:
    """Each shuffled copy's own walk-forward and bootstrap numbers, and their range
    (min, median, max) across copies. wf and bs carry a `copy` column."""
    rows = []
    for k in sorted(wf["copy"].unique()):
        w = walkforward_summary(wf[wf["copy"] == k])
        b = bootstrap_summary(bs[bs["copy"] == k])
        rows.append({"copy": int(k), "walkforward": {f: w[f] for f in COPY_STATS["walkforward"]},
                     "bootstrap": {f: b[f] for f in COPY_STATS["bootstrap"]}})
    spread = {part: {f: {"min": _r3(min(r[part][f] for r in rows)),
                         "median": _r3(float(np.median([r[part][f] for r in rows]))),
                         "max": _r3(max(r[part][f] for r in rows))} for f in fields}
              for part, fields in COPY_STATS.items()}
    return rows, spread


def report(run: str, key: str, s: dict, wf: pd.DataFrame, bs: pd.DataFrame, details_line: str):
    w, b, pf, pl = s["walkforward"], s["bootstrap"], s["portfolio"], s.get("placebo")
    by_year = wf.groupby("test_year").agg(assets=("asset", "size"),
                                          winner=("winner_test_sharpe", "median"),
                                          typical=("median_config_test_sharpe", "median"),
                                          hold=("hold_test_sharpe", "median"),
                                          winner_rank=("winner_percentile", "mean"),
                                          beat_typical=("winner_beats_median", "mean"),
                                          beat_hold=("winner_beats_hold", "mean"))
    print(f"\n=== {run}, {key.replace('_', ' ')} ({s['setting']}) ===")
    print("Walk-forward by test year (Sharpe = median of assets; winner_rank 0.5 = random pick):")
    print(by_year.round(2).to_string())
    print(f"Past winner beat the typical configuration in {w['share_beating_typical']:.0%} of {w['asset_years']} "
          f"asset-years (coin flip 50%; sign test p = {w['sign_test_p']:.3f}); average rank "
          f"{w['mean_winner_percentile']:.2f}; above the middle in {w['years_winner_above_middle']} of {w['years']} "
          f"years (p = {w['year_sign_test_p']:.3f}); beat buy-and-hold in {w['share_beating_hold']:.0%}.")
    if pl:
        pw = pl["walkforward"]
        print(f"  Placebo (shuffled prices): past winner beat the typical configuration in "
              f"{pw['share_beating_typical']:.0%} of {pw['asset_years']} asset-years; average rank "
              f"{pw['mean_winner_percentile']:.2f}.")
        if "range" in pl:
            r = pl["range"]["walkforward"]
            print(f"  Across the {pl['copies']} copies: beat the typical configuration "
                  f"{r['share_beating_typical']['min']:.0%}-{r['share_beating_typical']['max']:.0%} "
                  f"(median {r['share_beating_typical']['median']:.0%}); average rank "
                  f"{r['mean_winner_percentile']['min']:.2f}-{r['mean_winner_percentile']['max']:.2f}; beat buy-and-hold "
                  f"{r['share_beating_hold']['min']:.0%}-{r['share_beating_hold']['max']:.0%}.")
    print("Bootstrap 95% ranges, each asset's in-sample winner, out of sample:")
    cols = ["asset", "winner", "is_sharpe", "oos_sharpe", "oos_ci_low", "oos_ci_high",
            "hold_oos_sharpe", "diff_ci_low", "diff_ci_high"]
    print(bs[cols].round(2).to_string(index=False))
    print(f"Range excludes zero on {b['ci_excludes_zero']} of {b['assets']} assets (above zero: {b['ci_above_zero']}; "
          f"about 1 in 20 by luck). Winner minus buy-and-hold: clearly above zero on {b['beats_hold_clearly']}, "
          f"clearly below on {b['trails_hold_clearly']}. Median range width {b['median_ci_width']:.2f}.")
    if pl:
        print(f"  Placebo: range excludes zero on {pl['bootstrap']['ci_excludes_zero']} of {pl['bootstrap']['assets']}.")
        if "range" in pl:
            r = pl["range"]["bootstrap"]["ci_excludes_zero"]
            print(f"  Across the {pl['copies']} copies: {r['min']:.0f}-{r['max']:.0f} per copy (median {r['median']:.0f}).")
    by_block = "; ".join(f"{k} bars [{v['ci_low']:.2f}, {v['ci_high']:.2f}]" for k, v in pf["by_block"].items())
    print(f"Portfolio (equal weight, {pf['assets']} assets, {pf['bars']:,} common bars): winners {pf['sharpe']:.2f} "
          f"[{pf['ci_low']:.2f}, {pf['ci_high']:.2f}] vs. buy-and-hold {pf['hold_sharpe']:.2f}; difference "
          f"[{pf['diff_ci_low']:.2f}, {pf['diff_ci_high']:.2f}]. Winners' range by block length: {by_block}.")
    print(f"Check: median out-of-sample Sharpe of the in-sample winners {b['median_oos_sharpe']:.3f} "
          f"(must equal the '{details_line}' line of `make details`).")


def chart(run: str, wf: dict, cut: pd.Timestamp, path: Path):
    """Winner vs typical configuration vs buy-and-hold by test year, at headline costs and free trading."""
    med = {k: v.groupby("test_year").median(numeric_only=True) for k, v in wf.items()}
    h, f = med["headline"], med["free_trading"]
    x = h.index.to_numpy()
    fig, ax = ps.figure(11, 6.6)
    ax.axhline(0, color=ps.GRID, lw=1)
    ax.plot(x, h.hold_test_sharpe, "--", color=ps.INK, lw=1.6, label="Buy and hold (no costs)")
    ax.plot(x, h.median_config_test_sharpe, "-o", color=ps.QUIET, lw=2, label="Typical configuration, headline costs")
    ax.plot(x, f.winner_test_sharpe, ":o", color=ps.ORANGE, lw=2, label="Past winner, free trading")
    ax.plot(x, h.winner_test_sharpe, "-o", color=ps.BLUE, lw=2.4, label="Past winner, headline costs")
    if (x >= cut.year).any():
        ax.axvspan(cut.year - 0.5, x.max() + 0.5, color=ps.GRID, alpha=0.4, lw=0)
        ax.text(cut.year - 0.4, ax.get_ylim()[1], "official out-of-sample", va="top", color=ps.QUIET, fontsize=11)
    ax.set_xticks(x[::2] if len(x) > 10 else x)
    ax.set_xlabel("Test year (winner picked on all earlier years)")
    ax.set_ylabel("Sharpe in the test year (median of assets)")
    ax.set_title(f"Walk-forward: does picking the past winner pay? ({run})", loc="left", color=ps.INK)
    ax.legend(frameon=False, fontsize=11, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    ps.save(fig, path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--market", choices=MARKETS, required=True)
    ap.add_argument("--long-only", action="store_true")
    ap.add_argument("--impact-k", type=float, default=0.5)
    ap.add_argument("--min-train-years", type=float, default=2.0)
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--placebo", type=int, default=1, help="shuffled copies per asset for the placebo control")
    ap.add_argument("--grid-step", type=int, default=1, help="keep every n-th configuration (quick tests only)")
    a = ap.parse_args()

    cfg = MARKETS[a.market]
    ppy, block = cfg["ppy"], BLOCK[a.market]
    run = a.market + ("_long_only" if a.long_only else "")
    grid = strategy_grid(a.grid_step)
    names = np.array([s.name for s in grid])
    cut = pd.Timestamp(cfg["oos_start"], tz="UTC")
    settings = {"headline": cfg["headline"], "free_trading": FREE}
    rng = np.random.default_rng(0)        # real-data bootstrap
    # Placebo bootstrap: separate from the real draws, one generator per copy, so adding copies
    # never changes the real draws or copy 0's (copy 0 keeps the one-copy run's seed).
    rng_pl = [np.random.default_rng(1)] + [np.random.default_rng([1, k]) for k in range(1, a.placebo)]

    wf_rows, bs_rows, pl_wf, pl_bs = ({k: [] for k in settings} for _ in range(4))
    port = {k: {"strat": {}, "hold": {}} for k in settings}
    for path in market_files(a.market):
        asset = path.stem
        df = read_bars(path)
        bars = to_arrays(df)
        split = int((df.ts < cut).sum())
        if split / ppy < a.min_train_years or len(df) - split < 50:
            print(f"{asset}: skipped (too little history)")
            continue
        hs = spread_for_asset(cfg, bars, until=split, asset=asset)["half_spread_bps"]   # same model as the sweep
        realism = dict(realism_grid(hs, a.impact_k, long_only=a.long_only))
        ts = df.ts.iloc[1:].reset_index(drop=True)           # R[:, j] is the return INTO bar j + 1
        hold = bars["close"][1:] / bars["close"][:-1] - 1.0  # buy-and-hold, aligned with R (no costs)
        ts_oos = pd.DatetimeIndex(ts.iloc[split - 1:])
        # The main study's placebo copies (same seeds and blocks): no real predictability.
        shuffled = [block_shuffle_bars(bars["open"], bars["close"], bars["volume"], block=cfg["shuffle_block"],
                                       rng=np.random.default_rng(k), split=split) for k in range(a.placebo)]
        for key, setting in settings.items():
            ex = realism[setting]
            _, R = engine_cpp.sweep(bars["open"], bars["close"], bars["volume"], grid, ex, ppy, return_series=True)
            wf_rows[key] += [{"setting": setting, **r}
                             for r in walk_forward(asset, R, hold, ts, ppy, names, cut, a.min_train_years)]
            row, best = bootstrap_winner(asset, R, hold, split, ppy, names, block, a.n_boot, rng)
            bs_rows[key].append({"setting": setting, **row})
            port[key]["strat"][asset] = pd.Series(R[best, split - 1:], index=ts_oos)
            port[key]["hold"][asset] = pd.Series(hold[split - 1:], index=ts_oos)
            for k, (o, c, v) in enumerate(shuffled):
                _, Rp = engine_cpp.sweep(o, c, v, grid, ex, ppy, return_series=True)
                hold_p = c[1:] / c[:-1] - 1.0
                pl_wf[key] += [{**r, "copy": k}
                               for r in walk_forward(asset, Rp, hold_p, ts, ppy, names, cut, a.min_train_years)]
                pl_bs[key].append({**bootstrap_winner(asset, Rp, hold_p, split, ppy, names, block, a.n_boot,
                                                      rng_pl[k])[0], "copy": k})
        print(f"{asset}: walk-forward, bootstrap and placebo done")

    if not wf_rows["headline"]:
        sys.exit("no asset had enough history: run `make data snapshot` first")
    out = results_dir() / run
    out.mkdir(parents=True, exist_ok=True)
    wf = {k: pd.DataFrame(v) for k, v in wf_rows.items()}
    bs = {k: pd.DataFrame(v) for k, v in bs_rows.items()}
    pd.concat(wf.values()).to_csv(out / "validation_walkforward.csv", index=False)
    pd.concat(bs.values()).to_csv(out / "validation_bootstrap.csv", index=False)

    summary = {"run": run, "n_configs": len(grid), "block_bars": block, "n_boot": a.n_boot,
               "placebo_copies": a.placebo}
    details = {"headline": "Naive pick ..., headline costs", "free_trading": "Naive pick ..., free trading"}
    for key, setting in settings.items():
        summary[key] = {"setting": setting, "walkforward": walkforward_summary(wf[key]),
                        "bootstrap": bootstrap_summary(bs[key]),
                        "portfolio": portfolio_summary(port[key]["strat"], port[key]["hold"], block, a.n_boot,
                                                       ppy, rng)}
        if a.placebo:
            pwf, pbs = pd.DataFrame(pl_wf[key]), pd.DataFrame(pl_bs[key])
            summary[key]["placebo"] = {"copies": a.placebo,
                                       "walkforward": walkforward_summary(pwf),
                                       "bootstrap": bootstrap_summary(pbs)}
            if a.placebo > 1:
                by_copy, spread = placebo_by_copy(pwf, pbs)
                summary[key]["placebo"].update({"by_copy": by_copy, "range": spread})
        report(run, key, summary[key], wf[key], bs[key], details[key])
    (out / "validation_summary.json").write_text(json.dumps(summary, indent=2))
    chart(run, wf, cut, figures_dir() / f"{run}_walkforward.png")
    print(f"\nsaved {out}/validation_*.csv, validation_summary.json and figures/{run}_walkforward.png")


if __name__ == "__main__":
    main()
