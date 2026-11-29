#!/usr/bin/env python3
"""
ES lead-lag validation
======================
Tests whether "leaders" actually lead ES on 5-minute bars, before we build
TradingView indicators around them.

Tests
  A. Leader reclaims VWAP first   NQ / SMH cross back over their session VWAP while ES
                                  is still on the wrong side. Does ES follow?
  B. VIX divergence at extremes   ES makes a new session low but VIX does NOT make a new
                                  session high (and the mirror for highs). Does ES bounce?
  C. TICK extreme, no follow-thru TICK <= -1000 (or >= +1000) but ES doesn't extend over
                                  the next 2 bars. Does ES reverse?
  D. Lead-lag correlation         corr(ES return now, X return k bars ago), k = 0..6.

Every signal is compared with a BASELINE (same situation without the signal), and
results are split into first half / second half of the sample to check stability.

Requirements
  pip install ib_insync pandas numpy tabulate   (ib_async also works)
  TWS or IB Gateway running with API enabled (Settings -> API -> Enable ActiveX and
  Socket Clients). Default port 7497 (TWS paper/live) or 4001 (Gateway live).
  Market data: CME (ES, NQ), US stocks (SMH), CBOE indices (VIX). TICK-NYSE needs
  NYSE index data; if it isn't available, test C is skipped.

Usage
  python es_leadlag_check.py                 # 6 months, port 7497
  python es_leadlag_check.py --months 12 --port 4001
  python es_leadlag_check.py --skip-download # re-run analysis on saved CSVs

Output
  ./leadlag_data/*.csv      raw 5-minute bars (re-usable)
  ./leadlag_report.md       results + how to read them
  ./leadlag_events.csv      every individual event, for your own digging

Read-only: this script only downloads historical data. It places no orders.
"""
import argparse
import datetime as dt
import math
import os
import sys
import time

import numpy as np
import pandas as pd

try:  # ib_async is the maintained fork of ib_insync; either works
    from ib_async import IB, Future, Stock, Index, util  # type: ignore
except ImportError:
    try:
        from ib_insync import IB, Future, Stock, Index, util  # type: ignore
    except ImportError:  # analysis-only (--skip-download) works without IB libraries
        IB = Future = Stock = Index = util = None

ET = "America/New_York"
DATA_DIR = "leadlag_data"
HORIZONS = [3, 6, 12]          # bars ahead (15, 30, 60 minutes)
COOLDOWN = 6                   # min bars between events of the same type in a day
TICK_LEVEL = 1000
TICK_PCT = 0.02               # use the 2% most extreme TICK bars (0 = fixed +/-1000)


# ───────────────────────── Download ─────────────────────────
def third_friday(year: int, month: int) -> dt.date:
    d = dt.date(year, month, 15)
    return d + dt.timedelta(days=(4 - d.weekday()) % 7)


def quarterly_schedule(start: dt.date, end: dt.date):
    """[(contract_month 'YYYYMM', active_from, active_to)] using an 8-day roll before expiry."""
    out = []
    y, m = start.year, ((start.month - 1) // 3) * 3 + 3
    prev_roll = start - dt.timedelta(days=120)
    while True:
        exp = third_friday(y, m)
        roll = exp - dt.timedelta(days=8)
        if roll > start:
            out.append((f"{y}{m:02d}", max(prev_roll, start), min(roll, end)))
        prev_roll = roll
        if roll >= end:
            break
        m += 3
        if m > 12:
            m, y = 3, y + 1
    return out


def fetch(ib, contract, start: dt.date, end: dt.date, use_rth: bool) -> pd.DataFrame:
    """5-minute bars between start and end, requested in 20-day chunks (pacing-safe)."""
    frames = []
    cursor = dt.datetime.combine(end, dt.time(23, 59), tzinfo=dt.timezone.utc)
    stop = dt.datetime.combine(start, dt.time(0, 0), tzinfo=dt.timezone.utc)
    while cursor > stop:
        bars = ib.reqHistoricalData(
            contract, endDateTime=cursor, durationStr="20 D", barSizeSetting="5 mins",
            whatToShow="TRADES", useRTH=use_rth, formatDate=2, timeout=120)
        if not bars:
            break
        df = util.df(bars)
        frames.append(df)
        first = pd.Timestamp(df["date"].iloc[0]).to_pydatetime()
        if first >= cursor:
            break
        cursor = first
        time.sleep(11)  # stay well under IB's 60 requests / 10 minutes
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames).drop_duplicates("date").sort_values("date")
    df["date"] = pd.to_datetime(df["date"], utc=True)
    return df[(df["date"].dt.date >= start)][["date", "open", "high", "low", "close", "volume"]]


