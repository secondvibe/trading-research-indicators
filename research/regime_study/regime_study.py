"""
Global Regime validation study (Study 5).

Rebuilds the Global Regime indicator's daily logic in Python and measures what
happened after each state, across index ETFs, SPX (2008+) and single stocks.

State (Swing preset, as in global_regime.pine):
  short-term clock: EMA10 > EMA20 (daily)
  long-term clock : close vs 200-day SMA, flips only after clearing it by 0.5% (sticky)
  RANGE if ADX(14) < 20; otherwise UPTREND / PULLBACK IN UPTREND / BOUNCE IN DOWNTREND / DOWNTREND
  a new state must hold 2 bars before it is shown
Position preset: EMA20 > EMA50, close > close 252 bars ago.

Signal at close t, forward returns close t -> close t+h (h = 1, 5, 10, 20).
t-stats use Newey-West (lag h) on overlapping returns. Pass = n >= 30 independent
periods (n/h), |t| >= 2, same sign in both halves of each symbol's history.
Prices are split-adjusted, not dividend-adjusted (dividends ignored).
"""
import glob, os, sys
import numpy as np, pandas as pd

DATA = os.path.join(os.path.dirname(__file__), "data")
HS = [1, 5, 10, 20]
STATES = ["UPTREND", "PULLBACK IN UPTREND", "BOUNCE IN DOWNTREND", "DOWNTREND", "RANGE"]


def rma(x, n):
    return x.ewm(alpha=1 / n, adjust=False).mean()


def adx(df, n=14):
    up = df.high.diff(); dn = -df.low.diff()
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = pd.concat([df.high - df.low, (df.high - df.close.shift()).abs(), (df.low - df.close.shift()).abs()], axis=1).max(axis=1)
    atr = rma(tr, n)
    pdi = 100 * rma(pd.Series(pdm, df.index), n) / atr
    mdi = 100 * rma(pd.Series(mdm, df.index), n) / atr
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi)
    return rma(dx, n), atr


def regime(df, preset="Swing", adx_range=20, buf=0.5, confirm=2):
    c = df.close
    if preset == "Swing":
        st_up = c.ewm(span=10, adjust=False).mean() > c.ewm(span=20, adjust=False).mean()
        ma = c.rolling(200).mean()
        lt = np.zeros(len(c)); s = 0
        for i in range(len(c)):
            m = ma.iat[i]
            if not np.isnan(m):
                if c.iat[i] > m * (1 + buf / 100): s = 1
                elif c.iat[i] < m * (1 - buf / 100): s = -1
            lt[i] = s
    else:  # Position
        st_up = c.ewm(span=20, adjust=False).mean() > c.ewm(span=50, adjust=False).mean()
        lt = np.where(c.shift(252).notna(), np.where(c > c.shift(252), 1, -1), 0)
    a, atr = adx(df)
    raw = []
    for i in range(len(c)):
        if lt[i] == 0 or np.isnan(a.iat[i]) or i < 60: raw.append(""); continue
        if a.iat[i] < adx_range: raw.append("RANGE")
        elif lt[i] == 1: raw.append("UPTREND" if st_up.iat[i] else "PULLBACK IN UPTREND")
        else: raw.append("BOUNCE IN DOWNTREND" if st_up.iat[i] else "DOWNTREND")
    state, pend, held, out = "", "", 0, []
    for r in raw:
        if r:
            if r == pend: held += 1
            else: pend, held = r, 1
            if held >= confirm: state = pend
        out.append(state)
    df = df.copy()
    df["state"] = out; df["adx"] = a; df["ltdir"] = lt
    atrp = atr / c * 100
    df["volrk"] = atrp.rolling(252).apply(lambda x: (x[:-1] < x[-1]).mean() * 100 if len(x) else np.nan, raw=True)
    e20 = c.ewm(span=20, adjust=False).mean()
    df["ext"] = (c - e20) / atr
    d = c.diff(); g = rma(d.clip(lower=0), 2); l = rma(-d.clip(upper=0), 2)
    df["rsi2"] = 100 - 100 / (1 + g / l)
    for h in HS:
        df[f"f{h}"] = c.shift(-h) / c - 1
    df["ret1"] = c.pct_change()
    df["fvol20"] = df.ret1.shift(-1).rolling(20).std().shift(-19) * np.sqrt(252)
    return df


def nw_t(x, lag):
    x = np.asarray(x, float); x = x[~np.isnan(x)]; n = len(x)
    if n < 3: return np.nan
    m = x.mean(); u = x - m
    v = (u @ u) / n
    for k in range(1, min(lag, n - 1) + 1):
        v += 2 * (1 - k / (lag + 1)) * (u[k:] @ u[:-k]) / n
    return m / np.sqrt(v / n) if v > 0 else np.nan


