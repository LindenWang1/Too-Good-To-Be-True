"""Impact sensitivity: does the crypto answer depend on the market-impact coefficient?
DESCRIPTIVE ONLY, run after unsealing: it adds no stage, changes no threshold and
changes no number in the main study (which uses impact_k = 0.5).

Market impact is the largest crypto cost, and it depends on two assumptions: the
square-root coefficient k (0.5) and the $1M starting account. Impact per trade is
k * sigma * sqrt(order size / volume), so halving k costs the same as trading a
quarter of the size: k = 0.25 is about a $250k account and k = 1.0 about $4M.

Run by `make sensitivity`, which repeats the crypto long-only sweep at k = 0.25 and
k = 1.0 into results_k025/ and results_k100/ (the main results/ is not touched) and
then runs this script. It reads all three and prints one table:

    python experiments/impact_sensitivity.py

What would change the conclusions (written before the first run, 2026-12-02):
  1. Any strategy-asset pair passes the Deflated Sharpe test at headline costs.
  2. A family's median in-sample Sharpe at headline costs reaches buy-and-hold's.
  3. The median configuration's out-of-sample Sharpe at headline costs reaches
     buy-and-hold's, or any rejected candidate beats buy-and-hold out of sample.
k = 0.5 must reproduce the main study's numbers; free trading has no impact, so its
rows must be identical in every run. Both are checked below.

Writes results/impact_sensitivity.json and figures/crypto_long_only_impact_sensitivity.png.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.ticker import NullLocator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bt.paths import figures_dir, results_dir  # noqa: E402
from bt.plotstyle import FAMILY_COLORS, FAMILY_LABELS, GRID, QUIET, figure, save  # noqa: E402

RUN = "crypto_long_only"
BASE_K = 0.5
DIRS = {0.25: ROOT / "results_k025", 0.5: results_dir(), 1.0: ROOT / "results_k100"}


def _r(x, n=2):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), n)


def load(k: float, rdir: Path) -> dict | None:
    d = rdir / RUN
    needed = ["run_info.json", "sweep_is.csv.gz", "is_summary.json", "oos_summary.json", "oos_details.json"]
    if not all((d / f).exists() for f in needed):
        print(f"k = {k}: missing results in {d} (run `make sensitivity` first); skipped")
        return None
    info = json.loads((d / "run_info.json").read_text())
    if abs(info["impact_k"] - k) > 1e-12:
        sys.exit(f"{d} was run with impact_k = {info['impact_k']}, expected {k}")
    sw = pd.read_csv(d / "sweep_is.csv.gz")
    sw = sw[~sw.asset.str.contains("__placebo")]
    head, zero = info["headline_setting"], info["zero_setting"]
    fam_head = sw[sw.setting == head].groupby("family").is_sharpe.median()
    fam_free = sw[sw.setting == zero].groupby("family").is_sharpe.median()
    iss = json.loads((d / "is_summary.json").read_text())
    oos = json.loads((d / "oos_summary.json").read_text())
    det = json.loads((d / "oos_details.json").read_text())
    eff = iss["sharpe_change_vs_free_trading"]
    rej = det["rejected_candidates_real"]
    vs = oos["vs_buy_and_hold_oos"]
    best = fam_head.idxmax()
    return {
        "impact_k": k,
        "account_equivalent_usd": round(1e6 * (k / BASE_K) ** 2),
        "impact_alone_sharpe_change": _r(eff["spread_impact"] - eff["spread"]),
        "headline_sharpe_by_family": {f: _r(v) for f, v in fam_head.items()},
        "free_sharpe_by_family": {f: _r(v) for f, v in fam_free.items()},
        "best_family_headline": best,
        "best_family_headline_sharpe": _r(fam_head.max()),
        "buy_and_hold_is_sharpe": _r(iss["buy_and_hold_median_is_sharpe"]),
        "funnel_headline": oos["funnel_real"],
        "oos_median_config_headline": _r(vs["headline_median_oos_sharpe_all_configs"]),
        "buy_and_hold_oos_sharpe": _r(vs["buy_and_hold_median_oos_sharpe"]),
        "rejected_candidates": rej.get("n", 0),
        "rejected_beating_buy_and_hold": rej.get("beat_buy_and_hold_oos", 0),
        "_free_rows": sw[sw.setting == zero].set_index(["asset", "config"]).is_sharpe,
    }


def main():
    runs = {k: r for k, d in DIRS.items() if (r := load(k, d)) is not None}
    if BASE_K not in runs:
        sys.exit("the main results (k = 0.5) are missing")
    base = runs[BASE_K]

    # Checks: k = 0.5 is the main study; free-trading rows don't depend on k.
    expect = {"impact_alone_sharpe_change": -0.72, "funnel_headline": [1820, 986, 158, 0, 0],
              "oos_median_config_headline": -0.15}             # as quoted in notes/results.md
    for key, want in expect.items():
        got = base[key]
        same = got == want if isinstance(want, list) else abs(got - want) <= 0.011   # quoted to 2 decimals
        print(f"check k = 0.5 {key}: {got} {'ok' if same else f'DIFFERS (expected {want})'}")
    for k, r in runs.items():
        diff = (r["_free_rows"] - base["_free_rows"].reindex(r["_free_rows"].index)).abs().max()
        print(f"check k = {k}: free-trading rows identical to k = 0.5: {'yes' if diff < 1e-9 else f'NO (max diff {diff})'}")

    # The table.
    ks = sorted(runs)
    col = lambda f: " | ".join(f(runs[k]) for k in ks)  # noqa: E731
    lines = [
        "| | " + " | ".join(f"k = {k}" for k in ks) + " |",
        "| --- |" + " --- |" * len(ks),
        "| Same cost as a starting account of about | " + col(lambda r: f"${r['account_equivalent_usd'] / 1e6:g}M") + " |",
        "| Impact alone (change in Sharpe) | " + col(lambda r: f"{r['impact_alone_sharpe_change']:+.2f}") + " |",
        f"| Moving-average family, headline Sharpe (free trading {base['free_sharpe_by_family']['ma_cross']:.2f}) | "
        + col(lambda r: f"{r['headline_sharpe_by_family']['ma_cross']:.2f}") + " |",
        "| Best family at headline costs | " + col(lambda r: f"{FAMILY_LABELS[r['best_family_headline']]} "
                                                     f"{r['best_family_headline_sharpe']:.2f}") + " |",
        "| Buy-and-hold, in-sample | " + col(lambda r: f"{r['buy_and_hold_is_sharpe']:.2f}") + " |",
        "| Funnel at headline costs | " + col(lambda r: " / ".join(str(x) for x in r["funnel_headline"])) + " |",
        "| Median configuration, out of sample | " + col(lambda r: f"{r['oos_median_config_headline']:.2f}") + " |",
        "| Buy-and-hold, out of sample | " + col(lambda r: f"{r['buy_and_hold_oos_sharpe']:.2f}") + " |",
        "| Rejected candidates that beat buy-and-hold | "
        + col(lambda r: f"{r['rejected_beating_buy_and_hold']} of {r['rejected_candidates']}") + " |",
    ]
    print("\nCrypto long-only, impact sensitivity (descriptive):\n")
    print("\n".join(lines))

    # The three questions written before the run.
    print()
    for k in ks:
        r = runs[k]
        q1 = r["funnel_headline"][3] > 0
        q2 = r["best_family_headline_sharpe"] >= r["buy_and_hold_is_sharpe"]
        q3 = (r["oos_median_config_headline"] >= r["buy_and_hold_oos_sharpe"]) or r["rejected_beating_buy_and_hold"] > 0
        print(f"k = {k}: (1) passes Deflated Sharpe: {'YES' if q1 else 'no'}; (2) a family reaches buy-and-hold "
              f"in-sample: {'YES' if q2 else 'no'}; (3) beats buy-and-hold out of sample: {'YES' if q3 else 'no'}")

    out = {str(k): {key: v for key, v in r.items() if not key.startswith("_")} for k, r in runs.items()}
    (results_dir() / "impact_sensitivity.json").write_text(json.dumps(out, indent=2))

    # Chart: each family's median headline Sharpe against k, with buy-and-hold.
    fig, ax = figure(9.6, 5.4)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.axhline(0, color=QUIET, lw=1)
    bh = base["buy_and_hold_is_sharpe"]
    ax.axhline(bh, color=QUIET, lw=1.6, ls="--")
    ax.text(ks[0], bh, f"Buy and hold: {bh:.2f}", va="bottom", color=QUIET, fontsize=11)
    ends = []
    for f in FAMILY_COLORS:
        ys = [runs[k]["headline_sharpe_by_family"][f] for k in ks]
        ax.plot(ks, ys, color=FAMILY_COLORS[f], lw=2.4, marker="o", ms=8, mec="#F6F5F0", mew=2)
        ends.append((ys[-1], f))
    ends.sort()
    span = ax.get_ylim()[1] - ax.get_ylim()[0]
    last = -np.inf
    for y, f in ends:                                   # direct labels, nudged apart so they don't overlap
        y = max(y, last + 0.055 * span)
        ax.text(ks[-1] * 1.04, y, FAMILY_LABELS[f], color=FAMILY_COLORS[f], va="center", fontsize=11)
        last = y
    ax.set_xscale("log")
    ax.xaxis.set_minor_locator(NullLocator())          # no stray log-scale minor labels
    ax.set_xticks(ks, [f"{k:g}\n(≈ ${runs[k]['account_equivalent_usd'] / 1e6:g}M account)" for k in ks])
    ax.set_xlim(ks[0] / 1.25, ks[-1] * 2.6)
    ax.set_xlabel("Impact coefficient k (main study: 0.5 with a $1M account)")
    ax.set_ylabel("Median in-sample Sharpe, headline costs")
    ax.set_title("Crypto long-only: Sharpe at headline costs vs. the impact coefficient", loc="left", fontsize=14)
    save(fig, figures_dir() / f"{RUN}_impact_sensitivity.png")
    print(f"\nsaved {results_dir() / 'impact_sensitivity.json'} and the chart in {figures_dir()}")


if __name__ == "__main__":
    main()
