# trading-research-indicators

TradingView Pine Script indicators and the research studies behind them (ES / index options, earnings reactions).
Layout: `indicators/trading-view/` holds the Pine scripts (one file per TradingView indicator, retired ones in
`retired/`); `screeners/trading-view/` holds Pine Screener setups (which script, universe, filters, how to read the
columns); `research/` holds the study code and results each indicator is based on.

Private. Working copy lives on the Mac at `~/workspace/projects/trading-research/es-leadlag/`; raw price data is
kept there and is not in this repo (see `.gitignore`).

## Indicators (`indicators/trading-view/`)

| File | TradingView name | Version | What it does | Tested? |
|---|---|---|---|---|
| `key_levels.pine` | Key Levels & S/R Zones | v9.7 | Session, prior day / week / month / quarter, 20-day levels, VWAP, ORH/ORL, range width and position | Study 9 / 10 (prior-quarter low holds, prior-week high breakouts fade) |
| `global_regime.pine` | Global Regime | v1.6 | 10/20 EMA trend clocks, daily EMAs on intraday charts, cross labels, regime arrows; Auto preset reads the regime one timeframe above the chart (untested below daily) | Regime study |
| `vol_regime.pine` | Vol Regime (VIX) | v1.4 | VIX band 18-28, term structure, card 1.6 gate | Card study (card 1.6 passes) |
| `daily_regime.pine` | ES Daily Bias | v3.4 | Morning bias from S&P signals (context, not a trigger) | Bias study |
| `trendline_breaks.pine` | Trendlines & Breaks | v9.7 | Auto trendlines, live current-trend lines (labelled with timeframe and span), break / retest labels, "trend now" row comparing the current leg with the higher-timeframe regime | Study 7: no edge, drawing aid only |
| `earnings_reaction.pine` | Earnings Reaction | v2.8 | Stocks: reaction-day levels, this stock's own hold / extend history, live pre/after-market mode, report history table, Pine Screener columns with evidence tier | Study 11c |
| `earnings_prep.pine` | Earnings Prep | v1.2 | Stocks, before a report: typical / largest reaction, up vs down, how often the gap held, run-up; built for Pine Screener | Study 11c method (descriptive) |
| `es_movers.pine` | ES Movers | v1.6 | ES / index futures, intraday: live table of the top S&P weights (5–39 stocks, default 20; two columns above 20; AH% / Pre% column and totals outside regular hours; show/hide columns) — each stock's Chg% and the ES points it adds or takes away, plus a read (leaders carrying / broad / against / one name dominating). Weights from Slickcharts 2026-12-23, refresh quarterly | Descriptive context only — untested |
| `retired/expected_move.pine` | Expected Move Bands | v3 | Retired 2026-11-29 (noise; strikes picked by delta) | — |

Every indicator follows the same rule: each signal, label and alert explains what it means and what to do next,
with an always-visible on-chart box.

All indicators have a **Follow the visible chart range** setting (on by default since 2026-12-10): lines, labels and the box follow what is on screen, so scrolling back shows that period and the box describes the last bar in view. Alerts always use the latest bar. Note: TradingView pins each chart's copy of a script to the version it was added with; after a new save, check the chart uses the latest version (legend → source code shows "historical version" if not) and re-add it if needed.

## Screeners (`screeners/trading-view/`)

| Setup | Script | What it finds |
|---|---|---|
| [Earnings hold](screeners/trading-view/earnings_hold.md) | Earnings Reaction v2.6 | S&P 500 / Nasdaq 100 names in the 20 days after earnings: is the reaction holding, and how often have gaps of that size held |
| [Earnings prep](screeners/trading-view/earnings_prep.md) | Earnings Prep v1.0 | Holdings or names reporting soon: how big their reactions usually are, which way, and whether the gap held |

## Research (`research/`)

| Folder | Topic |
|---|---|
| `leadlag_reversal/` | ES / NQ lead-lag and reversal confirmation |
| `bias/` | ES daily bias signals |
| `regime_study/` | Trend regime (EMA clocks) across symbols |
| `vol_study/` | VIX regimes |
| `card_study/` | Playbook card tests (Studies A, B, C, D, I) |
| `intraday_study/` | Intraday level / trendline tests (Studies 7, 8, 9) |
| `study10/` | Earnings levels and higher-timeframe levels, Mag 7 + SPY / QQQ / IWM |
| `study11/` | PEAD cards 2.4 / 2.6, price-only reactions (11b), hold / extend odds (11c) |

Pass rule used throughout: n >= 30, |t| >= 2, both chronological halves the same sign; |t| >= 3 when many cells are tested.

Write-ups: Notion pages "Studies" and "PEAD & Earnings Reaction — Research Findings".
Historical results, not trade recommendations.

## Updating

Edit the `.pine` file in `indicators/trading-view/`, paste or patch it into the TradingView Pine Editor, save, then commit here with the version
number from the file header.
