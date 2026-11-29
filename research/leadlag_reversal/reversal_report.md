# ES reversal study

## Intraday (2025-05-28 to 2026-11-27, 390 sessions, 5-minute bars)

### Triggers alone

| setup                              |    n |   win_% |   avg_R |     t |   pts_30m |   pts_60m |   pts_120m |   avg_risk_pts | halves        |
|:-----------------------------------|-----:|--------:|--------:|------:|----------:|----------:|-----------:|---------------:|:--------------|
| BASELINE random entry (both sides) | 3000 |    33.9 |   0.017 |  0.64 |     -0.02 |      0.21 |       0.7  |           3.77 | +0.02 / +0.01 |
| T1 failed break PDL/PDH (long)     |  202 |    39.6 |  -0.025 | -0.3  |     -0.54 |      0.57 |      -1.47 |          16.13 | -0.04 / -0.01 |
| T1 failed break PDL/PDH (short)    |  247 |    36.4 |  -0.016 | -0.2  |     -0.7  |     -0.99 |      -0.89 |          13.12 | +0.01 / -0.05 |
| T2 failed break ONL/ONH (long)     |  269 |    40.1 |  -0.036 | -0.5  |     -0.82 |     -0.97 |       0.42 |          14.33 | +0.02 / -0.08 |
| T2 failed break ONL/ONH (short)    |  298 |    33.9 |  -0.086 | -1.19 |      0.47 |      0.7  |       2.6  |          11.1  | -0.11 / -0.06 |
| T3 opening-range failure (long)    |  353 |    41.6 |   0.021 |  0.33 |     -0.5  |     -0.02 |       0.58 |          12.14 | +0.11 / -0.05 |
| T3 opening-range failure (short)   |  376 |    40.4 |   0.002 |  0.03 |     -0.06 |      0.72 |      -0.02 |          10.7  | +0.01 / -0.01 |
| T4 VWAP 2σ snap-back (long)        |  505 |    40.4 |  -0.056 | -1.06 |     -0.71 |     -0.71 |      -0.99 |          14.51 | -0.10 / -0.01 |
| T4 VWAP 2σ snap-back (short)       |  438 |    40.9 |   0.104 |  1.62 |      0.27 |      1.11 |       1.36 |          12.06 | +0.08 / +0.13 |
| T5 volume climax rejection (long)  |   13 |    46.2 |   0.148 |  0.4  |     -4.06 |     -4.67 |       9.28 |          14.38 | +0.63 / -0.62 |
| T5 volume climax rejection (short) |    9 |    22.2 |  -0.36  | -1.06 |     -1.31 |     -3.67 |      -2.8  |          13.28 | -0.87 / +0.28 |
| T6 gap failure (long)              |   63 |    44.4 |   0.002 |  0.01 |     -2.27 |     -2.96 |      -1.17 |          27.13 | +0.03 / -0.02 |
| T6 gap failure (short)             |   69 |    30.4 |  -0.158 | -1.22 |     -1.13 |     -3.14 |      -3.78 |          23.66 | +0.28 / -0.56 |
| T1 failed break PDL/PDH (both)     |  449 |    37.9 |  -0.02  | -0.35 |     -0.62 |     -0.29 |      -1.15 |          14.47 | -0.01 / -0.03 |
| T2 failed break ONL/ONH (both)     |  567 |    36.9 |  -0.062 | -1.21 |     -0.15 |     -0.09 |       1.55 |          12.63 | -0.05 / -0.07 |
| T3 opening-range failure (both)    |  729 |    41   |   0.011 |  0.25 |     -0.28 |      0.36 |       0.27 |          11.4  | +0.06 / -0.03 |
| T4 VWAP 2σ snap-back (both)        |  943 |    40.6 |   0.018 |  0.44 |     -0.26 |      0.14 |       0.11 |          13.37 | -0.02 / +0.06 |
| T5 volume climax rejection (both)  |   22 |    36.4 |  -0.06  | -0.23 |     -2.93 |     -4.26 |       4.63 |          13.93 | +0.05 / -0.22 |
| T6 gap failure (both)              |  132 |    37.1 |  -0.082 | -0.89 |     -1.68 |     -3.05 |      -2.53 |          25.31 | +0.17 / -0.28 |

### Do confirmations help?

