"""
Study 6: volatility panel signals and expected-move bands (SPX, daily).

Data: SPX, VIX 2008-12..2026-11; VIX3M 2009-08..; VIX9D 2021-11.. (IBKR).
Part A: what VIX trend / level / term structure / implied-vs-realized say about
  (1) SPX forward returns (excess vs all days), (2) forward realised volatility,
  (3) whether option premium was "well paid": VIX minus the next 20 days' realised vol.
Part B: expected-move bands. 1-day move = prior close * VIX/100/sqrt(252); 5-day = * sqrt(5/252).
  How often SPX closed beyond 1x / 1.5x / 2x, and how often its high/low touched them.
t-stats: Newey-West (lag h). Pass = n_indep >= 30, |t| >= 2, both halves same sign.
"""
import os
import numpy as np, pandas as pd

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
OUT = []
P = lambda s="": OUT.append(str(s))


def rd(n):
    df = pd.read_csv(os.path.join(D, n + ".csv"), parse_dates=["date"]).set_index("date")
    return df[~df.index.duplicated()].sort_index()


def nw_t(x, lag):
    x = np.asarray(x, float); x = x[~np.isnan(x)]; n = len(x)
    if n < 5: return np.nan
    u = x - x.mean(); v = u @ u / n
    for k in range(1, min(lag, n - 1) + 1):
        v += 2 * (1 - k / (lag + 1)) * (u[k:] @ u[:-k]) / n
    return x.mean() / np.sqrt(v / n) if v > 0 else np.nan


spx = rd("SPX"); vix = rd("VIX"); v3m = rd("VIX3M"); v9d = rd("VIX9D")
df = pd.DataFrame({"c": spx.close, "h": spx.high, "l": spx.low, "o": spx.open})
df["vix"] = vix.close; df["v3m"] = v3m.close; df["v9d"] = v9d.close
df = df.dropna(subset=["c", "vix"])
r = np.log(df.c).diff()
df["rv20"] = r.rolling(20).std() * np.sqrt(252) * 100
df["fwd_rv20"] = r.shift(-20).rolling(20).std().shift(-0) * np.sqrt(252) * 100
# realised vol of the NEXT 20 days (t+1..t+20)
df["fwd_rv20"] = pd.Series([r.iloc[i + 1:i + 21].std() * np.sqrt(252) * 100 if i + 21 <= len(r) else np.nan for i in range(len(r))], index=df.index)
for h in [1, 5, 10, 20]:
    df[f"f{h}"] = df.c.shift(-h) / df.c - 1
df["vrp"] = df.vix - df.rv20                        # implied minus trailing realised
df["prem"] = df.vix - df.fwd_rv20                    # implied minus what actually happened next
df["vpct"] = df.vix.rolling(252).apply(lambda x: (x[:-1] < x[-1]).mean() * 100, raw=True)
e10 = df.vix.ewm(span=10, adjust=False).mean(); e20 = df.vix.ewm(span=20, adjust=False).mean()
df["vix_up"] = df.vix > e20
df["vix_trend_up"] = e10 > e20
sma10 = df.vix.rolling(10).mean()
spike = (df.vix >= 1.2 * sma10).astype(int).rolling(5).max()
df["unwind"] = (spike.shift(1) == 1) & (df.vix < sma10) & (df.vix.shift(1) >= sma10.shift(1))   # D3
df["vix_turn_dn"] = (e10 < e20) & (e10.shift(1) >= e20.shift(1))
df["vix_turn_up"] = (e10 > e20) & (e10.shift(1) <= e20.shift(1))
df["ratio"] = df.vix / df.v3m
df["r9"] = df.v9d / df.vix
df["fv_rel"] = df.fwd_rv20 / df.fwd_rv20.mean()
df = df.iloc[252:]   # warm-up for percentile


