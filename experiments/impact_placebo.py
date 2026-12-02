"""Luck baseline for the impact sensitivity. DESCRIPTIVE ONLY, added after the tag
results-final: it adds no stage, changes no threshold and changes no earlier number.

At k = 0.25 (about a $250k account), 5 of the 328 crypto long-only candidates that the
Deflated Sharpe test rejected beat buy-and-hold of the same asset out of sample. Is that
more than luck? `make baseline` reruns the k = 0.25 sweep with 5 block-shuffled placebo
copies per asset (the same placebo as the main study) into results_k025p/, then this
script compares the share of rejected candidates that beat buy-and-hold, real vs. placebo.

The rule, written before the first run (2026-12-02):
  The 5 of 328 count as CONSISTENT WITH LUCK if shuffled prices give at least the same
  share of rejected candidates beating buy-and-hold (pooled over the 5 copies). Otherwise
  they count as ABOVE THE LUCK BASELINE. Both are reported with their counts; with this
  few strategies the shares are rough either way.
The real rows must match the earlier k = 0.25 run (results_k025/) exactly; checked below.
The main study (k = 0.5, results/) is shown for context.

    python experiments/impact_placebo.py

Writes results_k025p/impact_placebo.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bt.paths import results_dir  # noqa: E402

RUN = "crypto_long_only"
NEW = ROOT / "results_k025p"
OLD = ROOT / "results_k025"


def shares(details: dict) -> dict:
    real = details["rejected_candidates_real"]
    plc = details.get("rejected_candidates_placebo_total") or {}
    copies = details.get("placebo_copies", 0)
    out = {"real_rejected": real.get("n", 0), "real_beat": real.get("beat_buy_and_hold_oos", 0),
           "placebo_copies": copies, "placebo_rejected_total": plc.get("n", 0),
           "placebo_beat_total": plc.get("beat_buy_and_hold_oos", 0)}
    out["real_share"] = out["real_beat"] / out["real_rejected"] if out["real_rejected"] else None
    out["placebo_share"] = (out["placebo_beat_total"] / out["placebo_rejected_total"]
                            if out["placebo_rejected_total"] else None)
    if copies:
        out["placebo_rejected_per_copy"] = round(out["placebo_rejected_total"] / copies, 1)
        out["placebo_beat_per_copy"] = round(out["placebo_beat_total"] / copies, 1)
    return out


def line(name: str, s: dict) -> str:
    pct = lambda x: "n/a" if x is None else f"{x:.1%}"  # noqa: E731
    txt = f"{name}: real {s['real_beat']} of {s['real_rejected']} ({pct(s['real_share'])})"
    if s["placebo_copies"]:
        txt += (f"; placebo {s['placebo_beat_total']} of {s['placebo_rejected_total']} ({pct(s['placebo_share'])}) "
                f"over {s['placebo_copies']} copies = {s['placebo_beat_per_copy']} of "
                f"{s['placebo_rejected_per_copy']} per copy")
    return txt


def main():
    new_d = NEW / RUN
    if not (new_d / "oos_details.json").exists():
        sys.exit(f"missing {new_d / 'oos_details.json'}: run `make baseline` first")
    info = json.loads((new_d / "run_info.json").read_text())
    if abs(info["impact_k"] - 0.25) > 1e-12 or info["placebo"] < 1:
        sys.exit(f"{new_d} was run with impact_k = {info['impact_k']}, placebo = {info['placebo']}")

    # Check: the real rows equal the earlier k = 0.25 run.
    keys = ["asset", "setting", "config"]
    a = pd.read_csv(new_d / "sweep_is.csv.gz")
    a = a[~a.asset.str.contains("__placebo")].set_index(keys).is_sharpe.sort_index()
    b = pd.read_csv(OLD / RUN / "sweep_is.csv.gz").set_index(keys).is_sharpe.sort_index()
    same = a.index.equals(b.index) and float((a - b).abs().max()) < 1e-9
    print(f"check: real rows identical to the earlier k = 0.25 run: {'yes' if same else 'NO'}")

    new = shares(json.loads((new_d / "oos_details.json").read_text()))
    print("\nRejected candidates that beat buy-and-hold out of sample (crypto long-only):")
    print(line("k = 0.25", new))
    main_d = results_dir() / RUN / "oos_details.json"
    ctx = shares(json.loads(main_d.read_text())) if main_d.exists() else None
    if ctx:
        print(line("k = 0.5 (main study, context)", ctx))

    if new["real_share"] is None:
        verdict = "no real candidates were rejected, so there is nothing to compare"
    elif new["placebo_share"] is None:
        verdict = "no placebo candidates were rejected, so there is no baseline"
    elif new["placebo_share"] >= new["real_share"]:
        verdict = "CONSISTENT WITH LUCK (placebo share at least the real share)"
    else:
        verdict = "ABOVE THE LUCK BASELINE (real share higher than placebo)"
    print(f"\nRule set before the run: {verdict}")

    out = {"k_025": new, "k_05_context": ctx, "verdict": verdict, "real_rows_identical": same}
    (NEW / "impact_placebo.json").write_text(json.dumps(out, indent=2))
    print(f"saved {NEW / 'impact_placebo.json'}")


if __name__ == "__main__":
    main()
