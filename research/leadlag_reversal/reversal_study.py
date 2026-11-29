#!/usr/bin/env python3
"""
ES reversal study
=================
Do ES reversal setups work, and do VIX / NQ / SMH / TICK / volume make them work better?

INTRADAY (uses the 5-minute data es_leadlag_check.py already downloaded into ./leadlag_data)
  Triggers (each tested long and short):
    T1 Failed break of PDL / PDH       close beyond the prior session low/high, then back inside within 3 bars
    T2 Failed break of ONL / ONH       same, for the overnight low/high
    T3 Opening-range failure           after 10:00, close beyond the 9:30-10:00 range, back inside within 3 bars
    T4 VWAP band snap-back             close beyond VWAP -/+2 sigma within the last 6 bars, now back inside +/-1 sigma
    T5 Volume climax rejection         >= 3x volume at a new session extreme, long wick, close in the other half
    T6 Gap failure                     gap >= 0.2%, at 10:00 price is back past the open (gap not extending)
  Each trade is simulated: entry = signal-bar close, stop = beyond the extreme of the setup,
  target = 2R, otherwise exit after 2 hours or at 16:00. Result in R (1R = the risk taken).
  Confirmations checked at the signal bar (with vs without):
    VIX   no new session high in the last 3 bars (longs) / no new low (shorts)
    NQ    on the trade's side of its VWAP          SMH   same
    TICK  extreme reading in the last 6 bars (exhaustion)
    VOL   signal-bar volume >= 1.5x average
    TREND prior day closed above (longs) / below (shorts) its 20-day average

DAILY (needs a one-time download: python reversal_study.py --download-daily --port 4001)
  SPX daily since 2008, VIX, VIX3M, HYG.
    D1 RSI(2) < 10 while above the 200-day average        (oversold in an uptrend)
    D2 3 down closes in a row while above the 200-day
    D3 VIX spike unwind: VIX was >= 20% above its 10-day average in the last 5 days, now closes back below it
    D4 VIX/VIX3M back below 1 after being above 1 (term-structure panic ends)
    D5 Credit divergence: SPX at a 20-day low while HYG is not
  Forward SPX returns at 1, 3, 5, 10 days vs the baseline (all days), plus D1 with each of D3/D4/D5.

Read-only. Places no orders.

Usage (run from the es-leadlag folder):
  python reversal_study.py                         # intraday study on existing data
  python reversal_study.py --download-daily --port 4001   # once, then:
  python reversal_study.py --daily
Writes reversal_report.md and reversal_trades.csv
"""
import argparse
import datetime as dt
import math
import os
import sys
import time

import numpy as np
import pandas as pd

ET = "America/New_York"
DATA = "leadlag_data"
MAX_BARS = 24          # 2-hour time stop
RR = 2.0               # target in R
COOLDOWN = 6           # bars between signals of the same trigger/side in a day
RECLAIM_BARS = 3


# ───────────────────────── Loading ─────────────────────────
def load(name, rth=True):
    p = f"{DATA}/{name}.csv"
    if not os.path.exists(p):
        return None
    df = pd.read_csv(p)
    df["date"] = pd.to_datetime(df["date"], utc=True).dt.tz_convert(ET)
    df = df.set_index("date").sort_index()
    df = df[~df.index.duplicated()]
    if rth:
        t = df.index.time
        df = df[(t >= dt.time(9, 30)) & (t < dt.time(16, 0))].copy()
        df["day"] = df.index.date
        df["bar"] = df.groupby("day").cumcount()
    return df


def add_vwap(df):
    if "volume" not in df or df["volume"].fillna(0).sum() == 0:
        return df
    tp = (df["high"] + df["low"] + df["close"]) / 3
    v = df["volume"].fillna(0)
    g = df["day"]
    cv = v.groupby(g).cumsum().replace(0, np.nan)
    vw = (tp * v).groupby(g).cumsum() / cv
    var = (tp * tp * v).groupby(g).cumsum() / cv - vw * vw
    df["vwap"] = vw
    df["vsd"] = np.sqrt(var.clip(lower=0))
    return df