def test(mask, label, cols=("f1", "f5", "f10", "f20")):
    rows = []
    for col in cols:
        h = int(col[1:])
        v = df.dropna(subset=[col])
        ex = (v[col] - v[col].mean())[mask.reindex(v.index).fillna(False)]
        if len(ex) < 5: continue
        mid = v.index[len(v) // 2]
        h1, h2 = ex[ex.index < mid].mean(), ex[ex.index >= mid].mean()
        t = nw_t(ex.values, h)
        ok = len(ex) / h >= 30 and abs(t) >= 2 and np.sign(h1) == np.sign(h2) == np.sign(ex.mean())
        rows.append(dict(signal=label, h=h, n=len(ex), excess_pct=ex.mean() * 100, hit=(v[col][mask.reindex(v.index).fillna(False)] > 0).mean(), t=t, half1=h1 * 100, half2=h2 * 100, PASS=ok))
    m = mask.reindex(df.index).fillna(False)
    fv = df.loc[m, "fv_rel"].mean(); pr = df.loc[m, "prem"].dropna()
    return rows, dict(signal=label, days=int(m.sum()), fwd_vol_x=fv, prem_mean=pr.mean(), prem_pos=(pr > 0).mean(), prem_t=nw_t(pr.values, 20))


SIG = {
    "VIX percentile < 20 (cheap)": df.vpct < 20,
    "VIX percentile 20-80": (df.vpct >= 20) & (df.vpct <= 80),
    "VIX percentile > 80 (expensive)": df.vpct > 80,
    "VIX above its 20 EMA (rising)": df.vix_up,
    "VIX below its 20 EMA (falling)": ~df.vix_up,
    "VIX 10 EMA > 20 EMA (uptrend)": df.vix_trend_up,
    "VIX 10 EMA < 20 EMA (downtrend)": ~df.vix_trend_up,
    "VIX trend turns DOWN (10/20 cross)": df.vix_turn_dn,
    "VIX trend turns UP (10/20 cross)": df.vix_turn_up,
    "VIX spike unwind (D3)": df.unwind,
    "VIX/VIX3M >= 1 (backwardation)": df.ratio >= 1,
    "VIX/VIX3M < 0.85 (calm)": df.ratio < 0.85,
    "VIX9D/VIX > 1 (near-term stress)": df.r9 > 1,
    "VIX9D/VIX < 0.85 (near-term calm)": df.r9 < 0.85,
    "VRP < 0 (realised > implied)": df.vrp < 0,
    "VRP 0-4": (df.vrp >= 0) & (df.vrp <= 4),
    "VRP > 4 (premium rich)": df.vrp > 4,
    "VIX falling AND below 80th pct": (~df.vix_up) & (df.vpct <= 80),
    "VIX rising AND above 80th pct": df.vix_up & (df.vpct > 80),
}
rows, vrows = [], []
for k, m in SIG.items():
    a, b = test(m, k); rows += a; vrows.append(b)
T = pd.DataFrame(rows); V = pd.DataFrame(vrows)
base_prem = df.prem.dropna()
P("# Study 6 - volatility panel and expected-move bands (SPX daily, %s to %s)\n" % (df.index[0].date(), df.index[-1].date()))
P("## A1. SPX forward returns after each volatility signal (excess vs all-day average, %)")
P(T.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
P("\n## A2. What happened to volatility and option premium next")
P(f"All days: next-20d realised vol {df.fwd_rv20.mean():.1f}; VIX minus next-20d realised = {base_prem.mean():.2f} pts on average, positive {100*(base_prem>0).mean():.0f}% of days")
P(V.to_string(index=False, float_format=lambda x: f"{x:.2f}"))

# ---------------- Part B: expected-move bands ----------------
P("\n## B. Expected-move bands (implied from VIX at the prior close)")
b = df.copy()
b["pc"] = b.c.shift(1); b["pv"] = b.vix.shift(1); b["pv9"] = b.v9d.shift(1); b["pratio"] = b.ratio.shift(1); b["ppct"] = b.vpct.shift(1)
b["em1"] = b.pc * b.pv / 100 / np.sqrt(252)
b["em1_9"] = b.pc * b.pv9 / 100 / np.sqrt(252)
b["ret"] = b.c - b.pc
b["up_x"] = (b.h - b.pc); b["dn_x"] = (b.pc - b.l)
def band_tab(sub, em, label):
    out = []
    for k in [0.5, 1.0, 1.25, 1.5, 2.0]:
        e = sub[em] * k
        out.append(dict(set=label, mult=k, n=len(sub), close_outside=(sub.ret.abs() > e).mean() * 100,
                        close_below=(sub.ret < -e).mean() * 100, close_above=(sub.ret > e).mean() * 100,
                        touch_low=(sub.dn_x > e).mean() * 100, touch_high=(sub.up_x > e).mean() * 100))
    return out
bb = b.dropna(subset=["em1", "ret"])
rows = band_tab(bb, "em1", "1-day, VIX, all")
mid = bb.index[len(bb) // 2]
rows += band_tab(bb[bb.index < mid], "em1", "1-day, VIX, 1st half")
rows += band_tab(bb[bb.index >= mid], "em1", "1-day, VIX, 2nd half")
rows += band_tab(bb[bb.pratio >= 1], "em1", "1-day, VIX, backwardation")
rows += band_tab(bb[bb.pratio < 0.85], "em1", "1-day, VIX, calm ratio")
rows += band_tab(bb[bb.ppct > 80], "em1", "1-day, VIX, VIX pct>80")
rows += band_tab(bb[bb.ppct < 20], "em1", "1-day, VIX, VIX pct<20")
b9 = bb.dropna(subset=["em1_9"])
rows += band_tab(b9, "em1", "1-day, VIX, 2022-26")
rows += band_tab(b9, "em1_9", "1-day, VIX9D, 2022-26")
P(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:.1f}"))
P("Normal-distribution reference (two-sided close outside): 0.5x 61.7%, 1x 31.7%, 1.25x 21.1%, 1.5x 13.4%, 2x 4.6%")

# 5-day (weekly) bands from Friday close to next Friday close, plus intraweek touches
w = df.copy()
w["wk"] = w.index.to_period("W-FRI")
fr = w.groupby("wk").tail(1)
fr = fr.assign(nc=fr.c.shift(-1), wh=w.groupby("wk").h.max().shift(-1).values, wl=w.groupby("wk").l.min().shift(-1).values)
fr["em5"] = fr.c * fr.vix / 100 * np.sqrt(5 / 252)
fr["em5_9"] = fr.c * fr.v9d / 100 * np.sqrt(5 / 252)
fr = fr.dropna(subset=["nc", "em5"])
wrows = []
for lab, em, sub in [("weekly, VIX, all", "em5", fr), ("weekly, VIX, 2022-26", "em5", fr.dropna(subset=["em5_9"])), ("weekly, VIX9D, 2022-26", "em5_9", fr.dropna(subset=["em5_9"])),
                     ("weekly, VIX, backwardation", "em5", fr[fr.ratio >= 1]), ("weekly, VIX, calm ratio", "em5", fr[fr.ratio < 0.85])]:
    mv = sub.nc - sub.c
    for k in [1.0, 1.5, 2.0]:
        e = sub[em] * k
        wrows.append(dict(set=lab, mult=k, n=len(sub), close_outside=(mv.abs() > e).mean() * 100, close_below=(mv < -e).mean() * 100,
                          close_above=(mv > e).mean() * 100, touch_low=((sub.c - sub.wl) > e).mean() * 100, touch_high=((sub.wh - sub.c) > e).mean() * 100))
P(pd.DataFrame(wrows).to_string(index=False, float_format=lambda x: f"{x:.1f}"))

# realised / implied ratio of daily moves
P(f"\nTypical day: |close-to-close move| / 1x expected move = median {(bb.ret.abs()/bb.em1).median():.2f}, mean {(bb.ret.abs()/bb.em1).mean():.2f}")
P("\n## Current reading (last close)")
last = df.iloc[-1]
P(f"{df.index[-1].date()}: VIX {last.vix:.2f} (pct {last.vpct:.0f}), 20EMA {e20.iloc[-1]:.2f}, 10EMA {e10.iloc[-1]:.2f}, VIX/VIX3M {last.ratio:.3f}, VIX9D/VIX {last.r9:.3f}, SPX RV20 {last.rv20:.1f}, VRP {last.vrp:.1f}, 1-day EM {last.c*last.vix/100/np.sqrt(252):.1f} pts")
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vol_results.txt"), "w").write("\n".join(OUT))
print("\n".join(OUT))
