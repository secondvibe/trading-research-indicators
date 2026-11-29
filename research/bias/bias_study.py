#!/usr/bin/env python3
"""
ES daily bias study: long AND short signals
===========================================
Uses the daily files reversal_study.py downloaded (SPX, VIX, VIX3M, HYG in ./leadlag_data).

Bearish candidates (want BELOW-normal forward returns)
  S1  RSI(2) > 90 while SPX below its 200-day            (overbought bounce in a downtrend)
  S2  3 up closes in a row while below the 200-day
  S3  SPX closes at a 20-day high AND VIX closes up       (hedging into strength)
  S4  VIX/VIX3M crosses above 1                           (panic starts)
  S5  SPX 20-day high but HYG not at its 20-day high      (credit not confirming)
  S6  First close below the 200-day after 20+ days above
Context / long-side controls
  L1  RSI(2) > 90 while above the 200-day                 (overbought in an uptrend: fade or follow?)
  C1  VIX/VIX3M < 0.85                                    (complacency: weaker returns? more vol?)
  C2  VIX/VIX3M between 0.95 and 1.0, rising              (stress building)
Reported: forward SPX % return over 1/3/5/10 days, % of times down, t-stat vs the matching
baseline, both halves of the sample, and forward 5-day realized volatility vs normal.
"""
import math
import os
import sys

import numpy as np
import pandas as pd

DATA = "leadlag_data"


def rd(n):
    p = f"{DATA}/{n}_daily.csv"
    if not os.path.exists(p):
        return None
    d = pd.read_csv(p, parse_dates=["date"]).set_index("date")["close"]
    return d[~d.index.duplicated()]


def rsi(s, n):
    d = s.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)


def main():
    spx = rd("SPX")
    if spx is None:
        sys.exit("Run reversal_study.py --download-daily first.")
    df = pd.DataFrame({"spx": spx})
    for n in ("VIXd", "VIX3M", "HYG"):
        s = rd(n)
        if s is not None:
            df[n] = s
    df = df.dropna(subset=["spx"])
    ret = df["spx"].pct_change()
    for h in (1, 3, 5, 10):
        df[f"r{h}"] = 100 * (df["spx"].shift(-h) / df["spx"] - 1)
    # forward 5-day realized vol (annualized %)
    df["vol5"] = ret[::-1].rolling(5).std()[::-1].shift(-1) * math.sqrt(252) * 100
    sma200 = df["spx"].rolling(200).mean()
    above, below = df["spx"] > sma200, df["spx"] < sma200
    r2 = rsi(df["spx"], 2)
    up_d, dn_d = ret > 0, ret < 0
    hi20 = df["spx"] >= df["spx"].rolling(20).max()
    sig, base = {}, {}

    sig["S1 RSI(2)>90, below 200d (short)"] = below & (r2 > 90); base["S1 RSI(2)>90, below 200d (short)"] = below
    sig["S2 3 up closes, below 200d (short)"] = below & up_d & up_d.shift(1) & up_d.shift(2); base["S2 3 up closes, below 200d (short)"] = below
    if "VIXd" in df:
        vix_up = df["VIXd"] > df["VIXd"].shift(1)
        sig["S3 SPX 20d high + VIX up (short)"] = hi20 & vix_up; base["S3 SPX 20d high + VIX up (short)"] = hi20 & ~vix_up
    if "VIXd" in df and "VIX3M" in df:
        ratio = df["VIXd"] / df["VIX3M"]
        sig["S4 VIX/VIX3M crosses above 1 (short)"] = (ratio >= 1) & (ratio.shift(1) < 1); base["S4 VIX/VIX3M crosses above 1 (short)"] = pd.Series(True, index=df.index)
        sig["C1 VIX/VIX3M < 0.85 (complacent)"] = ratio < 0.85; base["C1 VIX/VIX3M < 0.85 (complacent)"] = pd.Series(True, index=df.index)
        sig["C2 VIX/VIX3M 0.95-1.0 and rising"] = (ratio >= 0.95) & (ratio < 1) & (ratio > ratio.shift(1)); base["C2 VIX/VIX3M 0.95-1.0 and rising"] = pd.Series(True, index=df.index)
        sig["C3 VIX/VIX3M >= 1 (in panic, any day)"] = ratio >= 1; base["C3 VIX/VIX3M >= 1 (in panic, any day)"] = pd.Series(True, index=df.index)
    if "HYG" in df:
        hyg_hi = df["HYG"] >= df["HYG"].rolling(20).max() * 0.998
        sig["S5 SPX 20d high, HYG not (short)"] = hi20 & ~hyg_hi; base["S5 SPX 20d high, HYG not (short)"] = hi20 & hyg_hi
    sig["S6 first close below 200d (short)"] = below & above.shift(1).rolling(20).min().astype(bool); base["S6 first close below 200d (short)"] = pd.Series(True, index=df.index)
    sig["L1 RSI(2)>90, above 200d"] = above & (r2 > 90); base["L1 RSI(2)>90, above 200d"] = above

    mid = df.index[len(df) // 2]
    rows = []

    def summarize(name, m, b):
        m, b = m.fillna(False).astype(bool), b.fillna(False).astype(bool)
        x, y = df[m], df[b]
        r = {"signal": name, "n": int(m.sum())}
        for h in (1, 3, 5, 10):
            r[f"{h}d_%"] = round(x[f"r{h}"].mean(), 3)
        r["base_5d_%"] = round(y["r5"].mean(), 3)
        r["edge_5d_%"] = round(x["r5"].mean() - y["r5"].mean(), 3)
        r["down_5d_%"] = round(100 * (x["r5"].dropna() < 0).mean(), 1)
        v = x["r5"].dropna()
        bb = y["r5"].dropna()
        se = math.sqrt(v.var(ddof=1) / len(v) + bb.var(ddof=1) / len(bb)) if len(v) > 2 else np.nan
        r["t_edge"] = round((v.mean() - bb.mean()) / se, 2) if se else np.nan
        e1 = x[x.index < mid]["r5"].mean() - y[y.index < mid]["r5"].mean()
        e2 = x[x.index >= mid]["r5"].mean() - y[y.index >= mid]["r5"].mean()
        r["halves_edge"] = f"{e1:+.2f} / {e2:+.2f}"
        r["vol5_vs_base"] = f"{x['vol5'].mean():.1f} vs {y['vol5'].mean():.1f}"
        return r

    for k in sig:
        rows.append(summarize(k, sig[k], base[k]))
    out = pd.DataFrame(rows)
    pd.set_option("display.width", 250, "display.max_columns", 30)
    print(f"SPX {df.index.min().date()} to {df.index.max().date()} ({len(df)} days)")
    print("Baselines: S1/S2 = all days below 200d, S3/S5 = other 20d-high days, L1 = days above 200d, others = all days")
    print(out.to_string(index=False))
    if "VIXd" in df and "VIX3M" in df:
        print("\nLatest:", df.index[-1].date(), "SPX", round(df["spx"].iloc[-1], 2), "200d", round(sma200.iloc[-1], 2),
              "RSI2", round(r2.iloc[-1], 1), "VIX/VIX3M", round((df['VIXd'] / df['VIX3M']).iloc[-1], 3))
    with open("bias_report.md", "w") as f:
        f.write("# ES daily bias study (long + short)\n\n" + out.to_markdown(index=False) + "\n")


if __name__ == "__main__":
    main()
