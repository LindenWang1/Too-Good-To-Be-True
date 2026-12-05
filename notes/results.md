# Results

Every number quoted in the talk, the website and the README comes from here. In-sample numbers come from
`results/<run>/is_summary.json` and `experiments/is_tables.py`; out-of-sample numbers come from
`oos_analysis.py` and `oos_details.py`, validation from `validation.py`, the case study from
`case_study.py`, the model from `train_survival_model.py`, and the impact sensitivity from
`impact_sensitivity.py`. Frozen at tags: `results-v1` (Core Parts 1–2), `results-v2` (Validation and Case Study),
`results-v3` (Modeling Question) and `results-final` (all of it, with the later descriptive checks). The luck
baseline in the impact sensitivity was added after `results-final`.

## Core Part 1: What Costs Take Away (in-sample)

Source: `make charts` (experiments/is_charts.py) and `python experiments/is_tables.py`, run 2026-11-27.
Sweep results from commits 7e9a47f (crypto) and ba11397 (ETFs). In-sample data only: crypto 2019–2022
(hourly), ETFs 2005–2017 (daily). Sharpe ratios are annualized and, unless stated otherwise, are medians
across every configuration and asset in a strategy family.

### Key Findings

1. **Almost nothing beats simply holding.** Buy-and-hold has a median Sharpe of 1.04 in crypto and 0.53 in
   ETFs. After realistic costs, no strategy family comes close: the best is the moving-average crossover at
   0.53 (crypto long-only) and 0.23 (ETFs).
2. **In crypto, costs remove most of the edge.** The moving-average crossover falls from 1.22 with free
   trading to 0.53 at realistic costs. Every other family turns negative.
3. **Market impact is the largest crypto cost**, about −0.72 Sharpe on its own, twice the 10 bps fee (−0.34).
   Spread (−0.04) and a one-bar delay (−0.04) are small.
4. **H1 holds in crypto:** the most-traded families lose the most (rank correlation +0.90). In ETFs costs
   are too small to separate the families (+0.10).
5. **In ETFs there was little edge to lose.** Every family trails buy-and-hold even when trading is free.

### Compared with Buy-and-Hold

| | Crypto long-only | Crypto long-short | ETFs |
| --- | --- | --- | --- |
| Buy and hold (median asset, no costs) | 1.04 | 1.04 | 0.53 |
| Best family, free trading | 1.22 (moving average) | 0.92 (moving average) | 0.25 (moving average) |
| Best family, headline costs | 0.53 (moving average) | 0.10 (moving average) | 0.23 (moving average) |
| Best single moving-average setting, headline costs | 0.87 (30 / 200) | 0.50 (30 / 200) | 0.39 (45 / 160) |

Headline costs: crypto `fee10_spread+impact_lat1` (10 bps fee per side, 1 bp half-spread, square-root impact,
one bar of delay); ETFs `fee0_spread+impact_lat1` (no fee, one-tick spread, impact, one day of delay).
"Best single setting" is the moving-average cell with the highest median Sharpe across assets, chosen with
hindsight; it still stays below buy-and-hold in every market. Buy-and-hold is shown without costs; it trades
once, so costs would barely change it.

In crypto long-only, the moving-average crossover beats buy-and-hold only while fees stay at or below about
10 bps and there is no spread, impact or delay (1.22, 1.13 and 1.06 at 0, 5 and 10 bps; 0.91 at 20 bps).

### Break-Even Fee (bps per side; fee only, median configuration)

| Family | Crypto long-only | Crypto long-short | ETFs |
| --- | --- | --- | --- |
| Moving-average crossover | > 20 | > 20 | > 20 |
| Time-series momentum | > 20 | 13.4 | 11.1 |
| Donchian breakout | 15.7 | 7.7 | negative at 0 |
| RSI reversion | 8.6 | negative at 0 | 8.1 |
| Z-score reversion | 6.4 | negative at 0 | 9.4 |

"> 20" = still positive at 20 bps; "negative at 0" = loses even with free trading. For reference, Binance's
regular fee is 10 bps; US ETF commissions are 0. Breaking even means a Sharpe above zero, not above buy-and-hold.

### Sharpe Lost to Each Cost

Average change in annualized Sharpe from adding one cost, each strategy compared with itself trading for free.

| Cost | Crypto long-only | Crypto long-short | ETFs |
| --- | --- | --- | --- |
| Fee 5 / 10 / 20 bps | −0.18 / −0.34 / −0.68 | −0.24 / −0.47 / −0.94 | −0.05 / −0.09 / −0.18 |
| Spread | −0.04 | −0.06 | −0.01 |
| Spread + impact | −0.77 | −0.75 | −0.08 |
| Market impact alone (difference of the two rows above) | −0.72 | −0.69 | −0.07 |
| Latency 1 / 2 bars | −0.04 / −0.08 | −0.06 / −0.09 | −0.01 / −0.02 |

Why impact dominates in crypto: every backtest starts with $1M and trades its whole account, which is large
next to the hourly volume of the smaller coins, and the square-root law charges for that. Impact grows with the
square root of order size, so a $100k account would pay about a third as much. In ETFs every cost is small: zero commission, one-cent spreads and
very deep markets. The fee's cost grows in proportion to the fee (−0.34 at 10 bps, −0.68 at 20 bps), as
expected when strategies trade at a steady rate.

### H1: Do the Most-Traded Families Lose the Most?

Turnover = times the portfolio is traded per year (median). Sharpe lost = each configuration's free-trading Sharpe
minus its headline Sharpe, then the median of those losses; so it need not equal the difference of the two Sharpe
columns, which are medians taken separately.

Crypto long-only:

| Family | Turnover / yr | Sharpe (free) | Sharpe (headline) | Sharpe lost |
| --- | --- | --- | --- | --- |
| Donchian breakout | 281 | 0.76 | −0.62 | 1.39 |
| Time-series momentum | 242 | 1.14 | −0.11 | 1.27 |
| Z-score reversion | 239 | 0.28 | −1.10 | 1.36 |
| RSI reversion | 199 | 0.48 | −0.90 | 1.24 |
| Moving-average crossover | 106 | 1.22 | 0.53 | 0.71 |