| trigger                    | confirm   |   n_with |   R_with |   n_without |   R_without |   lift_R | with_halves   |
|:---------------------------|:----------|---------:|---------:|------------:|------------:|---------:|:--------------|
| T1 failed break PDL/PDH    | VIX       |      322 |    0.024 |         127 |      -0.132 |    0.157 | +0.03 / +0.02 |
| T1 failed break PDL/PDH    | NQ        |      251 |   -0.008 |         198 |      -0.035 |    0.026 | +0.09 / -0.09 |
| T1 failed break PDL/PDH    | SMH       |      240 |   -0.001 |         209 |      -0.041 |    0.04  | +0.13 / -0.11 |
| T1 failed break PDL/PDH    | TICK      |       54 |   -0.204 |         395 |       0.005 |   -0.209 | -0.18 / -0.22 |
| T1 failed break PDL/PDH    | VOL       |       87 |   -0.045 |         362 |      -0.014 |   -0.031 | +0.13 / -0.15 |
| T1 failed break PDL/PDH    | TREND     |      211 |   -0.144 |         238 |       0.09  |   -0.233 | -0.14 / -0.15 |
| T2 failed break ONL/ONH    | VIX       |      389 |   -0.122 |         178 |       0.068 |   -0.19  | -0.13 / -0.12 |
| T2 failed break ONL/ONH    | NQ        |      189 |   -0.001 |         378 |      -0.093 |    0.091 | +0.07 / -0.05 |
| T2 failed break ONL/ONH    | SMH       |      227 |   -0.007 |         340 |      -0.099 |    0.092 | +0.10 / -0.10 |
| T2 failed break ONL/ONH    | TICK      |       71 |    0.024 |         496 |      -0.075 |    0.098 | -0.17 / +0.26 |
| T2 failed break ONL/ONH    | VOL       |       84 |    0.103 |         483 |      -0.091 |    0.195 | +0.21 / +0.01 |
| T2 failed break ONL/ONH    | TREND     |      287 |   -0.027 |         280 |      -0.098 |    0.071 | -0.04 / -0.02 |
| T3 opening-range failure   | VIX       |      522 |    0.043 |         207 |      -0.069 |    0.111 | +0.09 / +0.00 |
| T3 opening-range failure   | NQ        |      223 |   -0.017 |         506 |       0.024 |   -0.041 | +0.02 / -0.05 |
| T3 opening-range failure   | SMH       |      275 |    0.03  |         454 |      -0     |    0.03  | +0.11 / -0.04 |
| T3 opening-range failure   | TICK      |       84 |    0.009 |         645 |       0.011 |   -0.002 | +0.22 / -0.18 |
| T3 opening-range failure   | VOL       |       79 |    0.352 |         650 |      -0.03  |    0.383 | +0.39 / +0.31 |
| T3 opening-range failure   | TREND     |      371 |    0.032 |         358 |      -0.01  |    0.042 | +0.09 / -0.03 |
| T4 VWAP 2σ snap-back       | VIX       |      394 |    0.072 |         549 |      -0.021 |    0.093 | -0.02 / +0.16 |
| T4 VWAP 2σ snap-back       | NQ        |      391 |   -0.007 |         552 |       0.036 |   -0.043 | +0.00 / -0.02 |
| T4 VWAP 2σ snap-back       | SMH       |      399 |   -0.079 |         544 |       0.09  |   -0.169 | -0.05 / -0.11 |
| T4 VWAP 2σ snap-back       | TICK      |      115 |    0.092 |         828 |       0.008 |    0.084 | +0.09 / +0.10 |
| T4 VWAP 2σ snap-back       | VOL       |      164 |    0.15  |         779 |      -0.01  |    0.16  | +0.30 / -0.01 |
| T4 VWAP 2σ snap-back       | TREND     |      487 |   -0.037 |         456 |       0.077 |   -0.114 | -0.11 / +0.05 |
| T5 volume climax rejection | VIX       |        5 |   -0.104 |          17 |      -0.047 |   -0.057 | +0.00 / -0.26 |
| T5 volume climax rejection | SMH       |        7 |    0.619 |          15 |      -0.377 |    0.996 | +0.99 / +0.12 |
| T5 volume climax rejection | TICK      |       16 |    0.013 |           6 |      -0.253 |    0.266 | +0.07 / -0.08 |
| T5 volume climax rejection | TREND     |       12 |   -0.072 |          10 |      -0.045 |   -0.027 | +0.07 / -0.36 |
| T6 gap failure             | VIX       |      113 |   -0.101 |          19 |       0.034 |   -0.135 | +0.13 / -0.29 |
| T6 gap failure             | NQ        |       98 |   -0.07  |          34 |      -0.117 |    0.047 | +0.23 / -0.32 |
| T6 gap failure             | SMH       |       97 |   -0.156 |          35 |       0.125 |   -0.281 | +0.09 / -0.35 |
| T6 gap failure             | VOL       |       23 |    0.057 |         109 |      -0.111 |    0.169 | +0.24 / -0.06 |
| T6 gap failure             | TREND     |       68 |   -0.186 |          64 |       0.029 |   -0.215 | -0.05 / -0.26 |
| ALL TRIGGERS               | VIX       |     1745 |   -0     |        1097 |      -0.028 |    0.027 | +0.01 / -0.01 |
| ALL TRIGGERS               | NQ        |     1154 |   -0.013 |        1688 |      -0.01  |   -0.003 | +0.05 / -0.07 |
| ALL TRIGGERS               | SMH       |     1245 |   -0.029 |        1597 |       0.003 |   -0.032 | +0.06 / -0.11 |
| ALL TRIGGERS               | TICK      |      344 |    0.006 |        2498 |      -0.013 |    0.019 | +0.03 / -0.02 |
| ALL TRIGGERS               | VOL       |      459 |    0.125 |        2383 |      -0.037 |    0.162 | +0.26 / -0.00 |
| ALL TRIGGERS               | TREND     |     1436 |   -0.04  |        1406 |       0.019 |   -0.059 | -0.04 / -0.04 |

