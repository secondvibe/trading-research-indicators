"""Study 9: candidate trend / reference levels for Key Levels, tested on ES 5-minute bars.

Usage: python3 study9_levels.py <data_dir with ES.csv> [SPX.csv]   -> study9_results.txt

Same method as Study 8: the FIRST regular-session touch of each level per day (09:35-15:30 ET),
side = the direction price came from. edge30 = ES points in the BOUNCE direction 30 minutes later,
minus the same for touches of random prices inside that day's range. Positive edge = level tends
to hold / bounce; negative = price tends to continue through it (a "break" level).
Pass: n >= 30, |t| >= 2, both halves same sign as the overall edge.
Prices are back-adjusted across contract rolls (Panama) so multi-day levels line up.
"""
import datetime as dt, math, os, sys
import numpy as np, pandas as pd

ET = "America/New_York"
DATA = sys.argv[1] if len(sys.argv) > 1 else "data18"
OUTF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "study9_results.txt")
OUT = []
P = lambda s="": (OUT.append(str(s)), print(s))
rng = np.random.default_rng(9)

es = pd.read_csv(os.path.join(DATA, "ES.csv"))
es["date"] = pd.to_datetime(es["date"], utc=True).dt.tz_convert(ET)
es = es.set_index("date").sort_index()
es = es[~es.index.duplicated()]
# Panama back-adjustment at each contract change
chg = np.where(es.contract.values[1:] != es.contract.values[:-1])[0] + 1
adj = np.zeros(len(es))
for i in chg:
    gap = es.open.values[i] - es.close.values[i - 1]
    adj[:i] += gap
for c in ("open", "high", "low", "close"):
    es[c] = es[c] + adj
t = es.index.time
es["rth"] = (t >= dt.time(9, 30)) & (t < dt.time(16, 0))
es["day"] = es.index.date
es["tmin"] = es.index.hour * 60 + es.index.minute
tr = pd.concat([es.high - es.low, (es.high - es.close.shift()).abs(), (es.low - es.close.shift()).abs()], axis=1).max(axis=1)
es["atr"] = tr.ewm(alpha=1 / 14, adjust=False).mean()
rolldays = set(es.index[chg].date) if len(chg) else set()
N = len(es)
H, L, C, O, V = es.high.values, es.low.values, es.close.values, es.open.values, es.volume.fillna(0).values
ATR, RTH, TMIN = es.atr.values, es.rth.values, es.tmin.values
DAY = np.array(es.day.values)
days = sorted(set(DAY[RTH]))
dayidx = {d: np.where((DAY == d) & RTH)[0] for d in days}
dayidx = {d: ix for d, ix in dayidx.items() if len(ix) >= 70}   # full sessions only
days = sorted(dayidx)
P(f"# Study 9: candidate levels on ES 5-minute bars, {days[0]} to {days[-1]} ({len(days)} full RTH sessions, back-adjusted)\n")

# Daily RTH bars
dly = pd.DataFrame({d: dict(o=O[ix[0]], h=H[ix].max(), l=L[ix].min(), c=C[ix[-1]]) for d, ix in dayidx.items()}).T
dly.index = pd.to_datetime(dly.index)
dly["wk"] = dly.index.to_period("W-FRI"); dly["mo"] = dly.index.to_period("M")
dtr = pd.concat([dly.h - dly.l, (dly.h - dly.c.shift()).abs(), (dly.l - dly.c.shift()).abs()], axis=1).max(axis=1)
dly["adr"] = dtr.rolling(14).mean().shift(1)            # known before the session

def profile(ix, tick=1.0):
    """Volume profile of a session from 5m bars: each bar's volume spread evenly over its range."""
    lo, hi = L[ix].min(), H[ix].max()
    bins = np.arange(math.floor(lo), math.ceil(hi) + tick, tick)
    vol = np.zeros(len(bins))
    for k in ix:
        a = np.searchsorted(bins, L[k]); b = max(a + 1, np.searchsorted(bins, H[k], side="right"))
        vol[a:b] += V[k] / (b - a)
    poc = int(vol.argmax()); tot = vol.sum(); inc = vol[poc]; lo_i = hi_i = poc
    while inc < 0.7 * tot:
        up = vol[hi_i + 1] if hi_i + 1 < len(vol) else -1
        dn = vol[lo_i - 1] if lo_i - 1 >= 0 else -1
        if up >= dn: hi_i += 1; inc += up
        else: lo_i -= 1; inc += dn
    return bins[poc], bins[hi_i], bins[lo_i]

