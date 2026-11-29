# ES lead-lag check

Sample: 2025-05-28 to 2026-11-27 (390 sessions), 5-minute bars, RTH.

## Event tests

| test                                       | group             |     n |   avg_15m_pts |   win_15m_% |   avg_30m_pts |   win_30m_% |   t_30m |   avg_60m_pts |   win_60m_% |   ES_reclaims_VWAP_12b_% |   ES_loses_VWAP_12b_% |
|:-------------------------------------------|:------------------|------:|--------------:|------------:|--------------:|------------:|--------:|--------------:|------------:|-------------------------:|----------------------:|
| A NQ reclaims VWAP first (bull)            | signal            |   211 |          0.07 |        49.8 |          0.24 |        49.5 |    0.28 |          1.29 |        49.5 |                     70.6 |                 nan   |
| A NQ reclaims VWAP first (bull)            | baseline          |  9066 |         -0.13 |        49.3 |         -0.28 |        49.8 |   -1.94 |         -0.55 |        49.9 |                     37.3 |                 nan   |
| A NQ reclaims VWAP first (bull)            | 1st half edge 30m |    96 |        nan    |       nan   |          0.03 |       nan   |  nan    |        nan    |       nan   |                    nan   |                 nan   |
| A NQ reclaims VWAP first (bull)            | 2nd half edge 30m |   114 |        nan    |       nan   |          0.92 |       nan   |  nan    |        nan    |       nan   |                    nan   |                 nan   |
| A NQ loses VWAP first (bear)               | signal            |   201 |          0.78 |        50   |          0.67 |        48.5 |    0.74 |          2.11 |        49   |                    nan   |                  63.2 |
| A NQ loses VWAP first (bear)               | baseline          | 11529 |         -0.04 |        45.9 |         -0.07 |        45.4 |   -0.77 |          0.02 |        45.1 |                    nan   |                  30.3 |
| A NQ loses VWAP first (bear)               | 1st half edge 30m |   105 |        nan    |       nan   |          0.36 |       nan   |  nan    |        nan    |       nan   |                    nan   |                 nan   |
| A NQ loses VWAP first (bear)               | 2nd half edge 30m |    95 |        nan    |       nan   |          1.16 |       nan   |  nan    |        nan    |       nan   |                    nan   |                 nan   |
| A SMH reclaims VWAP first (bull)           | signal            |   287 |         -0.35 |        45.6 |         -0.68 |        45.6 |   -0.82 |         -1.72 |        46   |                     59.9 |                 nan   |
| A SMH reclaims VWAP first (bull)           | baseline          |  8947 |         -0.14 |        49.2 |         -0.28 |        49.8 |   -1.96 |         -0.56 |        49.8 |                     36.9 |                 nan   |
| A SMH reclaims VWAP first (bull)           | 1st half edge 30m |   145 |        nan    |       nan   |         -0.38 |       nan   |  nan    |        nan    |       nan   |                    nan   |                 nan   |
| A SMH reclaims VWAP first (bull)           | 2nd half edge 30m |   142 |        nan    |       nan   |         -0.41 |       nan   |  nan    |        nan    |       nan   |                    nan   |                 nan   |
| A SMH loses VWAP first (bear)              | signal            |   276 |          0.41 |        48.9 |          0.78 |        49.1 |    1.11 |          0.93 |        48.7 |                    nan   |                  48.9 |
| A SMH loses VWAP first (bear)              | baseline          | 11317 |         -0.04 |        45.8 |         -0.07 |        45.3 |   -0.77 |          0.03 |        45   |                    nan   |                  29.9 |
| A SMH loses VWAP first (bear)              | 1st half edge 30m |   140 |        nan    |       nan   |          1.07 |       nan   |  nan    |        nan    |       nan   |                    nan   |                 nan   |
| A SMH loses VWAP first (bear)              | 2nd half edge 30m |   135 |        nan    |       nan   |          0.63 |       nan   |  nan    |        nan    |       nan   |                    nan   |                 nan   |
| B ES new low, VIX no new high (bull)       | signal            |   383 |          0.32 |        52   |          0.94 |        53.3 |    1.4  |          0.37 |        51.7 |                    nan   |                 nan   |
| B ES new low, VIX no new high (bull)       | baseline          |   637 |         -0.08 |        51.6 |          0.09 |        52.1 |    0.16 |         -0.94 |        49   |                    nan   |                 nan   |
| B ES new low, VIX no new high (bull)       | 1st half edge 30m |   183 |        nan    |       nan   |          1.75 |       nan   |  nan    |        nan    |       nan   |                    nan   |                 nan   |
| B ES new low, VIX no new high (bull)       | 2nd half edge 30m |   200 |        nan    |       nan   |          0.09 |       nan   |  nan    |        nan    |       nan   |                    nan   |                 nan   |
| B ES new high, VIX no new low (bear)       | signal            |   528 |         -0.16 |        43.4 |         -0.05 |        43.3 |   -0.11 |         -0.09 |        41.6 |                    nan   |                 nan   |
| B ES new high, VIX no new low (bear)       | baseline          |   834 |          0.03 |        46.3 |          0    |        44.2 |    0    |         -0.22 |        42   |                    nan   |                 nan   |
| B ES new high, VIX no new low (bear)       | 1st half edge 30m |   276 |        nan    |       nan   |         -0.11 |       nan   |  nan    |        nan    |       nan   |                    nan   |                 nan   |
| B ES new high, VIX no new low (bear)       | 2nd half edge 30m |   251 |        nan    |       nan   |          0.03 |       nan   |  nan    |        nan    |       nan   |                    nan   |                 nan   |
| C TICK extreme low, ES no new low (bull)   | signal            |   189 |         -0.92 |        48.1 |         -0.77 |        49.2 |   -0.62 |         -1.67 |        51.9 |                    nan   |                 nan   |
| C TICK extreme low, ES no new low (bull)   | baseline          |   301 |         -0.17 |        50.2 |          0.17 |        51.8 |    0.17 |         -0.35 |        53.5 |                    nan   |                 nan   |
| C TICK extreme low, ES no new low (bull)   | 1st half edge 30m |   117 |        nan    |       nan   |         -0.45 |       nan   |  nan    |        nan    |       nan   |                    nan   |                 nan   |
| C TICK extreme low, ES no new low (bull)   | 2nd half edge 30m |    72 |        nan    |       nan   |         -1.89 |       nan   |  nan    |        nan    |       nan   |                    nan   |                 nan   |
| C TICK extreme high, ES no new high (bear) | signal            |   156 |          0.63 |        54.5 |          0.46 |        48.4 |    0.36 |          0.85 |        53.5 |                    nan   |                 nan   |
| C TICK extreme high, ES no new high (bear) | baseline          |   285 |         -0.74 |        47   |         -0.26 |        49.3 |   -0.27 |          0.15 |        51.1 |                    nan   |                 nan   |
| C TICK extreme high, ES no new high (bear) | 1st half edge 30m |    60 |        nan    |       nan   |          1.82 |       nan   |  nan    |        nan    |       nan   |                    nan   |                 nan   |
| C TICK extreme high, ES no new high (bear) | 2nd half edge 30m |    95 |        nan    |       nan   |          0.04 |       nan   |  nan    |        nan    |       nan   |                    nan   |                 nan   |