Crypto long-short:

| Family | Turnover / yr | Sharpe (free) | Sharpe (headline) | Sharpe lost |
| --- | --- | --- | --- | --- |
| Donchian breakout | 564 | 0.45 | −1.06 | 1.56 |
| Time-series momentum | 486 | 0.82 | −0.65 | 1.46 |
| Z-score reversion | 391 | −0.09 | −1.57 | 1.21 |
| RSI reversion | 342 | −0.02 | −1.59 | 1.36 |
| Moving-average crossover | 213 | 0.92 | 0.10 | 0.90 |

ETFs:

| Family | Turnover / yr | Sharpe (free) | Sharpe (headline) | Sharpe lost |
| --- | --- | --- | --- | --- |
| Donchian breakout | 16.1 | −0.02 | −0.05 | 0.04 |
| Z-score reversion | 14.5 | 0.12 | 0.01 | 0.08 |
| Time-series momentum | 13.8 | 0.13 | 0.07 | 0.07 |
| RSI reversion | 12.3 | 0.11 | −0.02 | 0.11 |
| Moving-average crossover | 5.7 | 0.25 | 0.23 | 0.02 |

Rank correlation, turnover vs. Sharpe lost: crypto long-only +0.90, crypto long-short +0.90, ETFs +0.10.

**Verdict: H1 holds in crypto and not in ETFs.** In crypto the moving-average crossover trades about half as
often as the other families and is the only one still positive at headline costs. In ETFs strategies trade
roughly 20 times less than in crypto (daily bars, fewer signals), and costs per trade are tiny, so turnover
barely matters.

### Long-Only vs. Long-Short (crypto)

Allowing shorts made every family worse in-sample, even with free trading (moving average 1.22 → 0.92;
momentum 1.14 → 0.82; both mean-reversion families turn negative). It also raised turnover 1.6–2×, because each
signal flip becomes a full reversal from long to short, so costs bite much harder. This is consistent with shorting a
market that rose overall (buy-and-hold Sharpe 1.04); the study did not separate long and short trades. Binance spot can't short anyway, which is why long-only is the headline run.

### Is the Best Configuration an Isolated Peak?

| Run | Best moving-average cell (fast / slow) | Sharpe (headline) | Neighbours' average | Cells within 0.1 of best |
| --- | --- | --- | --- | --- |
| Crypto long-only | 30 / 200 | 0.87 | 0.74 (5 neighbours) | 7 of 90 |
| Crypto long-short | 30 / 200 | 0.50 | 0.37 (5 neighbours) | 6 of 90 |
| ETFs | 45 / 160 | 0.39 | 0.30 (8 neighbours) | 29 of 90 |

Values are medians across assets for each (fast, slow) pair. ETFs show a broad plateau: many settings do
about as well as the best, the more believable pattern. In crypto, long slow windows are consistently better
than short ones (short windows trade the most and lose heavily to costs), but the single best cell sits on the
edge of the grid (200 bars is the longest slow window tested), so the true optimum may lie outside the range
searched. The gap between the best cell and its neighbours (0.09–0.13) is the kind of small, selected
advantage the overfitting tests are designed to discount.

### What This Means for the Out-of-Sample Test

Costs are the first filter, and in crypto they remove most of the in-sample edge: only slow, low-turnover
moving-average rules stay clearly positive. Even those trail buy-and-hold. In ETFs no family had much edge to
begin with. (One interpretation, not a measured result: 2009–2017 was a long bull market, in which a rule that
steps out of the market spends time in cash while prices rise.) So the out-of-sample test starts from a thin
set of candidates. If anything survives, expect slow trend rules. And because even the best in-sample settings
don't beat holding, a strategy that stays positive out of sample still has to be compared with buy-and-hold
before it counts as useful.

### Caveats

- **In-sample only.** These numbers describe the data the strategies were chosen on, so they are optimistic.
  Out-of-sample results, the Deflated Sharpe and PBO come next.
- **Medians, not winners.** Each family's number is its median configuration and asset. Individual
  configurations and assets do better or worse; the overfitting tests deal with the best ones.
- **Buy-and-hold has no costs** and is a median across assets, the same way the strategy numbers are.
- **Order size matters.** All backtests start with $1M and trade the whole account; impact per trade would be
  about a third as large for $100k. For the effect on the results, see Sensitivity at the end of Core Part 2.
- **Grid edge.** In crypto the best moving-average setting is on the boundary of the tested range.
- **Hindsight in the coin list.** The coins are today's large pairs, which flatters buy-and-hold (see Core
  Part 2 caveats).
- **Costs are modeled, not observed.** Fees are real schedules; spreads use a fixed 1 bp (crypto) and one
  price tick (ETFs); impact follows the square-root law with k = 0.5 (see `notes/costs.md`).

## Core Part 2: Overfitting

Source: `make analyze` (experiments/oos_analysis.py), committed before unsealing and run 2026-11-28 after tag
`analysis-plan`; and `make details` (experiments/oos_details.py), written after unsealing and descriptive only
(it adds no stage and changes no threshold). Out-of-sample periods: crypto 2023–2025 (hourly), ETFs
2018–2025 (daily). "Significant" means a probability above 95% that the true Sharpe is above zero (PSR).
The placebo is the same data with prices shuffled in blocks (24 hours / 5 days) inside each period, which
destroys any real signal; its counts are averages per copy (5 copies).

### Key Findings

1. **No strategy survives at realistic costs.** In all three runs, no strategy–asset pair passes the Deflated
   Sharpe test at headline costs, so the pre-registered funnel ends at zero. (With free trading, crypto
   strategies do pass; see the note under the funnel.)
2. **In ETFs, real data looks like noise.** Real prices produce about as many "significant" strategies as
   shuffled ones (406 vs. 332 per copy with free trading; 249 vs. 214 at realistic costs).