def es_levels(es_all, es):
    """PDH/PDL/PDC from prior RTH session, ONH/ONL from 16:00 prior day to 9:30, OR 9:30-10:00, ATR."""
    days = sorted(es["day"].unique())
    g = es.groupby("day")
    sess = pd.DataFrame({"hi": g["high"].max(), "lo": g["low"].min(), "cl": g["close"].last(),
                         "op": g["open"].first()})
    sess["pdh"], sess["pdl"], sess["pdc"] = sess["hi"].shift(1), sess["lo"].shift(1), sess["cl"].shift(1)
    sess["sma20"] = sess["cl"].rolling(20).mean()
    sess["trend_up"] = (sess["cl"] > sess["sma20"]).shift(1)
    on_h, on_l = [], []
    for i, d in enumerate(days):
        if i == 0:
            on_h.append(np.nan), on_l.append(np.nan)
            continue
        a = pd.Timestamp(dt.datetime.combine(days[i - 1], dt.time(16, 0)), tz=ET)
        b = pd.Timestamp(dt.datetime.combine(d, dt.time(9, 30)), tz=ET)
        seg = es_all[(es_all.index >= a) & (es_all.index < b)]
        on_h.append(seg["high"].max() if len(seg) else np.nan)
        on_l.append(seg["low"].min() if len(seg) else np.nan)
    sess["onh"], sess["onl"] = on_h, on_l
    orr = es[es["bar"] < 6].groupby("day").agg(orh=("high", "max"), orl=("low", "min"))
    sess = sess.join(orr)
    cols = ["pdh", "pdl", "pdc", "onh", "onl", "orh", "orl", "op", "trend_up"]
    out = es.join(sess[cols], on="day")
    tr = pd.concat([out["high"] - out["low"], (out["high"] - out["close"].shift()).abs(),
                    (out["low"] - out["close"].shift()).abs()], axis=1).max(axis=1)
    out["atr"] = tr.rolling(14).mean()
    out["vavg"] = out["volume"].rolling(20).mean()
    return out


# ───────────────────────── Trade simulation ─────────────────────────
def simulate(es, idx, side, stop):
    """Entry at close of bar idx (position in es), returns R result and fwd points."""
    day = es["day"].iat[idx]
    entry = es["close"].iat[idx]
    risk = max(abs(entry - stop), 0.25 * es["atr"].iat[idx], 1.0)
    stop = entry - risk if side > 0 else entry + risk
    tgt = entry + side * RR * risk
    r = None
    last = idx
    for k in range(1, MAX_BARS + 1):
        j = idx + k
        if j >= len(es) or es["day"].iat[j] != day:
            break
        last = j
        hi, lo = es["high"].iat[j], es["low"].iat[j]
        if side > 0:
            if lo <= stop:
                r = -1.0
                break
            if hi >= tgt:
                r = RR
                break
        else:
            if hi >= stop:
                r = -1.0
                break
            if lo <= tgt:
                r = RR
                break
    if r is None:
        r = side * (es["close"].iat[last] - entry) / risk
    fw = {}
    for h in (6, 12, 24):
        j = idx + h
        fw[f"pts_{h*5}m"] = side * (es["close"].iat[j] - entry) if j < len(es) and es["day"].iat[j] == day else np.nan
    return r, risk, fw


