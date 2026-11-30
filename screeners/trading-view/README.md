# TradingView Pine Screener setups

Pine Screener (tradingview.com/pine-screener) runs one Pine script across a watchlist or an index (for example the
S&P 500) and shows the script's plots as sortable, filterable columns. A screener here is a saved setup: which
script to run, on what universe and timeframe, which filters to apply, and how to read the columns.

The screeners use the same Pine scripts as the chart indicators. There is one source of truth per script, in
`indicators/trading-view/`, so a screener can't drift from what the chart shows. Each setup below names its script
and version.

Limits that apply to every Pine Screener setup:
- Premium plan or above; one script per scan.
- Only the last ~500 bars are read. On 1D that is about 2 years, so per-stock history is thin (3-8 earnings reports).
- Standard timeframes only. Columns are numbers only (no text or tables), so read the details on the chart.
- No options data. Implied vol and expected move have to come from IBKR.

| Setup | Script | Status |
|---|---|---|
| [Earnings hold](earnings_hold.md) | `indicators/trading-view/earnings_reaction.pine` (Earnings Reaction v2.6) | Live; tested on the S&P 500 2026-11-29 |
| [Earnings prep](earnings_prep.md) | `indicators/trading-view/earnings_prep.pine` (Earnings Prep v1.0) | Live; tested on the S&P 500 2026-11-29 |