3. **Rejecting them was right.** None of the crypto strategies the test rejected (158 long-only, 13
   long-short) beat buy-and-hold out of sample. In ETFs, 15 of 249 did, and the real candidates were positive
   less often than the placebo's (57% vs. 77%). (With a quarter of the order size, 5 of 328 crypto long-only
   rejections did; see Sensitivity, below.)
4. **Crypto trend is real before costs and gone after.** With free trading, each crypto asset's in-sample
   winner (long-only) kept a median out-of-sample Sharpe of 0.90 (all 10 positive; 5 beat buy-and-hold). At realistic
   costs the same choice falls to 0.07, and none beat buy-and-hold. Validation (below) finds the free-trading
   edge clearly above zero but not clearly above holding.
5. **Costs make rankings look more persistent than skill does.** The crypto long-only in-sample vs.
   out-of-sample correlation is 0.71 at realistic costs but 0.40 with free trading (long-short: 0.74 and
   0.52): expensive strategies lose in both periods. ETFs show almost no persistence either way (0.15 and 0.10).

### The Funnel (headline costs)

| Stage | Crypto long-only | Crypto long-short | ETFs |
| --- | --- | --- | --- |
| Tested | 1,820 (placebo 1,820) | 1,820 | 3,640 (placebo 3,640) |
| Significant in-sample, no costs | 986 (placebo 715) | 670 | 406 (placebo 332.2) |
| Still significant at realistic costs | 158 (placebo 19) | 13 | 249 (placebo 213.8) |
| Passes the Deflated Sharpe test | 0 (placebo 0) | 0 | 0 (placebo 0.8) |
| Positive out of sample | 0 (placebo 0) | 0 | 0 (placebo 0.8) |

The long-short run has no placebo. Charts: `figures/<run>_funnel.png`. The ETF placebo's 0.8 per copy means
4 false passes across 5 copies: luck occasionally gets through, which is what the test allows for.

**With free trading** (descriptive; from `site/data/<run>.json`), the same funnel does not end at zero in crypto:
long-only 1,820 → 986 → 457 pass the Deflated Sharpe test → 454 positive out of sample; long-short 670 → 11 → 8;
ETFs 406 → 0. This is the crypto trend signal described below. "Positive" is a low bar here: with free trading,
91% of all crypto long-only strategies were positive out of sample (Modeling Question, below), and the comparison
that matters is with buy-and-hold (Validation, below).

Out of sample, the crypto long-only passers had a median Sharpe of 0.87, and 252 of 457 beat buy-and-hold of
the same asset (buy-and-hold median 0.77). Shuffled prices give 340.6 passers per copy (328.0 positive, 74.6
beating buy-and-hold), and 91% of all placebo strategies were positive out of sample, the same as real data.
So with free trading, passing the test and staying positive mostly reflect crypto's rise, which the placebo
keeps; what real prices add is beating buy-and-hold more often (55% of passers vs. 22% on placebo). Counted by
coin, most passers beat holding on 6 of 10 coins (sign test p = 0.38), mainly where holding did poorly; DOGE
alone gives 93 of the 252. The passers overlap heavily (343 are moving-average rules on the same 10 coins), so
the portfolio bootstrap (Validation, below) is the fairer test: above holding, but not clearly. Long-short: 5 of
11 passers beat buy-and-hold. Source: `make details` and a per-coin count of the same rows (added after
unsealing; descriptive, no stage or threshold changed).

Out of sample, the median configuration at headline costs had a Sharpe of −0.15 (crypto long-only), −0.40
(crypto long-short) and 0.01 (ETFs), against buy-and-hold at 0.77, 0.77 and 0.56 (median asset, no costs).

### What the Deflated Sharpe Test Rejected (descriptive, after unsealing)

Because nothing passed, the last funnel stages are empty. This table shows how the strategies that reached
the test (significant with free trading and at realistic costs) did out of sample.

| | Crypto long-only | Crypto long-short | ETFs |
| --- | --- | --- | --- |
| Candidates rejected by the test | 158 | 13 | 249 |
| Positive out of sample | 103 (65%) | 11 (85%) | 143 (57%) |
| Beat buy-and-hold out of sample | 0 | 0 | 15 (6%) |
| Median Sharpe, in-sample → out of sample | 1.04 → 0.17 | 0.95 → 0.15 | 0.55 → 0.04 |
| Placebo at the same stage: positive out of sample | 10.8 of 19 (57%) | — | 165 of 213.8 (77%) |
| Buy-and-hold, out of sample | 0.77 | 0.77 | 0.56 |

Almost all candidates are slow trend rules: moving-average crossovers (144 of 158; 11 of 13; 202 of 249)
and time-series momentum.

### The Naive Researcher: Pick Each Asset's In-Sample Winner

Medians across assets (10 crypto, 20 ETFs). The luck benchmark is the best Sharpe expected from luck alone,
given the number of effective (de-duplicated) trials; the Deflated Sharpe test passes above 0.95.

| | In-sample → out of sample | Positive | Beat buy-and-hold | Luck benchmark (effective trials) | Deflated Sharpe |
| --- | --- | --- | --- | --- | --- |
| Crypto long-only, free trading | 1.77 → 0.90 | 10 of 10 | 5 of 10 | 0.37 (3) | 0.993 |
| Crypto long-only, headline costs | 1.03 → 0.07 | 5 of 10 | 0 of 10 | 0.88 (4) | 0.553 |
| Crypto long-short, free trading | 1.67 → 0.72 | 9 of 10 | 6 of 10 | 1.14 (10.5) | 0.834 |
| Crypto long-short, headline costs | 0.68 → −0.25 | 4 of 10 | 0 of 10 | 2.55 (11) | 0.000 |
| ETFs, free trading | 0.69 → −0.02 | 9 of 20 | 2 of 20 | 0.48 (11) | 0.745 |
| ETFs, headline costs | 0.60 → 0.03 | 11 of 20 | 3 of 20 | 0.54 (10) | 0.650 |

