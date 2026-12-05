# Too Good to Be True: How much of a backtest is real?

A fast event-driven backtesting engine in C++, and a study of how many "profitable"
trading strategies survive **realistic costs**, **multiple-testing correction**, and
**data they have never seen**.

*Linden Wang · Fall 2026*

**Website:** https://lindenwang1.github.io/Too-Good-To-Be-True/ (Backtest Reality Check calculator and
[results explorer](https://lindenwang1.github.io/Too-Good-To-Be-True/results.html))

## Results

**At realistic costs, none of the strategies that looked profitable survived.** In crypto (long-only, the
realistic setting for Binance spot), 986 of 1,820 strategy–asset pairs looked significant with free trading,
158 stayed significant after costs, and 0 passed the Deflated Sharpe test (ETFs: 3,640 → 406 → 249 → 0).

- **Costs remove most of the crypto edge.** The best family's median Sharpe falls from 1.22 to 0.53; market
  impact is the largest cost. With a quarter of the order size, the best family reaches 0.71, still below
  buy-and-hold's 1.04.
- **Nothing beat simply holding.** Out of sample, the median strategy at realistic costs had a Sharpe of −0.15
  (crypto) and 0.01 (ETFs), against 0.77 and 0.56 for buy-and-hold. None of the crypto strategies the test
  rejected beat buy-and-hold (5 of 328 did with a quarter of the order size, against 1 of 411 on shuffled
  prices: thin evidence, p = 0.06).
- **Re-testing confirms it.** Walk-forward and bootstrap checks show no clear skill beyond shuffled-price placebo
  data, and no model picks survivors better than the in-sample Sharpe beyond what placebo data allows (checked
  on five shuffled copies).
- **The one real signal:** crypto trend-following with free trading, clearly positive out of sample but not clearly
  better than holding.
- **A published rule, tested after publication:** Faber's 10-month rule passes its pre-registered test
  (2008–2025), but the pass rests on the 2008–09 crash.

Every number, with its source and caveats: [`notes/results.md`](notes/results.md) (frozen at tag `results-final`;
the luck baseline for the order-size check was added after).

![Crypto funnel at realistic costs](figures/crypto_long_only_funnel.png)

## The Question

**How much of a backtest's performance is real, and can we tell in advance which strategies will hold up?**

1. **Realism.** How much does net Sharpe fall as fees, bid-ask spread, market impact and
   latency move from zero to realistic levels, by strategy family and market?
2. **Overfitting.** After correcting for how many configurations were tried (Deflated
   Sharpe Ratio, Probability of Backtest Overfitting), what share of in-sample winners
   still beat zero out of sample?
3. **Modeling.** Can in-sample traits predict which strategies survive better than the
   in-sample Sharpe alone?

Markets: 10 large crypto pairs (Binance, hourly, 2019–2025) and 20 US ETFs (daily,
2005–2025; XLC dropped: no in-sample history). 5 strategy families, 182 configurations and 36 cost settings, run three times (crypto long-only,
crypto long-short, ETFs): about 262,000 backtests, plus about 55,000 on shuffled placebo data.

## Why it's built this way

- **Two engines that must agree.** `bt/engine_py.py` is a plain Python loop anyone can
  check by eye. `engine_cpp/src/engine.cpp` follows the same rules over 100× faster.
  Tests require identical trades and equity (within 1e-9) on every strategy and cost setting.
- **No look-ahead, by construction.** A decision made at bar *t*'s close is filled at
  the open of bar *t + 1 + latency*. A test plants a future price spike and checks
  that nothing before it changes.
- **Realistic, sourced costs.** Fees use the real fee schedules (Binance 0.1% per side;
  $0 ETF commissions), swept from 0 to 20 bps. Spreads are set per market: a generous
  1 bp half-spread for crypto, and one price tick for ETFs. A high-low spread estimator
  (Corwin–Schultz) was tested and rejected: on volatile hourly data it reported 8–17 bps
  for pairs whose real spreads are a fraction of a basis point (see `notes/costs.md`).
  Market impact follows the square-root law.
- **Limited liability.** A short that loses the whole account is liquidated at zero and
  stops trading, as a broker would; equity can never go negative.
- **Sealed out-of-sample data.** The sweep writes out-of-sample results to separate
  `SEALED_*` files, opened only after the in-sample analysis is done.
- **Honest statistics.** Near-duplicate configurations are clustered before the Deflated
  Sharpe Ratio counts "trials", and a shuffled-data placebo shows how many winners
  pure luck produces. Placebo bars are shuffled within the in-sample and out-of-sample
  periods separately, so no out-of-sample data leaks into the placebo's in-sample period.

## Quick Start

Linux, macOS, or Windows via WSL. Needs Python 3.10+, `g++`, and `make`.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
make test      # build the C++ engine, run 77 unit tests (seconds)
make smoke     # the whole pipeline on fake data, in a temp folder (about a minute)
make bench     # Python vs C++ speed
```

## Reproduce the study

```bash
make data       # download Binance, Yahoo Finance and Ken French data
make snapshot   # freeze to Parquet + data/snapshot/MANIFEST.json (hashes)
make validate   # data-quality report
make eda        # baseline analysis (in-sample only)
make sweep      # every market, 182 configs x 36 cost settings, + placebo copies
make charts     # core part 1: cost curves, heatmaps, turnover   -> figures/
make tables     # core part 1: the in-sample tables in notes/results.md
make analyze    # core part 2: unseals out-of-sample; funnel, PBO, shrinkage
make details    # core part 2: what the Deflated Sharpe test rejected (descriptive)
make walkforward  # validation: walk-forward and bootstrap, with placebo control
make casestudy  # external case study: Faber's 10-month rule (+ BTC golden cross, 2010+ check)
make model      # modeling question: the survival-model ladder
make ranges     # placebo ranges: validation and model on 5 shuffled copies (descriptive)
make sensitivity  # impact sensitivity: crypto long-only at k = 0.25 and 1.0 (descriptive)
make baseline     # luck baseline for the sensitivity: k = 0.25 with placebo (descriptive)
```

`make help` lists every shortcut. Each one is a short list of commands in the `Makefile`.

## Status

| Piece | State |
| --- | --- |
| Python reference engine and C++ engine (long-short and long-only, liquidation at zero equity) | Done; parity-tested |
| Strategy grid (182 configs) and cost grid (36 settings) | Done |
| Spread models (fixed for crypto, one tick for ETFs; Corwin–Schultz as cross-check) | Done; tested |
| PSR, Deflated Sharpe (naive and clustered), PBO, placebo | Done; tested |
| Data download, snapshot, quality report, baseline analysis | Done; run on real data (see notes/) |
| Sweep, in-sample and out-of-sample analysis | Done; run on real data (`results-v1`) |
| Validation (walk-forward, bootstrap) and Faber case study | Done; run on real data (`results-v2`) |
| Survival-model ladder (modeling question) | Done; run on real data (`results-v3`) |
| Impact sensitivity (k = 0.25 and 1.0) | Done (`results-final`); luck baseline added after |
| Backtest Reality Check (website demo) | Done; in `site/` |
| Results explorer (website) | Done; `site/results.html` |
| Final talk slides | In progress |
| Engine v2 (running sums, multithreading), neural-network rung | Cut for time |

Benchmark (5,000 bars, all costs on, my laptop): Python 118.6 ms vs. C++ 1.04 ms per backtest (114×);
all 182 configurations on one asset in 0.133 s. The ratio varies by machine (about 90–135× on others).

## Layout

```
bt/              the library
  config.py        strategy ids and cost settings (ExecConfig) shared by both engines
  markets.py       per-market settings: out-of-sample start date, headline cost setting
  engine_py.py     Python reference engine (read this first)
  engine_cpp.py    ctypes bindings to the C++ engine
  grids.py         the 182 strategy configurations and 36 cost settings
  costs.py         spread models per market (+ Corwin-Schultz estimator, as a cross-check)
  stats.py         PSR, Deflated Sharpe (naive + clustered), PBO, placebo shuffling
  pipeline.py      one asset x every config x every cost setting, split in/out of sample
  survival_model.py  the model ladder
  reality_check.py   maths behind the website demo
  data.py, paths.py, metrics.py, synthetic.py, plotstyle.py   helpers
engine_cpp/      src/engine.cpp + Makefile (plain C ABI, no extra build tools)
data/            download.py, make_snapshot.py, validate.py  (raw/ and snapshot/ are git-ignored)
experiments/     scripts you run: eda, run_sweep, is_charts, is_tables, oos_analysis,
                 oos_details, validation, case_study, faber_after_2009, impact_sensitivity,
                 impact_placebo, train_survival_model, benchmark, demo_synthetic, smoke_test
tests/           77 unit tests
notes/           data, EDA, case study, debugging log, costs, results (see notes/README.md)
figures/         charts used on the slides and website (committed)
site/            the website (published by .github/workflows/pages.yml):
                 Reality Check calculator and results explorer (results.html)
```

## References

- Bailey & López de Prado (2014), *The Deflated Sharpe Ratio*, Journal of Portfolio Management.
- Bailey, Borwein, López de Prado & Zhu (2017), *The Probability of Backtest Overfitting*, Journal of Computational Finance.
- Harvey, Liu & Zhu (2016), *…and the Cross-Section of Expected Returns*, Review of Financial Studies.
- McLean & Pontiff (2016), *Does Academic Research Destroy Stock Return Predictability?*, Journal of Finance.
- Corwin & Schultz (2012), *A Simple Way to Estimate Bid-Ask Spreads from Daily High and Low Prices*, Journal of Finance.

## License

MIT (see `LICENSE`).