# ───────────────────────── Triggers ─────────────────────────
def find_events(es):
    ev = []
    n = len(es)
    C, H, L, O = es["close"].values, es["high"].values, es["low"].values, es["open"].values
    day, bar = es["day"].values, es["bar"].values
    last_sig = {}

    def add(i, trig, side, stop):
        key = (trig, side, day[i])
        if key in last_sig and bar[i] - last_sig[key] < COOLDOWN:
            return
        last_sig[key] = bar[i]
        ev.append((i, trig, side, stop))

    def failed_break(i, lvl, trig, min_bar=2):
        if np.isnan(lvl) or bar[i] < min_bar or bar[i] > 65:
            return
        # long: some close below lvl in the last RECLAIM_BARS bars (same day), now close back above
        lo_i = max(0, i - RECLAIM_BARS)
        prev = [j for j in range(lo_i, i) if day[j] == day[i]]
        if prev and C[i] > lvl and any(C[j] < lvl for j in prev):
            add(i, trig, +1, min(L[j] for j in prev + [i]))
        if prev and C[i] < lvl and any(C[j] > lvl for j in prev):
            add(i, trig, -1, max(H[j] for j in prev + [i]))

    pdh, pdl = es["pdh"].values, es["pdl"].values
    onh, onl = es["onh"].values, es["onl"].values
    orh, orl = es["orh"].values, es["orl"].values
    vw, sd = es["vwap"].values, es["vsd"].values
    vol, vavg = es["volume"].values, es["vavg"].values
    op = es["op"].values
    pdc = es["pdc"].values
    sess_lo = es.groupby("day")["low"].cummin().shift(1).values
    sess_hi = es.groupby("day")["high"].cummax().shift(1).values

    for i in range(1, n):
        if day[i] != day[i - 1]:
            continue
        # T1 / T2: failed breaks of prior-day and overnight extremes (long side uses lows, short side highs)
        for lvl, nm, s in ((pdl[i], "T1 failed break PDL/PDH", +1), (pdh[i], "T1 failed break PDL/PDH", -1),
                           (onl[i], "T2 failed break ONL/ONH", +1), (onh[i], "T2 failed break ONL/ONH", -1)):
            if np.isnan(lvl) or bar[i] < 2 or bar[i] > 65:
                continue
            prev = [j for j in range(max(0, i - RECLAIM_BARS), i) if day[j] == day[i]]
            if not prev:
                continue
            if s > 0 and C[i] > lvl and any(C[j] < lvl for j in prev):
                add(i, nm, +1, min(L[j] for j in prev + [i]))
            if s < 0 and C[i] < lvl and any(C[j] > lvl for j in prev):
                add(i, nm, -1, max(H[j] for j in prev + [i]))
        # T3 opening-range failure (after 10:00)
        if bar[i] >= 7 and bar[i] <= 65:
            prev = [j for j in range(max(0, i - RECLAIM_BARS), i) if day[j] == day[i] and bar[j] >= 6]
            if prev and C[i] > orl[i] and any(C[j] < orl[i] for j in prev):
                add(i, "T3 opening-range failure", +1, min(L[j] for j in prev + [i]))
            if prev and C[i] < orh[i] and any(C[j] > orh[i] for j in prev):
                add(i, "T3 opening-range failure", -1, max(H[j] for j in prev + [i]))
        # T4 VWAP band snap-back
        if 3 <= bar[i] <= 65 and not np.isnan(sd[i]) and sd[i] > 0:
            prev = [j for j in range(max(0, i - 6), i) if day[j] == day[i]]
            if prev and C[i] > vw[i] - sd[i] and any(C[j] < vw[j] - 2 * sd[j] for j in prev):
                add(i, "T4 VWAP 2σ snap-back", +1, min(L[j] for j in prev + [i]))
            if prev and C[i] < vw[i] + sd[i] and any(C[j] > vw[j] + 2 * sd[j] for j in prev):
                add(i, "T4 VWAP 2σ snap-back", -1, max(H[j] for j in prev + [i]))
        # T5 volume climax rejection at a session extreme
        if 2 <= bar[i] <= 65 and vavg[i] > 0 and vol[i] >= 3 * vavg[i]:
            rng = H[i] - L[i]
            if rng > 0:
                lower_wick = min(O[i], C[i]) - L[i]
                upper_wick = H[i] - max(O[i], C[i])
                if L[i] <= sess_lo[i] and lower_wick >= 0.5 * rng and C[i] >= L[i] + 0.5 * rng:
                    add(i, "T5 volume climax rejection", +1, L[i])
                if H[i] >= sess_hi[i] and upper_wick >= 0.5 * rng and C[i] <= H[i] - 0.5 * rng:
                    add(i, "T5 volume climax rejection", -1, H[i])
        # T6 gap failure at 10:00
        if bar[i] == 6 and not np.isnan(pdc[i]):
            gap = (op[i] - pdc[i]) / pdc[i]
            first = [j for j in range(i - 6, i + 1)]
            if gap <= -0.002 and C[i] > op[i]:
                add(i, "T6 gap failure", +1, min(L[j] for j in first))
            if gap >= 0.002 and C[i] < op[i]:
                add(i, "T6 gap failure", -1, max(H[j] for j in first))
    return ev