With free trading, the crypto long-only winners would pass the test (0.993) and they did hold up out of
sample. At realistic costs the same rule of thumb picks strategies that barely break even.

### Does In-Sample Rank Carry Over?

| | Crypto long-only | Crypto long-short | ETFs |
| --- | --- | --- | --- |
| Slope, out-of-sample on in-sample Sharpe (headline / free trading) | 0.57 / 0.33 | 0.74 / 0.38 | 0.14 / 0.12 |
| Correlation (headline / free trading) | 0.71 / 0.40 | 0.74 / 0.52 | 0.15 / 0.10 |
| Probability of backtest overfitting, PBO (headline / free trading) | 0.16 / 0.43 | 0.23 / 0.30 | 0.47 / 0.52 |

A slope of 1 would mean in-sample Sharpe carries over in full; 0 means it predicts nothing. PBO is the
chance that the in-sample best ranks in the bottom half on unseen data (CSCV within the in-sample period);
0.5 is a coin flip. In crypto, costs raise both persistence and the apparent reliability of the in-sample
ranking, because a high-turnover strategy pays the most in both periods. Some persistence remains with free
trading (correlation 0.40), consistent with the trend found above. ETFs are close to a coin flip either way.
Charts: `figures/<run>_shrinkage.png`.

The long-short chart has a flat row at an out-of-sample Sharpe of exactly 0: 150 of 1,820 pairs at headline
costs (101 z-score, 48 RSI, 1 moving average) lost everything in-sample (maximum drawdown 100%). Under the
limited-liability rule they stop trading, so their out-of-sample Sharpe is 0 by construction.

### What This Means

The answer to "how many profitable-looking strategies survive?" is none, and the descriptive checks show this
is not just a strict test: at the $1M setting nothing the test rejected in crypto beat buy-and-hold, and in ETFs the real
candidates did no better than ones found in shuffled prices. Crypto has a real trend signal, visible with free
trading, but realistic costs consume it. For an investor in these markets, buying and holding beat the typical
rule-based strategy by a wide margin, and no rule that could have been picked in advance reliably beat it.

### Caveats

- **At realistic costs the test's bar rises partly because of the costs.** The luck benchmark grows with how
  spread out the strategies' Sharpes are, and costs spread them out (crypto long-short: 2.55 at headline costs
  vs. 1.14 free). So "0 passed" overstates how strict luck alone would make the test. The descriptive checks
  above are what show the rejections were right.
- **The descriptive checks were written after unsealing.** They add no stage or threshold and leave every
  pre-registered number unchanged; the commit history shows the order.
- **One out-of-sample period per market.** Crypto 2023–2025 and ETFs 2018–2025 are single windows; the
  walk-forward and bootstrap checks (Validation, below) test how much the answer
  depends on them.
- **Buy-and-hold has no costs**, and all comparisons are medians across assets.
- **Five placebo copies.** The placebo averages are rough (for example, 0.8 is 4 passes in 5 copies).
- **The coins were chosen with hindsight.** The 10 crypto pairs are among today's largest; coins that
  faded or were delisted between 2019 and 2025 are not in the data. That flatters buy-and-hold and long
  trend rules (both bet on prices rising), so "nothing beat holding" partly reflects holding assets known
  to have survived. The 20 ETFs are large, long-lived funds and much less affected.

### Sensitivity: Market-Impact Coefficient (descriptive, after unsealing)

Market impact is the largest crypto cost (Core Part 1), and it rests on two assumptions: the square-root
coefficient k = 0.5 and the $1M starting account. Impact per trade is k × volatility × √(order size ÷ volume), so
halving k gives the same impact per trade as a quarter of the order size. `make sensitivity` repeats the crypto
long-only sweep and the steps above at k = 0.25 (about a $250k account) and k = 1.0 (about $4M), with everything
else unchanged. What would change the conclusions was committed before the run (the docstring of
`experiments/impact_sensitivity.py`). Checks: k = 0.5 reproduces the numbers above, and the free-trading results
are identical in all three runs, so k is the only thing that changed.

| | k = 0.25 | k = 0.5 (main) | k = 1.0 |
| --- | --- | --- | --- |
| Same impact per trade as a starting account of about | $250k | $1M | $4M |
| In-sample: impact alone (change in Sharpe) | −0.47 | −0.72 | −1.04 |
| In-sample: moving-average family at headline costs (free trading 1.22) | 0.71 | 0.53 | 0.27 |
| In-sample: buy-and-hold | 1.04 | 1.04 | 1.04 |
| Significant at realistic costs → pass the Deflated Sharpe test | 328 → 0 | 158 → 0 | 55 → 0 |
| Out of sample: median configuration at headline costs (buy-and-hold 0.77) | −0.08 | −0.15 | −0.22 |
| Out of sample: rejected candidates that beat buy-and-hold | 5 of 328 | 0 of 158 | 0 of 55 |
| Out of sample: each asset's in-sample winner (how many beat buy-and-hold) | 0.18 (0 of 10) | 0.07 (0 of 10) | −0.02 (0 of 10) |

The moving-average family is the best family at headline costs at every k. Chart:
`figures/crypto_long_only_impact_sensitivity.png`.

**The questions set before the run** (from the docstring of `experiments/impact_sensitivity.py`):

1. **Does any strategy pass the Deflated Sharpe test at headline costs?** No, at every k.
2. **Does any family's in-sample Sharpe at headline costs reach buy-and-hold's?** No. At k = 0.25 the best family
   is at 0.71 vs. 1.04.
3. **Does the median configuration reach buy-and-hold out of sample, or does any rejected candidate beat it?**
   The median configuration: no, at every k (−0.08 at k = 0.25 vs. 0.77). Any rejected candidate: yes at
   k = 0.25, where 5 of 328 (1.5%) beat buy-and-hold of the same asset; none at k = 0.5 or 1.0. So by the rule
   set in advance, this one part of the conclusion holds at $1M and $4M but not at $250k.