def download(args):
    os.makedirs(DATA_DIR, exist_ok=True)
    ib = IB()
    ib.connect(args.host, args.port, clientId=args.client_id, readonly=True)
    end = dt.date.today()
    start = end - dt.timedelta(days=int(args.months * 30.5))
    print(f"Downloading 5-minute bars {start} -> {end}")

    for root in ["ES", "NQ"]:
        parts = []
        for cm, a, b in quarterly_schedule(start, end):
            c = Future(root, cm, "CME", includeExpired=True)
            if not ib.qualifyContracts(c):
                print(f"  ! could not qualify {root} {cm}")
                continue
            print(f"  {root} {cm}: {a} -> {b}")
            df = fetch(ib, c, a, b, use_rth=False)
            if len(df):
                df = df[(df["date"].dt.date >= a) & (df["date"].dt.date < b)]
                df["contract"] = cm
                parts.append(df)
        pd.concat(parts).to_csv(f"{DATA_DIR}/{root}.csv", index=False)

    others = {
        "SMH": Stock("SMH", "SMART", "USD"),
        "VIX": Index("VIX", "CBOE"),
        "TICK": Index("TICK-NYSE", "NYSE"),
    }
    for name, c in others.items():
        try:
            if not ib.qualifyContracts(c):
                raise RuntimeError("not qualified")
            print(f"  {name}")
            df = fetch(ib, c, start, end, use_rth=True)
            if len(df) == 0:
                raise RuntimeError("no data (market data permission?)")
            df.to_csv(f"{DATA_DIR}/{name}.csv", index=False)
        except Exception as e:  # noqa: BLE001
            print(f"  ! {name} skipped: {e}")
    ib.disconnect()


# ───────────────────────── Prep ─────────────────────────
def load(name: str):
    path = f"{DATA_DIR}/{name}.csv"
    if not os.path.exists(path):
        return None
    df = pd.read_csv(path, parse_dates=["date"])
    df["date"] = pd.to_datetime(df["date"], utc=True).dt.tz_convert(ET)
    df = df.set_index("date").sort_index()
    t = df.index.time
    df = df[(t >= dt.time(9, 30)) & (t < dt.time(16, 0))].copy()  # cash session only
    df["day"] = df.index.date
    if "volume" in df and df["volume"].fillna(0).sum() > 0:
        tp = (df["high"] + df["low"] + df["close"]) / 3
        pv = (tp * df["volume"]).groupby(df["day"]).cumsum()
        vv = df["volume"].groupby(df["day"]).cumsum()
        df["vwap"] = pv / vv.replace(0, np.nan)
    df["bar"] = df.groupby("day").cumcount()  # 0 = 9:30 bar
    return df


def fwd(es: pd.DataFrame, h: int) -> pd.Series:
    """ES close h bars ahead minus close now, same day only."""
    nxt = es.groupby("day")["close"].shift(-h)
    return nxt - es["close"]