def load():
    out = {}
    for f in sorted(glob.glob(os.path.join(DATA, "*.csv"))):
        df = pd.read_csv(f)
        df.columns = [x.lower() for x in df.columns]
        df["date"] = pd.to_datetime(df["date"])
        out[os.path.basename(f)[:-4]] = df.set_index("date")[["open", "high", "low", "close"]].dropna()
    return out


def cond_table(frames, mask_fn, label):
    """Excess forward return (vs each symbol's own mean) when mask is true, pooled + per-half."""
    rows = []
    for h in HS:
        xs, halves, nsym_pos, nsym = [], {0: [], 1: []}, 0, 0
        for sym, df in frames.items():
            v = df.dropna(subset=[f"f{h}"])
            v = v[v.state != ""]
            m = mask_fn(v)
            ex = (v[f"f{h}"] - v[f"f{h}"].mean())[m]
            if len(ex) == 0: continue
            xs.append(ex)
            mid = v.index[len(v) // 2]
            halves[0].append(ex[ex.index < mid]); halves[1].append(ex[ex.index >= mid])
            if len(ex) >= 20:
                nsym += 1; nsym_pos += ex.mean() > 0
        if not xs: continue
        allx = pd.concat(xs)
        # pooled NW t: treat concatenation per symbol (lag h within symbol approx)
        t = nw_t(allx.values, h)
        h1 = pd.concat(halves[0]).mean() if halves[0] else np.nan
        h2 = pd.concat(halves[1]).mean() if halves[1] else np.nan
        n_ind = len(allx) / h
        ok = n_ind >= 30 and abs(t) >= 2 and np.sign(h1) == np.sign(h2) == np.sign(allx.mean())
        rows.append(dict(test=label, h=h, n_days=len(allx), n_indep=int(n_ind), excess_bp=allx.mean() * 1e4,
                         t=t, half1_bp=h1 * 1e4, half2_bp=h2 * 1e4, sym_pos=f"{nsym_pos}/{nsym}", PASS=ok))
    return rows


def strat(frames, long_states, short_states=()):
    """Daily: hold next day's return when yesterday's close state is in the set. Equal-weight across symbols."""
    res = {}
    for sym, df in frames.items():
        v = df[df.state != ""].copy()
        pos = v.state.isin(long_states).astype(float) - v.state.isin(short_states).astype(float)
        r = pos.shift(1) * v.ret1
        bh = v.ret1
        res[sym] = (r.fillna(0), bh.fillna(0), pos.shift(1).fillna(0))
    def stats(r):
        eq = (1 + r).cumprod(); dd = (eq / eq.cummax() - 1).min()
        ann = (1 + r).prod() ** (252 / len(r)) - 1
        sh = r.mean() / r.std() * np.sqrt(252) if r.std() > 0 else np.nan
        return ann, sh, dd
    out = []
    for sym, (r, bh, p) in res.items():
        a, s, d = stats(r); a2, s2, d2 = stats(bh)
        out.append(dict(sym=sym, years=round(len(r) / 252, 1), exposure=p.abs().mean(), strat_ann=a, strat_sharpe=s, strat_maxdd=d,
                        bh_ann=a2, bh_sharpe=s2, bh_maxdd=d2))
    return pd.DataFrame(out)


def main():
    raw = load()
    out_lines = []
    P = lambda s="": out_lines.append(str(s))
    for preset in ["Swing", "Position"]:
        frames = {k: regime(v, preset) for k, v in raw.items()}
        if preset == "Swing":
            swing = frames
        P(f"\n# Preset: {preset}\n")
        # state time share and forward stats
        rows = []
        for st in STATES:
            for h in [5, 20]:
                xs = [df.loc[df.state == st, f"f{h}"].dropna() for df in frames.values()]
                allx = pd.concat(xs)
                fv = pd.concat([df.loc[df.state == st, "fvol20"].dropna() for df in frames.values()])
                rows.append(dict(state=st, h=h, share=sum((df.state == st).sum() for df in frames.values()) / sum((df.state != "").sum() for df in frames.values()),
                                 mean_bp=allx.mean() * 1e4, hit=(allx > 0).mean(), fwd_vol=fv.mean()))
        P(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:.3f}"))
        tests = []
        for st in STATES:
            tests += cond_table(frames, lambda v, st=st: v.state == st, st)
        tests += cond_table(frames, lambda v: v.ltdir == 1, "Long-term clock UP")
        tests += cond_table(frames, lambda v: (v.state == "PULLBACK IN UPTREND") & (v.rsi2 < 10), "Pullback in uptrend & RSI2<10")
        tests += cond_table(frames, lambda v: (v.ext >= 2.5) | (v.rsi2 >= 90), "Stretched up")
        tests += cond_table(frames, lambda v: (v.ext <= -2.5) | (v.rsi2 <= 10), "Stretched down")
        tests += cond_table(frames, lambda v: ((v.ext <= -2.5) | (v.rsi2 <= 10)) & (v.ltdir == 1), "Stretched down in long-term UP")
        tests += cond_table(frames, lambda v: ((v.ext >= 2.5) | (v.rsi2 >= 90)) & (v.ltdir == -1), "Stretched up in long-term DOWN")
        tests += cond_table(frames, lambda v: v.volrk > 80, "Volatility high (>80 pct)")
        tests += cond_table(frames, lambda v: (v.rsi2 <= 10) & (v.ext > -2.5), "RSI2<=10 only (not 2.5 ATR)")
        tests += cond_table(frames, lambda v: (v.ext <= -2.5), "2.5 ATR below EMA20 only")
        tests += cond_table(frames, lambda v: ((v.ext <= -2.5) | (v.rsi2 <= 10)) & (v.state == "DOWNTREND"), "Stretched down in DOWNTREND")
        tests += cond_table(frames, lambda v: ((v.ext <= -2.5) | (v.rsi2 <= 10)) & (v.state == "RANGE"), "Stretched down in RANGE")
        T = pd.DataFrame(tests)
        T.to_csv(os.path.join(os.path.dirname(__file__), f"tests_{preset}.csv"), index=False)
        spx = {"SPX": frames["SPX"]}
        ts = []
        for st in STATES:
            ts += cond_table(spx, lambda v, st=st: v.state == st, st)
        ts += cond_table(spx, lambda v: (v.ext <= -2.5) | (v.rsi2 <= 10), "Stretched down")
        ts += cond_table(spx, lambda v: ((v.ext <= -2.5) | (v.rsi2 <= 10)) & (v.ltdir == 1), "Stretched down in long-term UP")
        P("\n## SPX only, 2009-2026 (deep history)\n")
        P(pd.DataFrame(ts).to_string(index=False, float_format=lambda x: f"{x:.2f}"))
        P("\n## Next-20-day realised vol by state, relative to each symbol's average\n")
        vs = []
        for df in frames.values():
            d = df[df.state != ""].dropna(subset=["fvol20"])
            vs.append(d[["state"]].assign(rel=d.fvol20 / d.fvol20.mean(), dd=(d.close.shift(-20).rolling(1).min())))
        vs = pd.concat(vs)
        P(vs.groupby("state").rel.agg(["size", "mean"]).to_string(float_format=lambda x: f"{x:.2f}"))
        P("\n## Excess forward return vs each symbol's average (bp), pooled\n")
        P(T.to_string(index=False, float_format=lambda x: f"{x:.2f}"))
        # vol prediction
        P("\n## Next-20-day realised vol (annualised) by volatility tag\n")
        vv = []
        for df in frames.values():
            d = df[df.state != ""].dropna(subset=["volrk", "fvol20"])
            d = d.assign(tag=np.where(d.volrk > 80, "high", np.where(d.volrk < 20, "calm", "normal")))
            vv.append(d[["tag", "fvol20"]].assign(rel=d.fvol20 / d.fvol20.mean()))
        vv = pd.concat(vv)
        P(vv.groupby("tag").agg(n=("rel", "size"), fwd_vol_vs_avg=("rel", "mean")).to_string(float_format=lambda x: f"{x:.2f}"))
        for name, L, S in [("Long UPTREND only", ["UPTREND"], []),
                           ("Long when long-term clock up (UPTREND + PULLBACK)", ["UPTREND", "PULLBACK IN UPTREND"], []),
                           ("Long all except DOWNTREND", ["UPTREND", "PULLBACK IN UPTREND", "BOUNCE IN DOWNTREND", "RANGE"], []),
                           ("Long UPTREND / short DOWNTREND", ["UPTREND"], ["DOWNTREND"])]:
            sdf = strat(frames, L, S)
            P(f"\n## Strategy: {name}\n")
            P(sdf.to_string(index=False, float_format=lambda x: f"{x:.2f}"))
            P(f"median Sharpe diff (strat - B&H): {(sdf.strat_sharpe - sdf.bh_sharpe).median():.2f}; "
              f"symbols with smaller max drawdown: {(sdf.strat_maxdd > sdf.bh_maxdd).sum()}/{len(sdf)}; "
              f"symbols with higher return: {(sdf.strat_ann > sdf.bh_ann).sum()}/{len(sdf)}")
    # current reading
    P("\n## Current Swing state (as of last close)\n")
    for k, df in swing.items():
        r = df.iloc[-1]
        P(f"{k:6s} {df.index[-1].date()} {r.state:22s} ADX {r.adx:5.1f}")
    txt = "\n".join(out_lines)
    open(os.path.join(os.path.dirname(__file__), "regime_results.txt"), "w").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