**What this means.** The impact assumption sets how much of the edge costs remove, not whether anything survives.
With a quarter of the order size, the best family still trails buy-and-hold by about a third, nothing passes the
test, and the typical strategy loses to holding out of sample. The one change is at $250k: "none of the rejected
strategies beat buy-and-hold" becomes "5 of 328 did", and the obvious way to choose, each asset's in-sample
winner, picked none of them (0 of 10 beat holding). Impact's cost in Sharpe does not scale in proportion to k:
halving k removes about a third of it (−0.72 → −0.47), and doubling it adds about 45% (−1.04).

**Luck baseline** (added after `results-final`). Is 5 of 328 more than luck? `make baseline` reran k = 0.25 with
5 shuffled-price copies of each coin, the same placebo as the main study, and compared the share of rejected
candidates that beat buy-and-hold. The rule, committed before the run (`experiments/impact_placebo.py`): if
shuffled prices give at least the same share, the 5 count as luck.

| Rejected candidates, out of sample (k = 0.25) | Real | Placebo (5 copies) |
| --- | --- | --- |
| Beat buy-and-hold | 5 of 328 (1.5%) | 1 of 411 (0.2%) |
| Positive | 257 of 328 (78%) | 194 of 411 (47%) |

By that rule, the 5 are above the luck baseline: shuffled prices gave a much smaller share. The evidence is thin,
though. It rests on 5 strategies against 1 (one-sided Fisher exact test, p = 0.06), and the rejected candidates are
overlapping rules on the same 10 coins, so they are not independent. The second row points the same way as the
free-trading result above: real crypto prices have a trend that shuffled prices lack. At k = 0.5 there is nothing
to compare (0 of 158 real, 0 of 95 placebo). Check: the real rows match the earlier k = 0.25 run exactly.

**In short:** at about $250k, the Deflated Sharpe test turned away a few strategies that did beat holding: more
than shuffled prices produced, but too few to be clearly more than luck. The obvious way to choose, each asset's
in-sample winner, found none of them.

**Caveats.** Only crypto long-only was rerun; in ETFs impact is already small (−0.07). The k = 1.0 run has no
placebo.

## Validation: Walk-Forward and Bootstrap

Source: `make walkforward` (experiments/validation.py), committed before its first run and run 2026-11-28;
numbers in `results/<run>/validation_summary.json`. It adds no stage or threshold to the main study. For crypto
long-only and ETFs it re-runs all 182 configurations per asset at headline costs and with free trading, on real
prices and on one shuffled-price placebo copy (the main study's, same seed). Cross-check: the in-sample winners'
median out-of-sample Sharpe matches `make details` in all four cases (0.065, 0.899, 0.026, −0.023), so
validation picks the same winners as the main study.

Placebo ranges: `make ranges` (run 2026-12-05, after these results were in, so descriptive) repeats the placebo
on five shuffled copies. Copy 0 is the one copy above, and the real-price results are unchanged. The placebo
figures below are the five copies' median and range.

### Key Findings

1. **Picking the past winner shows no clear skill beyond shuffled prices.** Re-picking the best configuration
   each year on all earlier data, the winner's record against the typical configuration fell inside or below the
   range of five shuffled copies in three of four cases. The exception is crypto at headline costs, just above
   (next finding).
2. **At realistic costs, beating the typical strategy is mostly a cost effect.** In crypto the past winner beat
   the typical configuration in 66% of asset-years (sign test p = 0.04), and 55–63% of the time on shuffled
   prices. A winner chosen after costs is a slow rule (here, 250-hour momentum or 200-hour moving averages), and
   fast rules lose to costs every year. Real prices beat every copy by 3–11 points, but the average rank (0.59)
   is inside the copies' range (0.54–0.60), and by year the winner was above the middle in 3 of 4 years
   (p = 0.31): too little to call skill.
3. **Past winners rarely beat holding.** At headline costs they beat buy-and-hold in 13% of crypto asset-years
   and 36% of ETF asset-years.
4. **Single-asset "significance" is at chance level.** The number of in-sample winners whose out-of-sample
   Sharpe range excludes zero (0, 2, 2 and 2) is within what shuffled prices give (per copy: 0–1, 0–4, 0–3 and
   2–4).
5. **One portfolio, one answer.** Trading every asset's in-sample winner with equal weight, holding did better
   at realistic costs in both markets, clearly so in crypto (difference range [−1.44, −0.04]). With free trading,
   the crypto trend portfolio's Sharpe of 1.47 is clearly above zero at every block length tested, but its edge
   over holding (+0.49) can't be told apart from noise (range [−0.00, 1.03]).

### Walk-Forward: Does Picking the Past Winner Pay?

For each test year, the configuration with the best Sharpe on all earlier years is scored in that year. At least
two years of bars must come first (2 × 8,760 hours or 2 × 252 days), which first holds in 2022 for crypto and 2008
for ETFs: two calendar years fall a few bars short of that count (exchange outages in crypto; 2005–06 had 503
trading days), so 2021 and 2007 are not test years. "Typical" is the median configuration in the test year; a rank
of 0.5 is no better than a random pick.

| | Crypto, headline | Crypto, free trading | ETFs, headline | ETFs, free trading |
| --- | --- | --- | --- | --- |
| Asset-years (test years) | 38 (2022–2025) | 38 (2022–2025) | 349 (2008–2025) | 349 (2008–2025) |
| Past winner beat the typical configuration | 66% | 53% | 50% | 50% |
| Sign test p, by asset-year | 0.036 | 0.436 | 0.585 | 0.457 |
| Years with the winner's average rank above 0.5 (sign test p) | 3 of 4 (0.312) | 4 of 4 (0.062) | 9 of 18 (0.593) | 7 of 18 (0.881) |
| Average rank | 0.59 | 0.54 | 0.50 | 0.49 |
| Past winner beat buy-and-hold | 13% | 53% | 36% | 32% |
| Placebo, 5 copies: beat the typical configuration, median (range) | 55% (55–63%) | 66% (58–76%) | 48% (47–58%) | 49% (46–53%) |
| Placebo, 5 copies: average rank, range | 0.54–0.60 | 0.55–0.65 | 0.47–0.55 | 0.48–0.52 |
| Placebo, 5 copies: beat buy-and-hold, range | 5–18% | 37–53% | 33–42% | 32–41% |

The placebo is a generous baseline. Shuffling spreads each period's overall rise evenly across its years, so the
strategies most exposed to it keep winning year after year (58–76% in crypto with free trading). Real markets
switch between bull and bear years (crypto fell in 2022 and rose in 2023), which breaks that persistence. Assets in
the same year move together, so the by-year test is the more honest one; with only 4 crypto years it has little
power (the smallest possible p is 0.0625). Charts: `figures/<run>_walkforward.png`.

### Bootstrap: Could the Out-of-Sample Result Be Luck?

Each asset's in-sample winner (as in the main study) has its out-of-sample returns resampled 2,000 times in
blocks (crypto 168 hours, ETFs 21 days), paired with buy-and-hold of the same asset on the same resamples.
"Clearly" means the 95% range excludes zero.

| | Crypto, headline | Crypto, free trading | ETFs, headline | ETFs, free trading |
| --- | --- | --- | --- | --- |
| Winner's range excludes zero | 0 of 10 | 2 of 10 | 2 of 20 | 2 of 20 |
| Placebo, 5 copies: same, median (range) | 0 (0–1) | 2 (0–4) | 1 (0–3) | 3 (2–4) |
| Winner minus buy-and-hold: clearly above / clearly below zero | 0 / 4 | 0 / 0 | 0 / 3 | 0 / 5 |
| Median width of a winner's range | 2.45 | 2.34 | 1.26 | 1.28 |
| Portfolio of winners, Sharpe (range) | 0.24 [−0.94, 1.40] | 1.47 [0.36, 2.66] | 0.18 [−0.40, 0.76] | 0.13 [−0.51, 0.80] |
| Equal-weight holding, Sharpe | 0.98 | 0.98 | 0.77 | 0.77 |
| Portfolio minus holding (range) | [−1.44, −0.04] | [−0.00, 1.03] | [−1.41, 0.15] | [−1.39, 0.02] |
| Portfolio range at half / double the block length | [−0.85, 1.35] / [−1.15, 1.47] | [0.35, 2.55] / [0.18, 2.64] | [−0.47, 0.83] / [−0.43, 0.77] | [−0.45, 0.78] / [−0.47, 0.82] |

The portfolio trades every asset's winner with equal weight over the common out-of-sample bars (crypto 26,303
hours, ETFs 2,011 days). Both it and the holding portfolio are rebalanced to equal weights each bar at no charge;
each winner's own trading costs are already in its returns. Holding a basket diversifies, so its Sharpe is higher
than the median single asset's in Core Part 2 (0.98 vs. 0.77 in crypto; 0.77 vs. 0.56 in ETFs).

