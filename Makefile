# Shortcuts for every step of the project. Run `make <name>` from the repo folder.
# Each target lists the commands it runs, so you can always run them by hand instead.
# `make help` prints this list.

PY ?= python3

.PHONY: help build test smoke bench demo data snapshot validate eda sweep charts tables analyze details casestudy walkforward model ranges sensitivity baseline clean

help:             ## list the shortcuts
	@grep -E '^[a-z]+:.*##' Makefile | sed 's/:.*##/\t/'

build:            ## compile the C++ engine into engine_cpp/build/
	$(MAKE) -C engine_cpp

test: build       ## run the unit tests (fast: a few seconds)
	$(PY) -m pytest -q

smoke: build      ## run the WHOLE pipeline on fake data in a temp folder (about a minute)
	$(PY) experiments/smoke_test.py

bench: build      ## time the Python engine against the C++ engine
	$(PY) experiments/benchmark.py

demo: build       ## the study on four synthetic markets -> results/demo/
	$(PY) experiments/demo_synthetic.py

data:             ## download raw data into data/raw/ (needs internet; 10-20 minutes)
	$(PY) data/download.py binance --interval 1h --start 2019-01 --end 2025-12
	$(PY) data/download.py yfinance --start 2005-01-01 --end 2025-12-31
	$(PY) data/download.py french

snapshot:         ## freeze data/raw/ into Parquet + MANIFEST.json (commit the manifest)
	$(PY) data/make_snapshot.py

validate:         ## data-quality report for both markets -> results/data_quality_*.csv
	$(PY) data/validate.py --market crypto
	$(PY) data/validate.py --market etf

eda: build        ## baseline analysis, in-sample only -> results/eda/
	$(PY) experiments/eda.py --market crypto
	$(PY) experiments/eda.py --market etf

sweep: build      ## the full study: every market, with 5 placebo copies (can take an hour or more)
	$(PY) experiments/run_sweep.py --market crypto --long-only --placebo 5
	$(PY) experiments/run_sweep.py --market crypto
	$(PY) experiments/run_sweep.py --market etf --placebo 5

charts:           ## core part 1: in-sample charts -> figures/ (reads in-sample files only)
	$(PY) experiments/is_charts.py --run crypto_long_only
	$(PY) experiments/is_charts.py --run crypto
	$(PY) experiments/is_charts.py --run etf

tables:           ## core part 1: the in-sample tables quoted in notes/results.md (H1, best-cell check)
	$(PY) experiments/is_tables.py

analyze:          ## core part 2: UNSEALS out-of-sample results -> funnel, PBO, shrinkage
	$(PY) experiments/oos_analysis.py --run crypto_long_only
	$(PY) experiments/oos_analysis.py --run crypto
	$(PY) experiments/oos_analysis.py --run etf

details:          ## after make analyze: what the Deflated Sharpe test rejected (descriptive only)
	$(PY) experiments/oos_details.py

casestudy: build  ## external case study: Faber's 10-month rule after publication, BTC golden cross, 2010+ check
	$(PY) experiments/case_study.py --btc
	$(PY) experiments/faber_after_2009.py

walkforward: build  ## validation: walk-forward, bootstrap and placebo control, with and without costs (after make analyze; a few minutes)
	$(PY) experiments/validation.py --market crypto --long-only
	$(PY) experiments/validation.py --market etf

model: build      ## modeling question: can a model pick the survivors? time-honest ladder with placebo (after make analyze; a few minutes)
	$(PY) experiments/train_survival_model.py --market crypto --long-only --notes "make model"
	$(PY) experiments/train_survival_model.py --market etf --notes "make model"

P5 = TGTB_RESULTS_DIR=results_p5 TGTB_FIGURES_DIR=results_p5/figures TGTB_SITE_DATA_DIR=results_p5/site_data

ranges: build     ## placebo ranges (descriptive): walk-forward, bootstrap and model ladder on 5 shuffled copies -> results_p5/ (after make analyze; about 30 min)
	$(P5) $(PY) experiments/validation.py --market crypto --long-only --placebo 5
	$(P5) $(PY) experiments/validation.py --market etf --placebo 5
	$(P5) $(PY) experiments/train_survival_model.py --market crypto --long-only --placebo 5 --notes "make ranges"
	$(P5) $(PY) experiments/train_survival_model.py --market etf --placebo 5 --notes "make ranges"

K025 = TGTB_RESULTS_DIR=results_k025 TGTB_FIGURES_DIR=results_k025/figures TGTB_SITE_DATA_DIR=results_k025/site_data
K100 = TGTB_RESULTS_DIR=results_k100 TGTB_FIGURES_DIR=results_k100/figures TGTB_SITE_DATA_DIR=results_k100/site_data

sensitivity: build  ## impact sensitivity (descriptive): crypto long-only at k = 0.25 and 1.0 (after make analyze; about 35 min)
	$(K025) $(PY) experiments/run_sweep.py --market crypto --long-only --impact-k 0.25
	$(K025) $(PY) experiments/is_charts.py --run crypto_long_only
	$(K025) $(PY) experiments/oos_analysis.py --run crypto_long_only
	$(K025) $(PY) experiments/oos_details.py --run crypto_long_only
	$(K100) $(PY) experiments/run_sweep.py --market crypto --long-only --impact-k 1.0
	$(K100) $(PY) experiments/is_charts.py --run crypto_long_only
	$(K100) $(PY) experiments/oos_analysis.py --run crypto_long_only
	$(K100) $(PY) experiments/oos_details.py --run crypto_long_only
	$(PY) experiments/impact_sensitivity.py

K025P = TGTB_RESULTS_DIR=results_k025p TGTB_FIGURES_DIR=results_k025p/figures TGTB_SITE_DATA_DIR=results_k025p/site_data

baseline: build   ## luck baseline for the sensitivity (descriptive): k = 0.25 with 5 placebo copies (after make sensitivity; about 25 min)
	$(K025P) $(PY) experiments/run_sweep.py --market crypto --long-only --impact-k 0.25 --placebo 5
	$(K025P) $(PY) experiments/oos_analysis.py --run crypto_long_only
	$(K025P) $(PY) experiments/oos_details.py --run crypto_long_only
	$(PY) experiments/impact_placebo.py

clean:            ## delete compiled files and results (not data or figures)
	$(MAKE) -C engine_cpp clean
	rm -rf results .pytest_cache