## Daily SPX (2008-12-02 to 2026-11-27 (4524 days))

| signal                                     |    n |   avg_1d_% |   win_1d_% |   avg_3d_% |   win_3d_% |   avg_5d_% |   win_5d_% |   avg_10d_% |   win_10d_% |   t_5d | halves_5d     |
|:-------------------------------------------|-----:|-----------:|-----------:|-----------:|-----------:|-----------:|-----------:|------------:|------------:|-------:|:--------------|
| BASELINE all days                          | 4524 |      0.054 |       54.5 |      0.159 |       58.6 |      0.261 |       60   |       0.521 |        63.4 |   7.52 | +0.27 / +0.25 |
| BASELINE days above 200d                   | 3588 |      0.036 |       54.5 |      0.11  |       58.6 |      0.187 |       60   |       0.362 |        62.9 |   6.16 | +0.17 / +0.21 |
| D1 RSI(2)<10, above 200d                   |  280 |      0.175 |       58.6 |      0.269 |       57.9 |      0.382 |       64.6 |       0.304 |        57   |   2.89 | +0.45 / +0.31 |
| D2 3 down closes, above 200d               |  267 |      0.175 |       59.6 |      0.402 |       61.8 |      0.512 |       65.5 |       0.38  |        59.4 |   4    | +0.47 / +0.55 |
| D3 VIX spike unwind                        |   80 |      0.147 |       65.8 |      0.311 |       62   |      0.515 |       64.6 |       0.818 |        60.8 |   1.63 | +0.83 / +0.28 |
| D4 VIX/VIX3M back below 1                  |  108 |      0.271 |       60.7 |      0.553 |       67.3 |      0.745 |       62.6 |       1.087 |        65.4 |   2.8  | +0.98 / +0.54 |
| D5 SPX 20d low, HYG not                    |  140 |      0.231 |       61.4 |      0.431 |       59.3 |      0.517 |       61.4 |       0.717 |        59.3 |   1.94 | +0.57 / +0.46 |
| D1 + D3 (within 3 days)                    |    1 |      0.116 |      100   |      0.762 |      100   |      0.721 |      100   |       2.103 |       100   | nan    | +0.72 / +nan  |
| D1 + D4 (within 3 days)                    |    8 |      0.677 |       75   |      2.545 |       87.5 |      2.164 |       75   |       1.706 |        62.5 |   2.25 | +4.23 / +0.93 |
| D1 + D5 (within 3 days)                    |   55 |      0.138 |       56.4 |      0.154 |       58.2 |     -0.049 |       58.2 |      -1.075 |        40   |  -0.12 | -0.36 / +0.35 |
| D1 + VIX above its 10d avg (fear elevated) |  269 |      0.186 |       58.4 |      0.281 |       58   |      0.383 |       64.7 |       0.251 |        56   |   2.79 | +0.46 / +0.31 |
| D1 + VIX below its 10d avg (calm)          |   11 |     -0.073 |       63.6 |     -0.029 |       54.5 |      0.376 |       63.6 |       1.594 |        81.8 |   1.2  | +0.34 / +0.41 |

## How to read this
- **avg_R**: average result per trade in R (risk units). 1R = distance from entry to stop. Positive = makes money
  before costs. One ES round trip costs ~0.25-0.5 pts, so subtract roughly 0.05-0.1R for small-risk setups.
- **t**: rough significance of avg_R. |t| >= 2 worth attention; < 1.5 is noise.
- **halves**: avg_R in the first / second half of the sample. Real edges keep the same sign in both.
- **BASELINE**: random entries with a 0.5 ATR stop and the same 2R / 2-hour exit. A setup must beat this.
- **Confirmations**: lift_R = avg_R with the confirmation minus without it. A confirmation is useful when
  lift_R > ~0.15R, n_with >= 20 and with_halves agrees. It's also only worth it if it doesn't throw away
  most of the trades.
- **Daily table**: forward SPX % returns after the signal day's close. Compare with the baseline rows.
Caveats: intraday sample is ~6 months (one market regime); fills at bar close; stop-before-target assumed when
both are hit in the same 5-minute bar (conservative); no costs.