The ranges are wide: a single crypto asset's three-year Sharpe is uncertain by about ±1.2 (ETFs, eight years:
about ±0.6), so one asset's out-of-sample result says little on its own. A positive Sharpe alone is not evidence
of skill in a rising market: shuffled prices, which keep each period's overall rise, give up to 4 "significant"
crypto winners with free trading. The comparison with buy-and-hold is the real test.

### What This Means

Validation confirms Core Part 2 and sharpens it. Re-picking winners every year instead of once does not help: what
looks like persistence at realistic costs is mostly the cost effect already seen in Core Part 2, and shuffled
prices produce most of it too. No asset's winner beat holding clearly, and as a portfolio, holding beat the winners
at realistic costs (clearly in crypto). Core Part 2's finding that crypto trend is real before costs holds in a
weaker form: with free trading the trend portfolio made money clearly above zero and somewhat more than holding,
but not clearly more.

### Caveats

- **Short crypto history.** Four test years (2022–2025); the by-year tests have little power.
- **The placebo is generous** (see above), and its five-copy ranges were added after the results were in
  (`make ranges`), so they describe the spread rather than test anything. Five copies show the spread, not its
  tails.
- **Asset-years are not independent**; the by-asset-year p-values overstate the evidence.
- **The bootstrap assumes the out-of-sample period is representative** of what comes next. Block length was
  checked at half and double the default; the ranges barely change.
- **Buy-and-hold has no costs**, and crypto long-short was not validated (it is not the headline run).

## External Case Study: Faber's 10-Month Rule (pre-registered)

Source: `python experiments/case_study.py --btc` and `experiments/faber_after_2009.py`, run 2026-11-28.
Full design, criteria and verdict: `notes/case_study.md` (criteria committed 2026-11-21, before any case-study
code ran).

**What the rule is.** In 2006, Mebane Faber of Cambria Investment Management published *A Quantitative Approach to Tactical Asset
Allocation* (Journal of Wealth Management, 2007). Its rule: at each month-end, hold an asset if its price is
above its average over the last 10 months; otherwise move to cash. It is the monthly version of the familiar
200-day moving average, a slow trend-following rule. Faber reported that, on data up to 2005, it gave returns
close to buy-and-hold with much lower volatility and much smaller drawdowns. The paper became the most
downloaded on SSRN and is still widely cited.

**Why it's here.** The main study tests strategies chosen on past data against data they haven't seen. This
does the same for someone else's published idea: every year since publication is data Faber could not have
fitted. It also checks the main study from outside, with one famous rule instead of a large grid.

**How it was judged.** Before running anything, the main rule (monthly, filled at the next month's first open,
ETF costs, cash earning 0%) was fixed and scored on SPY and five other ETFs from 2008 to 2025, against buy-and-hold
of the same ETF. Each criterion tests part of Faber's claim:

1. Much smaller losses: SPY's maximum drawdown at most half of buy-and-hold's.
2. Similar return for the risk: SPY's Sharpe no more than 0.1 below buy-and-hold's.
3. Across asset classes, not just US stocks: a smaller drawdown on at least 4 of the 6 ETFs.

All three pass: holds up. 1 and 3 pass but 2 fails: partly holds up. 1 or 3 fails: doesn't hold up.

**Results.** For Faber's rule, returns, Sharpe ratios and drawdowns are measured on month-end closes, as the rule
trades monthly. Daily closes show deeper drawdowns (SPY buy-and-hold: 52.3% on daily closes vs. 48.2% month-end;
see `notes/case_study.md`).

- **Verdict: holds up.** SPY's maximum drawdown was 23.1% vs. 48.2% for buy-and-hold (limit 24.1%), its Sharpe
  0.76 vs. 0.75, and the rule had a smaller drawdown on all 6 ETFs.
- **But it costs return.** SPY earned 8.1% a year vs. 11.0%; the rule earned less on five of six ETFs, and its
  Sharpe was higher on three and lower on three.
- **The pass rests on 2008–09.** Scored from 2010 (descriptive, after the run), SPY's month-end drawdown is about the
  same as buy-and-hold's (23.1% vs. 23.9%; the 2020 crash was deeper on daily closes), its Sharpe lower (0.72 vs.
  0.99) and its return about half (7.8% vs. 14.0%).
- **BTC golden cross (50/200), 2023–2025: does not hold up.** Sharpe 0.64 vs. 1.42 and drawdown 38.5% vs. 32.0%.

**Why it matters.** This matches the main study: slow trend rules don't reliably beat buy-and-hold on Sharpe in ETFs. What
Faber's rule offers is a smaller worst loss, like insurance, and in this sample that came from one crash. A
rule can pass a fair test and still be weaker than it looks.

## Modeling Question: Can a Model Pick the Survivors?

Source: `make model` (experiments/train_survival_model.py; the model is in bt/survival_model.py), committed
before its first run and run 2026-11-30; numbers in `results/<run>/model_summary.json`. Buy-and-hold comes from
the main study's own function and matches Core Part 2 (0.771 crypto, 0.558 ETFs), and the smoke test checks that
the model's in-sample and out-of-sample Sharpes are the main sweep's.

**The question.** Can in-sample traits predict which strategies survive out of sample (Sharpe above zero) better
than the in-sample Sharpe alone?

**Design.** The model is trained only on data from before the out-of-sample period. The in-sample period is split
at 2021-01-01 (crypto) and 2011-07-01 (ETFs); features come from the first part and survival from the second.
The fitted model then predicts out-of-sample survival from features over the whole in-sample period, so no
out-of-sample result, from any asset, is used to fit it. Features: Sharpe, its probability of being above zero,
volatility, maximum drawdown, time in the market, cost sensitivity (Sharpe at headline costs minus Sharpe with
free trading), how a setting compares with its nearest neighbours in the grid, and strategy family; the fitted
models see each one as its rank within the asset. Four rungs: the in-sample Sharpe (naive), cost sensitivity
alone, logistic regression and boosted trees. Everything runs at headline costs and with free trading, on real
prices and on the main study's shuffled-price placebo. `make ranges` (run 2026-12-05, after these results were
in, so descriptive) repeats the placebo on five shuffled copies, each scored on its own; copy 0 is the main
study's, and the real-price results are unchanged.

**Scores.** AUC within each asset, averaged: the chance that the score ranks a surviving strategy above one that
doesn't (0.5 = a coin flip). The filter test: in each asset, the top 10% of strategies by score (18 of 182),
their mean out-of-sample Sharpe (median across assets), and on how many assets these picks did better than the
naive picks (one-sided sign test).

### Key Findings

1. **No model beats the in-sample Sharpe by more than shuffled prices allow.** In no market or cost setting does a
   fitted model clearly beat the naive pick. The closest, logistic regression in crypto at realistic costs (picks'
   Sharpe 0.23 vs. 0.17, better on 8 of 10 assets, p = 0.055), does as well on shuffled prices: better on 7–9 of
   10 in each of five copies, median Sharpe 0.19 vs. −0.00.
2. **At realistic costs in crypto, every score ranks survivors well, and shuffled prices can too** (AUC
   0.804–0.878 real; per copy 0.673–0.904, medians 0.699–0.796). It is the cost effect again: cheap strategies
   lose less to costs in both periods. Real prices rank better than the typical copy, but every fitted rung is
   inside the copies' range; only the naive Sharpe (0.862) is above all five (0.692–0.850).
3. **With free trading in crypto, the plain in-sample Sharpe does best** (AUC 0.805 vs. 0.561–0.644 on five
   shuffled copies), consistent with the trend found in Core Part 2 and Validation. The fitted models do worse
   (0.559–0.602): what they learned from 2019–2022 did not carry into 2023–2025 (logistic regression: fit 0.80,
   test 0.60), and boosted trees overfit (fit 0.96, test 0.56).
4. **In ETFs every score is close to chance** (AUC 0.470–0.579), and shuffled prices score about the same or
   higher (copy medians 0.477–0.624).
5. **At realistic costs, the picks almost never beat holding.** In crypto none of the top picks beat
   buy-and-hold of the same asset (0% for every rung); in ETFs 8–11% did. With free trading, the crypto picks'
   median Sharpe (0.74–0.88) is close to buy-and-hold's 0.77, and 41–48% of the picks beat it.

### Results by Rung

Headline = the realistic cost setting of Core Part 1; Free = free trading. AUC within each asset, with the median
of the five placebo copies in brackets (ranges in the table after each market). Top-10% Sharpe: median across
assets of the picks' mean out-of-sample Sharpe. Beat naive: assets where the picks did better than the naive picks
(sign test p).

Crypto long-only (10 assets; AVAX and SOL are predicted but have too little history before 2021 to train on):