def summarize(name, side, ev: pd.Series, base: pd.Series, es, extra=None):
    """ev / base: boolean masks on es.index. side=+1 bullish signal, -1 bearish."""
    rows = []
    for label, mask in [("signal", ev), ("baseline", base)]:
        r = {"test": name, "group": label, "n": int(mask.sum())}
        for h in HORIZONS:
            x = (side * fwd(es, h))[mask].dropna()
            r[f"avg_{h*5}m_pts"] = round(x.mean(), 2) if len(x) else np.nan
            r[f"win_{h*5}m_%"] = round(100 * (x > 0).mean(), 1) if len(x) else np.nan
            if h == 6:
                r["t_30m"] = round(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))), 2) if len(x) > 2 and x.std() > 0 else np.nan
        if extra is not None:
            r[extra[0]] = round(100 * extra[1][mask].mean(), 1) if mask.sum() else np.nan
        rows.append(r)
    # stability: signal edge vs baseline in each half of the sample
    days = sorted(es["day"].unique())
    cut = days[len(days) // 2]
    for half, sel in [("1st half", es["day"] < cut), ("2nd half", es["day"] >= cut)]:
        e = (side * fwd(es, 6))[ev & sel].dropna()
        b = (side * fwd(es, 6))[base & sel].dropna()
        rows.append({"test": name, "group": f"{half} edge 30m",
                     "n": len(e), "avg_30m_pts": round(e.mean() - b.mean(), 2) if len(e) and len(b) else np.nan})
    return rows


def cooldown(mask: pd.Series, es: pd.DataFrame) -> pd.Series:
    out = pd.Series(False, index=mask.index)
    last = {}
    for ts in mask[mask].index:
        d, b = es.at[ts, "day"], es.at[ts, "bar"]
        if d not in last or b - last[d] >= COOLDOWN:
            out[ts] = True
            last[d] = b
    return out


def runs(cond: pd.Series, day: pd.Series) -> pd.Series:
    """Length of the current run of True values, reset each day."""
    g = (~cond | (day != day.shift())).cumsum()
    return cond.groupby(g).cumsum()


# ───────────────────────── Tests ─────────────────────────
def test_reclaim(es, ld, lname, events):
    j = es.join(ld[["close", "vwap"]].add_prefix("L_"), how="inner")
    tradable = (j["bar"] >= 3) & (j["bar"] <= 65)   # 9:45 to 15:00
    es_below = j["close"] < j["vwap"]
    es_above = j["close"] > j["vwap"]
    below_run = runs(es_below, j["day"])
    above_run = runs(es_above, j["day"])
    l_up = (j["L_close"] > j["L_vwap"]) & (j.groupby("day")["L_close"].shift(1) <= j.groupby("day")["L_vwap"].shift(1))
    l_dn = (j["L_close"] < j["L_vwap"]) & (j.groupby("day")["L_close"].shift(1) >= j.groupby("day")["L_vwap"].shift(1))

    # did ES reclaim its own VWAP within 12 bars?
    def reclaim_within(above: bool):
        s = (j["close"] > j["vwap"]) if above else (j["close"] < j["vwap"])
        return s.groupby(j["day"]).transform(lambda x: x[::-1].rolling(12, min_periods=1).max()[::-1].shift(-1)).fillna(0).astype(bool)

    base_bull = tradable & es_below & (below_run >= 3)
    ev_bull = cooldown(base_bull & l_up, j)
    base_bear = tradable & es_above & (above_run >= 3)
    ev_bear = cooldown(base_bear & l_dn, j)
    rows = summarize(f"A {lname} reclaims VWAP first (bull)", +1, ev_bull, base_bull, j, ("ES_reclaims_VWAP_12b_%", reclaim_within(True)))
    rows += summarize(f"A {lname} loses VWAP first (bear)", -1, ev_bear, base_bear, j, ("ES_loses_VWAP_12b_%", reclaim_within(False)))
    for ts in ev_bull[ev_bull].index:
        events.append({"time": ts, "test": f"A {lname} bull", "es_close": j.at[ts, "close"]})
    for ts in ev_bear[ev_bear].index:
        events.append({"time": ts, "test": f"A {lname} bear", "es_close": j.at[ts, "close"]})
    return rows


def test_vix(es, vix, events):
    j = es.join(vix[["high", "low"]].add_prefix("V_"), how="inner")
    after10 = (j["bar"] >= 6) & (j["bar"] <= 65)
    g = j.groupby("day")
    es_lod = j["low"] < g["low"].transform(lambda x: x.cummin().shift(1))
    es_hod = j["high"] > g["high"].transform(lambda x: x.cummax().shift(1))
    v_hod = j["V_high"] > g["V_high"].transform(lambda x: x.cummax().shift(1))
    v_lod = j["V_low"] < g["V_low"].transform(lambda x: x.cummin().shift(1))
    base_bull = after10 & es_lod
    ev_bull = cooldown(base_bull & ~v_hod, j)       # ES new low, VIX not new high
    base_bear = after10 & es_hod
    ev_bear = cooldown(base_bear & ~v_lod, j)       # ES new high, VIX not new low
    rows = summarize("B ES new low, VIX no new high (bull)", +1, ev_bull, cooldown(base_bull, j), j)
    rows += summarize("B ES new high, VIX no new low (bear)", -1, ev_bear, cooldown(base_bear, j), j)
    for ts in ev_bull[ev_bull].index:
        events.append({"time": ts, "test": "B VIX bull div", "es_close": j.at[ts, "close"]})
    for ts in ev_bear[ev_bear].index:
        events.append({"time": ts, "test": "B VIX bear div", "es_close": j.at[ts, "close"]})
    return rows


def test_tick(es, tick, events):
    j = es.join(tick[["high", "low"]].add_prefix("T_"), how="inner")
    ok = (j["bar"] >= 1) & (j["bar"] <= 63)
    g = j.groupby("day")
    nxt2_low = pd.concat([g["low"].shift(-1), g["low"].shift(-2)], axis=1).min(axis=1)
    nxt2_high = pd.concat([g["high"].shift(-1), g["high"].shift(-2)], axis=1).max(axis=1)
    # Signal is only KNOWN 2 bars later, so measure from t+2: shift masks forward by 2 bars.
    def at_t2(mask):
        return mask.groupby(j["day"]).shift(2).fillna(False).astype(bool)
    # IBKR's TICK-NYSE bars are smoothed and rarely reach +/-1000, so use the data's own extremes
    lo_lvl = min(-TICK_LEVEL, j["T_low"].quantile(TICK_PCT)) if TICK_PCT else -TICK_LEVEL
    hi_lvl = max(TICK_LEVEL, j["T_high"].quantile(1 - TICK_PCT)) if TICK_PCT else TICK_LEVEL
    lo_lvl = j["T_low"].quantile(TICK_PCT) if TICK_PCT else lo_lvl
    hi_lvl = j["T_high"].quantile(1 - TICK_PCT) if TICK_PCT else hi_lvl
    print(f"  TICK thresholds used: low <= {lo_lvl:.0f}, high >= {hi_lvl:.0f}")
    low_x = ok & (j["T_low"] <= lo_lvl)
    high_x = ok & (j["T_high"] >= hi_lvl)
    bull_ev = at_t2(low_x & (nxt2_low >= j["low"]))     # extreme selling, ES didn't extend lower
    bull_base = at_t2(low_x)
    bear_ev = at_t2(high_x & (nxt2_high <= j["high"]))
    bear_base = at_t2(high_x)
    rows = summarize("C TICK extreme low, ES no new low (bull)", +1, cooldown(bull_ev, j), cooldown(bull_base, j), j)
    rows += summarize("C TICK extreme high, ES no new high (bear)", -1, cooldown(bear_ev, j), cooldown(bear_base, j), j)
    for ts in bull_ev[bull_ev].index:
        events.append({"time": ts, "test": "C TICK bull", "es_close": j.at[ts, "close"]})
    for ts in bear_ev[bear_ev].index:
        events.append({"time": ts, "test": "C TICK bear", "es_close": j.at[ts, "close"]})
    return rows


def test_corr(es, others):
    r_es = es.groupby("day")["close"].pct_change()
    out = []
    for name, df in others.items():
        if df is None:
            continue
        r_x = df.groupby("day")["close"].pct_change().reindex(es.index)
        day = es["day"]
        row = {"symbol": name}
        for k in range(0, 7):
            xk = r_x.groupby(day).shift(k)
            m = r_es.notna() & xk.notna()
            row[f"X leads {k}"] = round(np.corrcoef(r_es[m], xk[m])[0, 1], 3) if m.sum() > 50 else np.nan
        for k in range(1, 4):
            ek = r_es.groupby(day).shift(k)
            m = r_x.notna() & ek.notna()
            row[f"ES leads {k}"] = round(np.corrcoef(r_x[m], ek[m])[0, 1], 3) if m.sum() > 50 else np.nan
        out.append(row)
    return pd.DataFrame(out)


# ───────────────────────── Report ─────────────────────────
GUIDE = """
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
"""


def analyze():
    es = load("ES")
    if es is None:
        sys.exit("No ES data. Run without --skip-download first.")
    data = {n: load(n) for n in ["NQ", "SMH", "VIX", "TICK"]}
    events, rows = [], []
    for lname in ["NQ", "SMH"]:
        if data[lname] is not None and "vwap" in data[lname]:
            rows += test_reclaim(es, data[lname], lname, events)
    if data["VIX"] is not None:
        rows += test_vix(es, data["VIX"], events)
    if data["TICK"] is not None:
        rows += test_tick(es, data["TICK"], events)
    res = pd.DataFrame(rows)
    corr = test_corr(es, {k: v for k, v in data.items() if k in ("NQ", "SMH", "VIX")})

    days = es["day"].nunique()
    md = [f"# ES lead-lag check\n",
          f"Sample: {es['day'].min()} to {es['day'].max()} ({days} sessions), 5-minute bars, RTH.\n",
          "## Event tests\n", res.to_markdown(index=False), "\n## Lead-lag correlation (5-minute returns)\n",
          corr.to_markdown(index=False) if len(corr) else "(no data)", GUIDE]
    with open("leadlag_report.md", "w") as f:
        f.write("\n".join(md))
    pd.DataFrame(events).sort_values("time").to_csv("leadlag_events.csv", index=False)
    pd.set_option("display.width", 200, "display.max_columns", 30)
    print(res.to_string(index=False))
    print()
    print(corr.to_string(index=False))
    print("\nWrote leadlag_report.md and leadlag_events.csv")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--months", type=float, default=6)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=7497)
    p.add_argument("--client-id", type=int, default=77)
    p.add_argument("--skip-download", action="store_true")
    args = p.parse_args()
    if not args.skip_download:
        download(args)
    analyze()


if __name__ == "__main__":
    main()