# ───────────────────────── Confirmations ─────────────────────────
def confirmations(es, data):
    out = pd.DataFrame(index=es.index)
    vix = data.get("VIX")
    if vix is not None:
        v = vix[["high", "low"]].reindex(es.index)
        g = es["day"]
        prior_max = v["high"].groupby(g).cummax().groupby(g).shift(3)
        prior_min = v["low"].groupby(g).cummin().groupby(g).shift(3)
        recent_max = v["high"].groupby(g).transform(lambda x: x.rolling(3, min_periods=1).max())
        recent_min = v["low"].groupby(g).transform(lambda x: x.rolling(3, min_periods=1).min())
        out["VIX_long"] = recent_max <= prior_max      # no new VIX high in last 3 bars
        out["VIX_short"] = recent_min >= prior_min     # no new VIX low in last 3 bars
    for nm in ("NQ", "SMH"):
        d = data.get(nm)
        if d is not None and "vwap" in d:
            x = d[["close", "vwap"]].reindex(es.index)
            out[f"{nm}_long"] = x["close"] > x["vwap"]
            out[f"{nm}_short"] = x["close"] < x["vwap"]
    tick = data.get("TICK")
    if tick is not None:
        t = tick[["high", "low"]].reindex(es.index)
        lo_lvl, hi_lvl = t["low"].quantile(0.02), t["high"].quantile(0.98)
        g = es["day"]
        out["TICK_long"] = t["low"].groupby(g).transform(lambda x: x.rolling(6, min_periods=1).min()) <= lo_lvl
        out["TICK_short"] = t["high"].groupby(g).transform(lambda x: x.rolling(6, min_periods=1).max()) >= hi_lvl
    out["VOL_long"] = out["VOL_short"] = es["volume"] >= 1.5 * es["vavg"]
    out["TREND_long"] = es["trend_up"] == True   # noqa: E712
    out["TREND_short"] = es["trend_up"] == False  # noqa: E712
    return out


# ───────────────────────── Reporting helpers ─────────────────────────
def stats(df, label):
    if len(df) == 0:
        return {"setup": label, "n": 0}
    r = df["R"]
    t = r.mean() / (r.std(ddof=1) / math.sqrt(len(r))) if len(r) > 2 and r.std() > 0 else np.nan
    return {"setup": label, "n": len(df), "win_%": round(100 * (r > 0).mean(), 1),
            "avg_R": round(r.mean(), 3), "t": round(t, 2),
            "pts_30m": round(df["pts_30m"].mean(), 2), "pts_60m": round(df["pts_60m"].mean(), 2),
            "pts_120m": round(df["pts_120m"].mean(), 2),
            "avg_risk_pts": round(df["risk"].mean(), 2)}


def halves(df, cut):
    a, b = df[df["day"] < cut]["R"], df[df["day"] >= cut]["R"]
    return f"{a.mean():+.2f} / {b.mean():+.2f}" if len(a) and len(b) else "n/a"


