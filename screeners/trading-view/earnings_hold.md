# Earnings hold screener

**Script:** Earnings Reaction v2.6 (`indicators/trading-view/earnings_reaction.pine`), under My scripts in Pine Screener.
**Universe:** S&P 500 or Nasdaq 100 (index), or a watchlist of your holdings.
**Timeframe:** 1D. Scan after the regular-session close.
**Research:** Study 11c (`research/study11/`), re-run 2026-11-29 with the v2.4 reaction-day rule.

## What it finds

Stocks that reported earnings in the last ~20 trading days and whether the reaction is holding. "Holding" means
price has not gone back to the pre-earnings close. In the 14-stock study (873 reports, 2007-2026), 2-10% reactions
in either direction held for 20 days more often than a random level at the same distance. Down moves are the
stronger case, and both edges are weaker after 2018. Moves under 2% usually refill. Moves over 10% usually hold,
but no better than a random level that far away.

## Columns (scan order)

| # | Column | How to read it |
|---|---|---|
| 1 | Evidence tier | 3 = gap intact, 2-10% move, and this stock's own record agrees (n >= 5, held at least as often as its normal days). 2 = study edge only. 1 = gap intact but no edge at this size. 0 = gap filled or no recent report. Sort by this. |
| 2 | Days since reaction | 0 = today. The odds cover 20 trading days. |
| 3 | State | 1 = holding, reaction-day extreme intact. 2 = gap intact but extreme broken (weakening). 3 = gap filled. 0 = none. |
| 4 | Reaction % | Reaction-day close vs pre-earnings close. Fixed once that day closes; sets the size bucket. |
| 5 | Since reaction % | Today vs reaction-day close, signed in the move's direction: + = kept going, - = giving back. |
| 6 | Total move % | Today vs pre-earnings close, raw. A sign flip means the gap filled. |
| 7 | Held 20d: this stock % | This stock's past reactions, same direction and size. In the screener this covers only ~2 years (66.7% = 2 of 3). |
| 8 | Held 20d: study % | 14-stock study at this move size. |
| 9 | Held 20d: random % | A random level at the same distance on normal days. Compare with column 8: the gap between them is the edge. |
| 10 | Extended 20d: study % | How often the move went a further half-move within 20 days. |

On the chart (Data Window): cushion to the pre-earnings close in ATRs and %, days to next report (estimated as
last report + 91 days when TradingView has no date), n, this stock's edge vs its normal days, gap held, and
reaction-day extreme broken.

## Suggested filters

- **Post-earnings holds:** Evidence tier >= 2, State = 1, Days since 1-15.
- **Near the line:** State 1-2, then check cushion on the chart (under 1 ATR = within a normal day's range).
- **Reporting soon (holdings watchlist):** use the chart's history table for typical reaction size and hold rate.

Alert conditions usable as filters: "Screener: evidence tier 2 or 3", "Screener: earnings gap intact (reaction day 0-20)",
"Screener: testing the pre-earnings close (cushion under 1 ATR)", "Screener: reports within 10 days".

## Workflow

1. Scan, filter, sort by Evidence tier.
2. Open the top 3-5 names on a daily chart with Earnings Reaction. The box and history table show every past
   report: reaction, EPS vs estimate, +1w / +2w / +1m / +2m, and whether the gap held 20 days.
3. Any options decision (IV, expected move, strikes) is separate. Pine has no options data.

## Reaction day

TradingView's earnings stamp is often one bar late for before-open reporters. Since v2.4 the script checks the
stamped bar against the bars before and after it, and moves to a neighbour only when that bar has both the biggest
opening gap and at least the stamped bar's volume. On 932 reports this moves 18% of reports and keeps the stamp
97% of the time when gap and volume disagree (`research/study11/rday.py`). Verified on DE and ADI against IBKR
prices.

## History

- v2.3: first screener columns.
- v2.4: reaction-day fix, evidence tier, cushion in ATRs.
- v2.5: since-reaction and total-move columns.
- v2.6: plain held / random / extended percentages instead of point differences.

Historical frequencies, not predictions or trade recommendations. Not financial advice.