rows = []
for n_, d in enumerate(days):
    if n_ < 21 or d in rolldays: continue
    ix = dayidx[d]; pd_ = days[n_ - 1]; pix = dayidx[pd_]
    ts = pd.Timestamp(d); prevrows = dly.loc[:pd.Timestamp(pd_)]
    lv = {}
    ph, pl, pc = prevrows.h.iloc[-1], prevrows.l.iloc[-1], prevrows.c.iloc[-1]
    lv["PDH (reference)"] = ph; lv["PDL (reference)"] = pl
    lv["PD midpoint"] = (ph + pl) / 2
    poc, vah, val = profile(pix)
    lv["PD POC"], lv["PD VAH"], lv["PD VAL"] = poc, vah, val
    pp = (ph + pl + pc) / 3
    lv["Pivot P"], lv["Pivot R1"], lv["Pivot S1"] = pp, 2 * pp - pl, 2 * pp - ph
    wk = ts.to_period("W-FRI"); mo = ts.to_period("M")
    pw = prevrows[prevrows.wk < wk]; pw = pw[pw.wk == pw.wk.max()] if len(pw) else pw
    if len(pw): lv["Prior week high"], lv["Prior week low"] = pw.h.max(), pw.l.min()
    pm = prevrows[prevrows.mo < mo]; pm = pm[pm.mo == pm.mo.max()] if len(pm) else pm
    if len(pm) >= 15: lv["Prior month high"], lv["Prior month low"] = pm.h.max(), pm.l.min()
    tw = prevrows[prevrows.wk == wk]
    if len(tw): lv["Week-to-date high"], lv["Week-to-date low"] = tw.h.max(), tw.l.min()
    if len(tw): lv["Week open"] = tw.o.iloc[0]
    tm = prevrows[prevrows.mo == mo]
    if len(tm): lv["Month open"] = tm.o.iloc[0]
    last20 = prevrows.iloc[-20:]
    lv["20-day high"], lv["20-day low"] = last20.h.max(), last20.l.min()
    last5 = prevrows.iloc[-5:]
    lv["5-day high"], lv["5-day low"] = last5.h.max(), last5.l.min()
    adr = dly.adr.loc[ts]
    if not np.isnan(adr):
        lv["Open + ADR"], lv["Open - ADR"] = O[ix[0]] + adr, O[ix[0]] - adr
        lv["Open + ADR/2"], lv["Open - ADR/2"] = O[ix[0]] + adr / 2, O[ix[0]] - adr / 2
    lo_, hi_ = L[ix].min(), H[ix].max()
    items = [(k, v, 1) for k, v in lv.items()]
    ib = ix[:12]                                         # initial balance 09:30-10:30
    items += [("IB high", H[ib].max(), 12), ("IB low", L[ib].min(), 12)]
    items += [("Random", x, 1) for x in rng.uniform(lo_, hi_, 8)]
    for name_, lvl, start in items:
        for j in ix[start:]:
            if TMIN[j] > 15 * 60 + 30: break
            pcl = C[j - 1]
            if pcl > lvl and L[j] <= lvl: side = 1
            elif pcl < lvl and H[j] >= lvl: side = -1
            else: continue
            a = ATR[j]
            def f(k):
                k2 = min(j + k, N - 1)
                return side * (C[k2] - lvl) if DAY[k2] == d else np.nan
            brk = any((side > 0 and C[k] < lvl - 0.25 * a) or (side < 0 and C[k] > lvl + 0.25 * a) for k in range(j, min(j + 6, N)) if DAY[k] == d)
            # did the day later go 1 ATR(5m)x4 beyond the level in the break direction? (follow-through)
            rest = [k for k in range(j, ix[-1] + 1)]
            ext = -side * (np.min(L[rest]) - lvl) if side > 0 else (np.max(H[rest]) - lvl)
            rows.append(dict(level=name_, day=d, side=side, brk=brk, f3=f(3), f6=f(6), f12=f(12), atr=a, ext=ext,
                             dist=abs(lvl - C[ix[0]]) / a))
            break
LV = pd.DataFrame(rows)
base = LV[LV.level == "Random"]
mid = days[len(days) // 2]
out = []
for name_ in LV.level.unique():
    dd = LV[LV.level == name_]
    x = dd.f6.dropna(); bx = base.f6.dropna()
    diff = x.mean() - bx.mean()
    se = math.sqrt(x.var() / len(x) + bx.var() / len(bx)) if len(x) > 2 else np.nan
    h1 = dd[dd.day < mid].f6.mean() - base[base.day < mid].f6.mean(); h2 = dd[dd.day >= mid].f6.mean() - base[base.day >= mid].f6.mean()
    tt = diff / se if se and se > 0 else np.nan
    touched = len(dd) / sum(1 for d in days[21:] if d not in rolldays) * 100
    out.append(dict(level=name_, touch_days_pct=touched, n=len(dd), held_pct=100 * (1 - dd.brk.mean()), bounce15=dd.f3.mean(),
                    bounce30=x.mean(), bounce60=dd.f12.mean(), edge30=diff, t=tt, h1=h1, h2=h2,
                    verdict=("—" if name_ == "Random" else ("PASS: holds" if diff > 0 else "PASS: breaks") if (len(dd) >= 30 and abs(tt) >= 2 and np.sign(h1) == np.sign(h2) == np.sign(diff)) else "no edge")))
R = pd.DataFrame(out).sort_values("edge30", ascending=False)
P("touch_days_pct = share of sessions where the level was touched in RTH. held_pct = did NOT close through by 0.25 ATR within 30 min.")
P("bounceN = ES points away from the level in the bounce direction after N min. edge30 = bounce30 minus random levels.\n")
P(R.to_string(index=False, float_format=lambda v: f"{v:.1f}"))
# Combined: does a level that also sits near another level (confluence within 2 pts) behave differently?
P("\nRandom baseline held %.0f%%, 30-min bounce %.1f pts (n %d)." % (100 * (1 - base.brk.mean()), base.f6.mean(), len(base)))
open(OUTF, "w").write("\n".join(OUT))
LV.to_csv(os.path.join(os.path.dirname(OUTF), "study9_touches.csv"), index=False)