def intraday():
    es_all = load("ES", rth=False)
    es = load("ES")
    if es is None:
        sys.exit("No leadlag_data/ES.csv. Run es_leadlag_check.py first.")
    es = add_vwap(es)
    es = es_levels(es_all, es)
    data = {n: (add_vwap(load(n)) if load(n) is not None else None) for n in ("NQ", "SMH", "VIX", "TICK")}
    conf = confirmations(es, data)
    rows = []
    for i, trig, side, stop in find_events(es):
        R, risk, fw = simulate(es, i, side, stop)
        ts = es.index[i]
        row = {"time": ts, "day": es["day"].iat[i], "trigger": trig, "side": "long" if side > 0 else "short",
               "entry": es["close"].iat[i], "risk": risk, "R": R, **fw}
        sfx = "_long" if side > 0 else "_short"
        for c in ("VIX", "NQ", "SMH", "TICK", "VOL", "TREND"):
            col = c + sfx
            row[c] = bool(conf.at[ts, col]) if col in conf and not pd.isna(conf.at[ts, col]) else np.nan
        rows.append(row)
    tr = pd.DataFrame(rows)
    days = sorted(es["day"].unique())
    cut = days[len(days) // 2]

    # baseline: random-ish entries = every bar 9:40-15:00, same stop logic (0.5 ATR), both sides
    base = []
    rng = np.random.default_rng(7)
    cand = np.where((es["bar"].values >= 2) & (es["bar"].values <= 65))[0]
    for i in rng.choice(cand, size=min(3000, len(cand)), replace=False):
        side = 1 if rng.random() < 0.5 else -1
        stop = es["close"].iat[i] - side * 0.5 * es["atr"].iat[i]
        R, risk, fw = simulate(es, i, side, stop)
        base.append({"R": R, "risk": risk, **fw, "day": es["day"].iat[i]})
    base = pd.DataFrame(base)

    trig_rows = [dict(stats(base, "BASELINE random entry (both sides)"), halves=halves(base, cut))]
    for (trig, side), g in tr.groupby(["trigger", "side"]):
        trig_rows.append(dict(stats(g, f"{trig} ({side})"), halves=halves(g, cut)))
    for trig, g in tr.groupby("trigger"):
        trig_rows.append(dict(stats(g, f"{trig} (both)"), halves=halves(g, cut)))
    trig_tbl = pd.DataFrame(trig_rows)

    conf_rows = []
    for trig, g in list(tr.groupby("trigger")) + [("ALL TRIGGERS", tr)]:
        for c in ("VIX", "NQ", "SMH", "TICK", "VOL", "TREND"):
            if c not in g or g[c].isna().all():
                continue
            w, wo = g[g[c] == True], g[g[c] == False]  # noqa: E712
            if len(w) < 5 or len(wo) < 5:
                continue
            conf_rows.append({"trigger": trig, "confirm": c,
                              "n_with": len(w), "R_with": round(w["R"].mean(), 3),
                              "n_without": len(wo), "R_without": round(wo["R"].mean(), 3),
                              "lift_R": round(w["R"].mean() - wo["R"].mean(), 3),
                              "with_halves": halves(w, cut)})
    conf_tbl = pd.DataFrame(conf_rows)
    tr.to_csv("reversal_trades.csv", index=False)
    return es, trig_tbl, conf_tbl


# ───────────────────────── Daily ─────────────────────────
def download_daily(args):
    try:
        from ib_async import IB, Index, Stock, util  # type: ignore
    except ImportError:
        from ib_insync import IB, Index, Stock, util  # type: ignore
    ib = IB()
    ib.connect(args.host, args.port, clientId=args.client_id, readonly=True)
    syms = {"SPX": Index("SPX", "CBOE"), "VIXd": Index("VIX", "CBOE"), "VIX3M": Index("VIX3M", "CBOE"),
            "HYG": Stock("HYG", "SMART", "USD")}
    for name, c in syms.items():
        try:
            ib.qualifyContracts(c)
            what = "ADJUSTED_LAST" if name == "HYG" else "TRADES"
            bars = ib.reqHistoricalData(c, endDateTime="", durationStr="18 Y", barSizeSetting="1 day",
                                        whatToShow=what, useRTH=True, formatDate=1, timeout=180)
            df = util.df(bars)
            if df is None or not len(df):
                raise RuntimeError("no data")
            df[["date", "open", "high", "low", "close"]].to_csv(f"{DATA}/{name}_daily.csv", index=False)
            print(f"  {name}: {len(df)} days from {df['date'].iloc[0]}")
        except Exception as e:  # noqa: BLE001
            print(f"  ! {name} skipped: {e}")
        time.sleep(3)
    ib.disconnect()


def rsi(s, n):
    d = s.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)


