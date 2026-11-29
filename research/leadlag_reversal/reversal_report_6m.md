# ES reversal study

## Intraday (2026-05-28 to 2026-11-26, 131 sessions, 5-minute bars)

### Triggers alone

| setup                              |    n |   win_% |   avg_R |     t |   pts_30m |   pts_60m |   pts_120m |   avg_risk_pts | halves        |
|:-----------------------------------|-----:|--------:|--------:|------:|----------:|----------:|-----------:|---------------:|:--------------|
| BASELINE random entry (both sides) | 3000 |    33.9 |   0.018 |  0.69 |      0.06 |      0.02 |       0.96 |           4.2  | -0.02 / +0.05 |
| T1 failed break PDL/PDH (long)     |   59 |    39   |  -0.057 | -0.36 |     -0.29 |     -0.31 |      -5.97 |          15.3  | -0.09 / -0.02 |
| T1 failed break PDL/PDH (short)    |   78 |    43.6 |   0.066 |  0.46 |      0.68 |      0.38 |       3.23 |          14.73 | +0.16 / -0.08 |
| T2 failed break ONL/ONH (long)     |  104 |    33.7 |  -0.167 | -1.47 |     -2.97 |     -4.67 |      -2.16 |          15.44 | -0.19 / -0.15 |
| T2 failed break ONL/ONH (short)    |  100 |    38   |   0.012 |  0.1  |      2.46 |      1.58 |       6.66 |          13.26 | +0.18 / -0.16 |
| T3 opening-range failure (long)    |  127 |    36.2 |  -0.134 | -1.31 |     -0.98 |     -1.73 |      -2.47 |          13.27 | -0.30 / +0.03 |
| T3 opening-range failure (short)   |  115 |    47   |   0.1   |  0.89 |      0.92 |      3.02 |       1.88 |          12.02 | -0.04 / +0.24 |
| T4 VWAP 2σ snap-back (long)        |  160 |    41.9 |   0.01  |  0.11 |     -1.03 |     -2.2  |      -3.29 |          15.49 | -0.05 / +0.08 |
| T4 VWAP 2σ snap-back (short)       |  139 |    48.2 |   0.243 |  2.11 |      2.26 |      4.17 |       4.2  |          13.71 | +0.36 / +0.13 |
| T5 volume climax rejection (long)  |    5 |    20   |  -0.621 | -1.64 |    -12.5  |    -19.35 |      13.75 |          20.05 | -0.05 / -1.00 |
| T5 volume climax rejection (short) |    3 |    66.7 |   0.493 |  0.57 |      2.83 |     11.67 |      22.25 |          11.83 | n/a           |
| T6 gap failure (long)              |   25 |    36   |  -0.035 | -0.15 |     -6.58 |    -13.37 |     -10.14 |          30.41 | +0.14 / -0.20 |
| T6 gap failure (short)             |   28 |    10.7 |  -0.55  | -4.14 |     -3.81 |     -7.75 |      -6.37 |          27.62 | -0.57 / -0.53 |
| T1 failed break PDL/PDH (both)     |  137 |    41.6 |   0.013 |  0.12 |      0.26 |      0.08 |      -0.68 |          14.98 | +0.06 / -0.05 |
| T2 failed break ONL/ONH (both)     |  204 |    35.8 |  -0.079 | -0.93 |     -0.31 |     -1.6  |       1.99 |          14.37 | +0.01 / -0.16 |
| T3 opening-range failure (both)    |  242 |    41.3 |  -0.023 | -0.3  |     -0.08 |      0.51 |      -0.42 |          12.68 | -0.17 / +0.13 |
| T4 VWAP 2σ snap-back (both)        |  299 |    44.8 |   0.118 |  1.58 |      0.5  |      0.76 |       0.17 |          14.66 | +0.14 / +0.10 |
| T5 volume climax rejection (both)  |    8 |    37.5 |  -0.203 | -0.49 |     -6.75 |     -7.72 |      16.58 |          16.97 | -0.05 / -0.25 |
| T6 gap failure (both)              |   53 |    22.6 |  -0.307 | -2.26 |     -5.12 |    -10.4  |      -8.15 |          28.94 | -0.27 / -0.35 |

### Do confirmations help?