## Lead-lag correlation (5-minute returns)

| symbol   |   X leads 0 |   X leads 1 |   X leads 2 |   X leads 3 |   X leads 4 |   X leads 5 |   X leads 6 |   ES leads 1 |   ES leads 2 |   ES leads 3 |
|:---------|------------:|------------:|------------:|------------:|------------:|------------:|------------:|-------------:|-------------:|-------------:|
| NQ       |       0.935 |       0.002 |       0.002 |      -0.002 |       0.011 |      -0.028 |       0.003 |        0.006 |        0.004 |       -0.001 |
| SMH      |       0.773 |       0.013 |       0.004 |      -0.006 |       0.011 |      -0.018 |      -0     |        0.009 |       -0.001 |       -0.003 |
| VIX      |      -0.83  |      -0.014 |      -0.01  |      -0.003 |      -0.002 |       0.026 |      -0.009 |       -0.077 |        0.004 |        0.009 |

## How to read this

- **signal vs baseline**: baseline = the same situation *without* the signal (e.g. ES below VWAP
  for 3+ bars, whether or not the leader reclaimed). The edge is **signal minus baseline**, not the
  signal's raw average. Points are signed so positive = moved the way the signal predicted.
- **win_%**: share of events where ES moved the predicted way over that horizon.
- **t_30m**: rough significance of the 30-minute average. |t| >= 2 is worth a look; under 1.5 is noise.
- **1st / 2nd half edge**: the 30-minute edge vs baseline in each half of the sample. A real effect
  shows the same sign in both halves. One strong half and one flat/negative half = probably luck.
- **n**: under ~30 events, treat any result as anecdotal.
- **Correlation table**: "X leads k" = corr(ES return now, X return k bars earlier). Lag 0 is just
  co-movement. A real leader shows a meaningful *positive* value at k >= 1 (VIX: negative), and
  higher than "ES leads k". Values under ~0.05 are effectively zero on 5-minute data.

## What counts as a pass (worth a ✓ in the TradingView table)
1. n >= 30, 2. edge vs baseline > ~1 ES point at 30 minutes, 3. t_30m >= 2,
4. same sign in both halves. Anything else stays out of the indicator for now.

Caveats: RTH only (9:30-16:00 ET); costs/slippage not included; ES/NQ stitched across quarterly
contracts (rolls 8 days before expiry, each day uses one contract, so returns are unaffected).