| Rung | Headline: AUC | Headline: top-10% Sharpe | Headline: beat naive | Free: AUC | Free: top-10% Sharpe | Free: beat naive |
| --- | --- | --- | --- | --- | --- | --- |
| In-sample Sharpe (naive) | 0.862 (0.714) | 0.17 | — | 0.805 (0.599) | 0.88 | — |
| Cost sensitivity only | 0.878 (0.796) | 0.22 | 7 of 10 (0.17) | 0.486 (0.586) | 0.75 | 4 of 10 (0.83) |
| Logistic regression | 0.851 (0.703) | 0.23 | 8 of 10 (0.055) | 0.602 (0.651) | 0.82 | 4 of 10 (0.83) |
| Boosted trees | 0.804 (0.699) | 0.13 | 2 of 10 (0.99) | 0.559 (0.613) | 0.74 | 2 of 10 (0.99) |

Crypto placebo, each of the five copies alone (range):

| Rung | Headline: AUC | Headline: top-10% Sharpe | Headline: beat naive | Free: AUC | Free: top-10% Sharpe | Free: beat naive |
| --- | --- | --- | --- | --- | --- | --- |
| In-sample Sharpe (naive) | 0.692–0.850 | −0.02–0.43 | — | 0.561–0.644 | 0.59–0.89 | — |
| Cost sensitivity only | 0.757–0.904 | 0.02–0.53 | 7–10 of 10 | 0.567–0.736 | 0.43–0.87 | 2–7 of 10 |
| Logistic regression | 0.692–0.891 | −0.01–0.51 | 7–9 of 10 | 0.609–0.814 | 0.45–0.79 | 2–7 of 10 |
| Boosted trees | 0.673–0.872 | 0.08–0.47 | 4–10 of 10 | 0.586–0.819 | 0.45–0.81 | 4–8 of 10 |

ETFs (20 assets; XLRE is predicted but has too little history before 2011 to train on):

| Rung | Headline: AUC | Headline: top-10% Sharpe | Headline: beat naive | Free: AUC | Free: top-10% Sharpe | Free: beat naive |
| --- | --- | --- | --- | --- | --- | --- |
| In-sample Sharpe (naive) | 0.550 (0.596) | 0.02 | — | 0.543 (0.624) | 0.06 | — |
| Cost sensitivity only | 0.470 (0.517) | −0.02 | 5 of 20 (0.99) | 0.485 (0.477) | 0.02 | 4 of 20 (1.00) |
| Logistic regression | 0.579 (0.563) | 0.01 | 9 of 20 (0.75) | 0.536 (0.609) | 0.04 | 10 of 20 (0.59) |
| Boosted trees | 0.552 (0.574) | −0.01 | 9 of 20 (0.75) | 0.527 (0.591) | 0.02 | 9 of 20 (0.75) |

ETF placebo, each of the five copies alone (range):

| Rung | Headline: AUC | Headline: top-10% Sharpe | Headline: beat naive | Free: AUC | Free: top-10% Sharpe | Free: beat naive |
| --- | --- | --- | --- | --- | --- | --- |
| In-sample Sharpe (naive) | 0.572–0.703 | 0.09–0.22 | — | 0.571–0.666 | 0.08–0.23 | — |
| Cost sensitivity only | 0.501–0.585 | −0.04–0.11 | 2–10 of 20 | 0.462–0.565 | −0.04–0.11 | 4–8 of 20 |
| Logistic regression | 0.495–0.673 | 0.04–0.21 | 1–14 of 20 | 0.374–0.635 | −0.02–0.22 | 3–14 of 20 |
| Boosted trees | 0.501–0.677 | 0.01–0.19 | 0–14 of 20 | 0.430–0.636 | 0.07–0.23 | 2–10 of 20 |

Buy-and-hold, median asset, out of sample: 0.77 (crypto), 0.56 (ETFs). Share of strategies surviving out of
sample: crypto 41% at headline costs and 91% with free trading; ETFs 51% and 54%. Boosted trees fit their training
data far better than they predict (crypto 0.98 → 0.80 at headline costs and 0.96 → 0.56 with free trading; ETFs
0.82 → 0.55 and 0.83 → 0.53): the overfitting the ladder is meant to expose. Charts: `figures/<run>_model.png`.

### What This Means

The answer to the modeling question is no: in-sample traits do not predict survival better than the in-sample
Sharpe in any way that shuffled prices can't reproduce. What looks like predictive power at realistic costs is the
cost lesson of Core Part 1 (avoid strategies that trade a lot), and more flexible models mostly overfit. This
agrees with the rest of the study: the only real signal found is crypto trend with free trading, and the plain
in-sample Sharpe already captures it.

### Caveats

- **One out-of-sample period, few assets.** The per-asset sign tests have 10 (crypto) or 20 (ETFs) assets, so only
  large differences can show up.
- **"Survive" means a Sharpe above zero,** not beating buy-and-hold; the picks' record against holding is reported
  separately.
- **The placebo ranges were added after the fact.** The five-copy ranges (`make ranges`) came after these results,
  so they are descriptive. They show that the main study's one copy sat at the high end of the placebo AUCs in
  crypto at realistic costs. The comparison that tests skill, picks against the naive pick, still shows no edge.
- **The features overlap** (a setting's Sharpe, its neighbours' Sharpe and the gap between them), so the logistic
  coefficients are best read as a pattern: at realistic costs in crypto the model leaned on the neighbours' Sharpe
  and on cost sensitivity, and in ETFs on spending less time in the market.
- **No neural-network rung.** It was cut for time; with the simpler fitted rungs at chance or overfitting, it
  would be unlikely to change the answer.

## Engine

- Benchmark on my laptop (5,000 bars, all costs on): Python 118.6 ms vs. C++ 1.04 ms per backtest, 114× faster;
  all 182 configurations on one asset in 0.133 s.
- Full study: 262,080 backtests (182 configurations × 36 cost settings × 40 asset-runs) plus 54,600 on placebo
  data, in about 42 minutes on my laptop.