| trigger                  | confirm   |   n_with |   R_with |   n_without |   R_without |   lift_R | with_halves   |
|:-------------------------|:----------|---------:|---------:|------------:|------------:|---------:|:--------------|
| T1 failed break PDL/PDH  | VIX       |      104 |    0.04  |          33 |      -0.071 |    0.111 | +0.08 / -0.01 |
| T1 failed break PDL/PDH  | NQ        |       83 |   -0.079 |          54 |       0.155 |   -0.234 | -0.02 / -0.16 |
| T1 failed break PDL/PDH  | SMH       |       75 |   -0.147 |          62 |       0.207 |   -0.353 | -0.08 / -0.24 |
| T1 failed break PDL/PDH  | TICK      |       14 |   -0.177 |         123 |       0.035 |   -0.212 | -0.25 / -0.15 |
| T1 failed break PDL/PDH  | VOL       |       29 |   -0.064 |         108 |       0.034 |   -0.098 | -0.18 / +0.02 |
| T1 failed break PDL/PDH  | TREND     |       72 |   -0.184 |          65 |       0.232 |   -0.416 | -0.13 / -0.23 |
| T2 failed break ONL/ONH  | VIX       |      145 |   -0.151 |          59 |       0.099 |   -0.25  | -0.13 / -0.17 |
| T2 failed break ONL/ONH  | NQ        |       76 |   -0.121 |         128 |      -0.054 |   -0.067 | -0.00 / -0.24 |
| T2 failed break ONL/ONH  | SMH       |       91 |   -0.137 |         113 |      -0.032 |   -0.104 | +0.00 / -0.26 |
| T2 failed break ONL/ONH  | TICK      |       21 |   -0.284 |         183 |      -0.055 |   -0.229 | -0.40 / -0.25 |
| T2 failed break ONL/ONH  | VOL       |       29 |   -0.147 |         175 |      -0.068 |   -0.079 | +0.10 / -0.56 |
| T2 failed break ONL/ONH  | TREND     |      106 |   -0.026 |          98 |      -0.137 |    0.111 | +0.14 / -0.16 |
| T3 opening-range failure | VIX       |      181 |   -0.024 |          61 |      -0.02  |   -0.004 | -0.08 / +0.03 |
| T3 opening-range failure | NQ        |       86 |   -0.07  |         156 |       0.003 |   -0.072 | -0.25 / +0.07 |
| T3 opening-range failure | SMH       |       98 |   -0.147 |         144 |       0.061 |   -0.208 | -0.19 / -0.11 |
| T3 opening-range failure | TICK      |       23 |   -0.215 |         219 |      -0.003 |   -0.212 | -0.58 / -0.05 |
| T3 opening-range failure | VOL       |       20 |    0.28  |         222 |      -0.05  |    0.33  | +0.33 / +0.26 |
| T3 opening-range failure | TREND     |      122 |   -0.08  |         120 |       0.035 |   -0.115 | -0.35 / +0.12 |
| T4 VWAP 2σ snap-back     | VIX       |      129 |    0.123 |         170 |       0.115 |    0.008 | +0.15 / +0.09 |
| T4 VWAP 2σ snap-back     | NQ        |      133 |   -0.045 |         166 |       0.249 |   -0.294 | +0.12 / -0.21 |
| T4 VWAP 2σ snap-back     | SMH       |      138 |   -0.095 |         161 |       0.302 |   -0.397 | -0.06 / -0.13 |
| T4 VWAP 2σ snap-back     | TICK      |       24 |    0.039 |         275 |       0.125 |   -0.087 | +0.14 / +0.01 |
| T4 VWAP 2σ snap-back     | VOL       |       50 |    0.068 |         249 |       0.129 |   -0.061 | +0.11 / +0.00 |
| T4 VWAP 2σ snap-back     | TREND     |      148 |    0.151 |         151 |       0.086 |    0.065 | +0.06 / +0.25 |
| T6 gap failure           | VIX       |       43 |   -0.292 |          10 |      -0.372 |    0.08  | -0.24 / -0.34 |
| T6 gap failure           | NQ        |       36 |   -0.349 |          17 |      -0.22  |   -0.128 | -0.27 / -0.44 |
| T6 gap failure           | SMH       |       39 |   -0.483 |          14 |       0.183 |   -0.666 | -0.37 / -0.63 |
| T6 gap failure           | VOL       |        9 |   -0.212 |          44 |      -0.327 |    0.115 | -0.19 / -0.23 |
| T6 gap failure           | TREND     |       32 |   -0.437 |          21 |      -0.109 |   -0.328 | -0.29 / -0.58 |
| ALL TRIGGERS             | VIX       |      604 |   -0.032 |         339 |       0.05  |   -0.082 | -0.02 / -0.05 |
| ALL TRIGGERS             | NQ        |      416 |   -0.094 |         527 |       0.07  |   -0.164 | -0.03 / -0.16 |
| ALL TRIGGERS             | SMH       |      444 |   -0.156 |         499 |       0.134 |   -0.291 | -0.10 / -0.21 |
| ALL TRIGGERS             | TICK      |       91 |   -0.172 |         852 |       0.016 |   -0.187 | -0.28 / -0.13 |
| ALL TRIGGERS             | VOL       |      145 |   -0.005 |         798 |      -0.002 |   -0.003 | +0.05 / -0.06 |
| ALL TRIGGERS             | TREND     |      482 |   -0.036 |         461 |       0.033 |   -0.069 | -0.07 / -0.01 |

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
