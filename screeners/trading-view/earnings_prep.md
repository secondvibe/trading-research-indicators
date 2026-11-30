# Earnings prep screener

**Script:** Earnings Prep v1.0 (`indicators/trading-view/earnings_prep.pine`), under My scripts in Pine Screener.
**Universe:** a watchlist: your holdings, or "Reporting this week" built from TradingView's Stock Screener
("Upcoming earnings date" filter). It also runs on an index, but the report dates are estimates there (see below).
**Timeframe:** 1D.
**Use it:** 1-2 weeks before reports. After a stock reports, switch to the [Earnings hold](earnings_hold.md) screener.

## What it shows

How each stock has reacted to its recent earnings reports (the last 8, about 2 years in Pine Screener): how big the
reactions were, which way they went, and how often the reaction-day gap held. It doesn't predict the next
reaction. It tells you what range a position held through the report has historically had to absorb.

## Columns

| # | Column | How to read it |
|---|---|---|
| 1 | Days to next report | Calendar days. Inside Pine Screener this is an ESTIMATE (last report + 91 days) and can be off by a week or more. Negative = due now or overdue. |
| 2 | Next date published | 1 = real date (chart only), 0 = estimate. In Pine Screener it is always 0. |
| 3 | Typical reaction % | Average size of the reaction-day move (ignoring direction). |
| 4 | Largest reaction % | Biggest reaction in the window. |
| 5 | Typical reaction in normal days | Typical reaction divided by the daily ATR before each report: how many normal days of movement one report delivers. |
| 6 | Up reactions % | Share of reactions that went up. 50 = no lean. |
| 7 | Gap held 20d % | Share of completed reactions where price did not go back to the pre-earnings close within 20 trading days. |
| 8 | Last reaction % | The most recent report's reaction, signed. |
| 9 | Run-up into earnings % | Last 20 days. Meaningful while the report is still ahead. |
| 10 | Reports used (n) | Usually 8. |

## Reliable dates

Pine Screener does not supply the next earnings date, so column 1 is an estimate. For an exact list:
1. TradingView Stock Screener → filter "Upcoming earnings date" = this week / next week.
2. Add the results to a watchlist ("Reporting this week").
3. Run Earnings Prep in Pine Screener on that watchlist.
On a daily chart the box uses TradingView's real next date when it has one.

## On the chart

The box reads it out in plain words: next report date, typical and largest move, up vs down, gap held X of N, run-up,
and what to do with it (size a position held through the report for the typical move, knowing the largest).

Reaction day uses the same gap + volume confirmation as Earnings Reaction v2.4+. When the most recent report is
stamped on the latest bar, a provisional reading is used until the next bar confirms it.

Alert: "Earnings within 7 days".

Historical frequencies, not predictions or trade recommendations. Not financial advice.