def daily():
    def rd(n):
        p = f"{DATA}/{n}_daily.csv"
        if not os.path.exists(p):
            return None
        d = pd.read_csv(p, parse_dates=["date"]).set_index("date")["close"]
        return d[~d.index.duplicated()]
    spx = rd("SPX")
    if spx is None:
        return None, None
    df = pd.DataFrame({"spx": spx})
    for n in ("VIXd", "VIX3M", "HYG"):
        s = rd(n)
        if s is not None:
            df[n] = s
    df = df.dropna(subset=["spx"])
    for h in (1, 3, 5, 10):
        df[f"r{h}"] = 100 * (df["spx"].shift(-h) / df["spx"] - 1)
    df["sma200"] = df["spx"].rolling(200).mean()
    up = df["spx"] > df["sma200"]
    df["rsi2"] = rsi(df["spx"], 2)
    sig = {}
    sig["D1 RSI(2)<10, above 200d"] = up & (df["rsi2"] < 10)
    dn = df["spx"] < df["spx"].shift(1)
    sig["D2 3 down closes, above 200d"] = up & dn & dn.shift(1) & dn.shift(2)
    if "VIXd" in df:
        v10 = df["VIXd"].rolling(10).mean()
        spike = (df["VIXd"] >= 1.2 * v10).rolling(5).max().astype(bool)
        sig["D3 VIX spike unwind"] = spike.shift(1).fillna(False) & (df["VIXd"] < v10) & (df["VIXd"].shift(1) >= v10.shift(1))
    if "VIXd" in df and "VIX3M" in df:
        ratio = df["VIXd"] / df["VIX3M"]
        sig["D4 VIX/VIX3M back below 1"] = (ratio < 1) & (ratio.shift(1) >= 1)
    if "HYG" in df:
        spx_low = df["spx"] <= df["spx"].rolling(20).min()
        hyg_not = df["HYG"] > df["HYG"].rolling(20).min() * 1.002
        sig["D5 SPX 20d low, HYG not"] = spx_low & hyg_not
    combos = {}
    d1 = sig["D1 RSI(2)<10, above 200d"]
    for k in ("D3 VIX spike unwind", "D4 VIX/VIX3M back below 1", "D5 SPX 20d low, HYG not"):
        if k in sig:
            near = sig[k].rolling(3).max().fillna(0).astype(bool)
            combos[f"D1 + {k.split(' ',1)[0]} (within 3 days)"] = d1 & near
    if "VIXd" in df:
        combos["D1 + VIX above its 10d avg (fear elevated)"] = d1 & (df["VIXd"] > df["VIXd"].rolling(10).mean())
        combos["D1 + VIX below its 10d avg (calm)"] = d1 & (df["VIXd"] <= df["VIXd"].rolling(10).mean())

    mid = df.index[len(df) // 2]
    rows = []

    def row(name, m):
        m = m.fillna(False).astype(bool)
        x = df[m]
        r = {"signal": name, "n": int(m.sum())}
        for h in (1, 3, 5, 10):
            v = x[f"r{h}"].dropna()
            r[f"avg_{h}d_%"] = round(v.mean(), 3) if len(v) else np.nan
            r[f"win_{h}d_%"] = round(100 * (v > 0).mean(), 1) if len(v) else np.nan
        v5 = x["r5"].dropna()
        r["t_5d"] = round(v5.mean() / (v5.std(ddof=1) / math.sqrt(len(v5))), 2) if len(v5) > 2 else np.nan
        a, b = x[x.index < mid]["r5"].mean(), x[x.index >= mid]["r5"].mean()
        r["halves_5d"] = f"{a:+.2f} / {b:+.2f}"
        return r
    rows.append(row("BASELINE all days", pd.Series(True, index=df.index)))
    rows.append(row("BASELINE days above 200d", up))
    for k, m in {**sig, **combos}.items():
        rows.append(row(k, m))
    span = f"{df.index.min().date()} to {df.index.max().date()} ({len(df)} days)"
    return pd.DataFrame(rows), span


# ───────────────────────── Main ─────────────────────────
GUIDE = """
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
"""


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--download-daily", action="store_true")
    p.add_argument("--daily", action="store_true", help="only run the daily study")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=4001)
    p.add_argument("--client-id", type=int, default=78)
    a = p.parse_args()
    if a.download_daily:
        download_daily(a)
    md = ["# ES reversal study\n"]
    pd.set_option("display.width", 220, "display.max_columns", 30, "display.max_colwidth", 50)
    if not a.daily:
        es, trig, conf = intraday()
        md += [f"## Intraday ({es['day'].min()} to {es['day'].max()}, {es['day'].nunique()} sessions, 5-minute bars)\n",
               "### Triggers alone\n", trig.to_markdown(index=False),
               "\n### Do confirmations help?\n", conf.to_markdown(index=False) if len(conf) else "(none)"]
        print(trig.to_string(index=False)); print(); print(conf.to_string(index=False)); print()
    dtbl, span = daily()
    if dtbl is not None:
        md += [f"\n## Daily SPX ({span})\n", dtbl.to_markdown(index=False)]
        print(dtbl.to_string(index=False))
    elif a.daily or a.download_daily:
        print("No daily data. Run with --download-daily first.")
    md.append(GUIDE)
    with open("reversal_report.md", "w") as f:
        f.write("\n".join(md))
    print("\nWrote reversal_report.md" + ("" if a.daily else " and reversal_trades.csv"))


if __name__ == "__main__":
    main()
