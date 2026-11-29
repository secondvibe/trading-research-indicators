"""
Studies 7 + 8: do the Trend Breaks and Key Levels signals hold up on ES 5-minute bars?

Study 7 (Trend Breaks): rebuilds the indicator's default logic (pivots 10/5, falling-high / rising-low
trendlines, break = close beyond line by 0.15 ATR, strong = RVOL >= 1.5 and right side of RTH VWAP,
retest within 20 bars within 0.15 ATR, failed = close back through the line) on all ES bars, and trades
every signal that fires 09:35-15:30 ET: entry at the signal-bar close, stop per the indicator ("Tight",
capped at 1.5 ATR), target 2R, exit at 15:55 if neither is hit. Baseline: random RTH entries with the
same stop distance rules.

Study 8 (Key Levels): first RTH touch of each level per day (PDH, PDL, PDC, ONH, ONL, ORH/ORL after
10:00, VWAP, VWAP +-1/2 sigma, round numbers every 50). Outcome in the "bounce" direction (away from
the level, back to the side price came from) after 15/30/60 min, and how often price closed through
the level by 0.25 ATR within 30 min. Baseline: the same measurements at random prices inside each
day's range.

Usage: python3 intraday_study.py [data_dir]   (default ./leadlag_data)
"""
import datetime as dt
import math
import os
import sys

import numpy as np
import pandas as pd

ET = "America/New_York"
DATA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "leadlag_data")
OUTF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "intraday_results.txt")
OUT = []
P = lambda s="": (OUT.append(str(s)), print(s))
rng = np.random.default_rng(7)

# ───────────────────────── Data ─────────────────────────
es = pd.read_csv(os.path.join(DATA, "ES.csv"))
es["date"] = pd.to_datetime(es["date"], utc=True).dt.tz_convert(ET)
es = es.set_index("date").sort_index()
es = es[~es.index.duplicated()]
t = es.index.time
es["rth"] = (t >= dt.time(9, 30)) & (t < dt.time(16, 0))
es["day"] = es.index.date
es["tmin"] = es.index.hour * 60 + es.index.minute
# ATR (RMA, like ta.atr)
tr = pd.concat([es.high - es.low, (es.high - es.close.shift()).abs(), (es.low - es.close.shift()).abs()], axis=1).max(axis=1)
es["atr"] = tr.ewm(alpha=1 / 14, adjust=False).mean()
es["rvol"] = es.volume / es.volume.rolling(20).mean()
# roll days: price jumps between contracts; drop signals within a day of a contract change
es["roll"] = es["contract"] != es["contract"].shift()
rollday = set(es.index[es.roll].date)
# RTH VWAP + sigma
r = es[es.rth].copy()
tp = (r.high + r.low + r.close) / 3
v = r.volume.fillna(0)
cv = v.groupby(r.day).cumsum().replace(0, np.nan)
r["vwap"] = (tp * v).groupby(r.day).cumsum() / cv
r["vsd"] = np.sqrt(((tp * tp * v).groupby(r.day).cumsum() / cv - r.vwap ** 2).clip(lower=0))
es = es.join(r[["vwap", "vsd"]])
N = len(es)
H, L, C, O = es.high.values, es.low.values, es.close.values, es.open.values
ATR, RVOL, VW = es.atr.values, es.rvol.values, es.vwap.values
RTH, TMIN = es.rth.values, es.tmin.values
DAY = np.array(es.day.values)
days = sorted(set(DAY[RTH]))
P(f"# Studies 7 + 8 on ES 5-minute bars, {days[0]} to {days[-1]} ({len(days)} RTH sessions)\n")

# daily regime context (Global Regime Swing state from SPX daily, from regime_study data if present)
ctx = {}
spxf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "SPX.csv")
if os.path.exists(spxf):
    sp = pd.read_csv(spxf, parse_dates=["date"]).set_index("date").close
    e10, e20, s200 = sp.ewm(span=10, adjust=False).mean(), sp.ewm(span=20, adjust=False).mean(), sp.rolling(200).mean()
    st = np.where(sp > s200, np.where(e10 > e20, "UP", "PULLBACK"), np.where(e10 > e20, "BOUNCE", "DOWN"))
    st = pd.Series(st, index=sp.index).shift(1)   # known before the session
    ctx = {d.date(): s for d, s in st.items()}


def nw_t(x, lag=3):
    x = np.asarray(x, float); x = x[~np.isnan(x)]; n = len(x)
    if n < 5: return np.nan
    u = x - x.mean(); vv = u @ u / n
    for k in range(1, min(lag, n - 1) + 1):
        vv += 2 * (1 - k / (lag + 1)) * (u[k:] @ u[:-k]) / n
    return x.mean() / math.sqrt(vv / n) if vv > 0 else np.nan


def trade(i, side, stop, rr=2.0, cap=1.5):
    """Entry at close of bar i. Returns R. Exit at stop / target / 15:55 same day."""
    entry = C[i]
    risk = abs(entry - stop)
    risk = min(max(risk, 0.25 * ATR[i], 1.0), cap * ATR[i]) if cap else max(risk, 1.0)
    stp = entry - side * risk; tgt = entry + side * rr * risk
    d = DAY[i]
    for j in range(i + 1, min(i + 200, N)):
        if DAY[j] != d or not RTH[j]:
            return side * (C[j - 1] - entry) / risk
        if side > 0:
            if L[j] <= stp: return -1.0
            if H[j] >= tgt: return rr
        else:
            if H[j] >= stp: return -1.0
            if L[j] <= tgt: return rr
        if TMIN[j] >= 15 * 60 + 55:
            return side * (C[j] - entry) / risk
    return side * (C[min(i + 1, N - 1)] - entry) / risk


def fwd(i, side, bars):
    j = i + bars
    if j >= N or DAY[j] != DAY[i] or not RTH[j]:
        return np.nan
    return side * (C[j] - C[i])


def summarize(rows, label, key="R"):
    if not len(rows):
        return dict(test=label, n=0)
    d = pd.DataFrame(rows)
    x = d[key].values
    mid = days[len(days) // 2]
    h1 = d[d.day < mid][key].mean(); h2 = d[d.day >= mid][key].mean()
    t_ = nw_t(x)
    ok = len(d) >= 30 and abs(t_) >= 2 and np.sign(h1) == np.sign(h2) == np.sign(x.mean())
    return dict(test=label, n=len(d), avg=x.mean(), win=(x > 0).mean() * 100, t=t_, half1=h1, half2=h2, PASS=ok)


# ───────────────────────── Study 7: Trend Breaks ─────────────────────────
PL, PR, MAXA, MINGAP, BUF, RTB, RTT, RVMIN = 10, 5, 3, 5, 0.15, 20, 0.15, 1.5
res, sup = [], []          # active lines: (t1, y1, slope)
ph = [None, None]; pl = [None, None]
sig = []
upRt = dnRt = None         # (t1, y1, s, until, breakbar, strong)
for i in range(PL + PR, N):
    c = i - PR
    if H[c] > H[c - PL:c].max() and H[c] >= H[c + 1:i + 1].max():
        ph = [ph[1], (c, H[c])]
        if ph[0] and ph[1][1] < ph[0][1] and ph[1][0] - ph[0][0] >= MINGAP:
            res.append((ph[0][0], ph[0][1], (ph[1][1] - ph[0][1]) / (ph[1][0] - ph[0][0])))
            res = res[-MAXA:]
    if L[c] < L[c - PL:c].min() and L[c] <= L[c + 1:i + 1].min():
        pl = [pl[1], (c, L[c])]
        if pl[0] and pl[1][1] > pl[0][1] and pl[1][0] - pl[0][0] >= MINGAP:
            sup.append((pl[0][0], pl[0][1], (pl[1][1] - pl[0][1]) / (pl[1][0] - pl[0][0])))
            sup = sup[-MAXA:]
    buf = BUF * ATR[i]
    bu = bd = None
    for k in range(len(res) - 1, -1, -1):
        t1, y1, s = res[k]; lv = y1 + s * (i - t1)
        if C[i] > lv + buf:
            if bu is None: bu = (t1, y1, s, lv)
            res.pop(k)
    for k in range(len(sup) - 1, -1, -1):
        t1, y1, s = sup[k]; lv = y1 + s * (i - t1)
        if C[i] < lv - buf:
            if bd is None: bd = (t1, y1, s, lv)
            sup.pop(k)
    inR = RTH[i] and not np.isnan(VW[i])
    tradeable = RTH[i] and 9 * 60 + 35 <= TMIN[i] <= 15 * 60 + 30 and DAY[i] not in rollday
    volOk = np.isnan(RVOL[i]) or RVOL[i] >= RVMIN
    if bu:
        vwOk = (not inR) or C[i] > VW[i]
        strong = volOk and vwOk
        if tradeable:
            stop = min(L[i], bu[3]) - buf
            sig.append(dict(kind="break", side=1, strong=strong, volOk=volOk, vwOk=vwOk, i=i, day=DAY[i], tmin=TMIN[i], stop=stop))
        upRt = (bu[0], bu[1], bu[2], i + RTB, i, strong)
    if bd:
        vwOk = (not inR) or C[i] < VW[i]
        strong = volOk and vwOk
        if tradeable:
            stop = max(H[i], bd[3]) + buf
            sig.append(dict(kind="break", side=-1, strong=strong, volOk=volOk, vwOk=vwOk, i=i, day=DAY[i], tmin=TMIN[i], stop=stop))
        dnRt = (bd[0], bd[1], bd[2], i + RTB, i, strong)
    tol = RTT * ATR[i]
    if upRt and not bu:
        t1, y1, s, until, bb, stg = upRt; lv = y1 + s * (i - t1)
        if i > until: upRt = None
        elif C[i] < lv - buf:
            if tradeable: sig.append(dict(kind="failed", side=1, strong=stg, i=i, day=DAY[i], tmin=TMIN[i], stop=np.nan))
            upRt = None
        elif L[i] <= lv + tol and C[i] > lv:
            vwOk = (not inR) or C[i] > VW[i]
            if tradeable: sig.append(dict(kind="retest", side=1, strong=stg, vwOk=vwOk, i=i, day=DAY[i], tmin=TMIN[i], stop=min(L[i], lv - buf)))
            upRt = None
    if dnRt and not bd:
        t1, y1, s, until, bb, stg = dnRt; lv = y1 + s * (i - t1)
        if i > until: dnRt = None
        elif C[i] > lv + buf:
            if tradeable: sig.append(dict(kind="failed", side=-1, strong=stg, i=i, day=DAY[i], tmin=TMIN[i], stop=np.nan))
            dnRt = None
        elif H[i] >= lv - tol and C[i] < lv:
            vwOk = (not inR) or C[i] < VW[i]
            if tradeable: sig.append(dict(kind="retest", side=-1, strong=stg, vwOk=vwOk, i=i, day=DAY[i], tmin=TMIN[i], stop=max(H[i], lv + buf)))
            dnRt = None

S = pd.DataFrame(sig)
for col in ["R", "f6", "f12"]:
    S[col] = np.nan
for k, rw in S.iterrows():
    i, sd = int(rw.i), int(rw.side)
    if rw.kind != "failed":
        S.at[k, "R"] = trade(i, sd, rw.stop)
    # forward points in the ORIGINAL break direction (for failed: does price keep going against the break?)
    S.at[k, "f6"] = fwd(i, sd, 6); S.at[k, "f12"] = fwd(i, sd, 12)
S["ctx"] = [ctx.get(d, "") for d in S.day]

# random baseline: same number of RTH entries, random side, stop = 1 ATR
cand = np.where(RTH & (TMIN >= 9 * 60 + 35) & (TMIN <= 15 * 60 + 30))[0]
cand = np.array([i for i in cand if DAY[i] not in rollday])
base = []
for i in rng.choice(cand, 3000, replace=False):
    sd = 1 if rng.random() < 0.5 else -1
    base.append(dict(day=DAY[i], R=trade(i, sd, C[i] - sd * ATR[i])))
P("## Study 7: Trend Breaks (trade: entry at signal close, indicator stop capped 1.5 ATR, 2R target, flat by 15:55)")
rows = [summarize(base, "Baseline: random entry, 1 ATR stop, 2R")]
br = S[S.kind == "break"]; rt = S[S.kind == "retest"]
for lab, d in [("All breaks (no filters)", br), ("STRONG breaks (RVOL>=1.5 + VWAP side)", br[br.strong]), ("Weak breaks", br[~br.strong]),
               ("Breaks with volume only", br[br.volOk]), ("Breaks on right side of VWAP only", br[br.vwOk]),
               ("STRONG break UP", br[br.strong & (br.side > 0)]), ("STRONG break DOWN", br[br.strong & (br.side < 0)]),
               ("All retests", rt), ("Retests after a STRONG break", rt[rt.strong]), ("Retests after a weak break", rt[~rt.strong]),
               ("Retests on right side of VWAP (plan drawn)", rt[rt.vwOk.astype(bool)]), ("Retest long", rt[rt.side > 0]), ("Retest short", rt[rt.side < 0]),
               ("STRONG breaks 09:35-11:00", br[br.strong & (br.tmin < 660)]), ("STRONG breaks 11:00-14:00", br[br.strong & (br.tmin >= 660) & (br.tmin < 840)]),
               ("STRONG breaks 14:00-15:30", br[br.strong & (br.tmin >= 840)]),
               ("STRONG breaks WITH daily trend (long in UP, short in DOWN)", br[br.strong & (((br.side > 0) & (br.ctx == "UP")) | ((br.side < 0) & (br.ctx == "DOWN")))]),
               ("STRONG breaks AGAINST daily trend", br[br.strong & (((br.side > 0) & (br.ctx == "DOWN")) | ((br.side < 0) & (br.ctx == "UP")))])]:
    rows.append(summarize(d.to_dict("records"), lab))
P(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:.2f}"))
fl = S[S.kind == "failed"]
P("\nFailed breaks: ES points in the ORIGINAL break direction after the failure (negative = the trap kept going against the break)")
rows = []
for lab, d in [("All failed breaks", fl), ("Failed STRONG breaks", fl[fl.strong]), ("Failed weak breaks", fl[~fl.strong])]:
    a = summarize(d.dropna(subset=["f6"]).to_dict("records"), lab + " (30 min)", "f6")
    b = summarize(d.dropna(subset=["f12"]).to_dict("records"), lab + " (60 min)", "f12")
    rows += [a, b]
P(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:.2f}"))
P(f"Signals per session: breaks {len(br)/len(days):.1f} (strong {br.strong.sum()/len(days):.1f}), retests {len(rt)/len(days):.1f}, failed {len(fl)/len(days):.1f}")

# ───────────────────────── Study 8: Key Levels ─────────────────────────
P("\n## Study 8: Key Levels, first RTH touch per level per day")
lev_rows = []
dayidx = {d: np.where((DAY == d) & RTH)[0] for d in days}
prev = None
for n_, d in enumerate(days):
    ix = dayidx[d]
    if len(ix) < 70 or d in rollday:
        prev = d; continue
    levels = {}
    if prev is not None and prev not in rollday:
        pix = dayidx[prev]
        levels["PDH"] = H[pix].max(); levels["PDL"] = L[pix].min(); levels["PDC"] = C[pix[-1]]
        on = np.where((np.arange(N) > pix[-1]) & (np.arange(N) < ix[0]))[0]
        if len(on):
            levels["ONH"] = H[on].max(); levels["ONL"] = L[on].min()
    o6 = ix[:6]
    orh, orl = H[o6].max(), L[o6].min()
    lo_, hi_ = L[ix].min(), H[ix].max()
    rounds = [x for x in np.arange(math.floor(lo_ / 50) * 50, hi_ + 50, 50)]
    # random baseline levels inside the day's range
    rnd = list(rng.uniform(lo_, hi_, 6))
    lv_list = [(k, v_, 0) for k, v_ in levels.items()] + [("ORH", orh, 6), ("ORL", orl, 6)] + [("Round 50", x, 0) for x in rounds if x % 100 != 0] + [("Round 100", x, 0) for x in rounds if x % 100 == 0] + [("Random", x, 0) for x in rnd]
    # dynamic VWAP-based levels: touches of vwap / bands (first touch after 10:00)
    for name_, lvl, start in lv_list:
        for j in ix[max(start, 1):]:
            if TMIN[j] > 15 * 60 + 30: break
            pc = C[j - 1]
            if pc > lvl and L[j] <= lvl:        # test from above: support
                side = 1
            elif pc < lvl and H[j] >= lvl:      # test from below: resistance
                side = -1
            else:
                continue
            a = ATR[j]
            # broke through by 0.25 ATR on a close within 6 bars?
            brk = any((side > 0 and C[k] < lvl - 0.25 * a) or (side < 0 and C[k] > lvl + 0.25 * a) for k in range(j, min(j + 6, N)) if DAY[k] == d)
            rej = (side > 0 and C[j] > lvl) or (side < 0 and C[j] < lvl)
            lev_rows.append(dict(level=name_, day=d, side=side, rej=rej, brk=brk, f3=side * (C[min(j + 3, N - 1)] - lvl) if DAY[min(j + 3, N - 1)] == d else np.nan,
                                 f6=side * (C[min(j + 6, N - 1)] - lvl) if DAY[min(j + 6, N - 1)] == d else np.nan,
                                 f12=side * (C[min(j + 12, N - 1)] - lvl) if DAY[min(j + 12, N - 1)] == d else np.nan, atr=a, tmin=TMIN[j]))
            break
    # VWAP and bands: first touch after 10:00
    for name_, kk in [("VWAP", 0), ("VWAP +1sd", 1), ("VWAP -1sd", -1), ("VWAP +2sd", 2), ("VWAP -2sd", -2)]:
        for j in ix:
            if TMIN[j] < 600 or TMIN[j] > 15 * 60 + 30: continue
            lvl = VW[j - 1] + kk * es.vsd.values[j - 1]
            pc = C[j - 1]
            if pc > lvl and L[j] <= lvl: side = 1
            elif pc < lvl and H[j] >= lvl: side = -1
            else: continue
            a = ATR[j]
            brk = any((side > 0 and C[k] < lvl - 0.25 * a) or (side < 0 and C[k] > lvl + 0.25 * a) for k in range(j, min(j + 6, N)) if DAY[k] == d)
            rej = (side > 0 and C[j] > lvl) or (side < 0 and C[j] < lvl)
            lev_rows.append(dict(level=name_, day=d, side=side, rej=rej, brk=brk, f3=side * (C[min(j + 3, N - 1)] - lvl) if DAY[min(j + 3, N - 1)] == d else np.nan,
                                 f6=side * (C[min(j + 6, N - 1)] - lvl) if DAY[min(j + 6, N - 1)] == d else np.nan,
                                 f12=side * (C[min(j + 12, N - 1)] - lvl) if DAY[min(j + 12, N - 1)] == d else np.nan, atr=a, tmin=TMIN[j]))
            break
    prev = d
LV = pd.DataFrame(lev_rows)
baseL = LV[LV.level == "Random"]
rows = []
order = ["PDH", "PDL", "PDC", "ONH", "ONL", "ORH", "ORL", "VWAP", "VWAP +1sd", "VWAP -1sd", "VWAP +2sd", "VWAP -2sd", "Round 100", "Round 50", "Random"]
mid = days[len(days) // 2]
for name_ in order:
    d = LV[LV.level == name_]
    if not len(d): continue
    for lab, dd in [("all touches", d), ("touch + closed back (rejection bar)", d[d.rej])]:
        b = baseL if lab == "all touches" else baseL[baseL.rej]
        x = dd.f6.dropna(); bx = b.f6.dropna()
        diff = x.mean() - bx.mean()
        se = math.sqrt(x.var() / max(len(x), 1) + bx.var() / max(len(bx), 1)) if len(x) > 2 else np.nan
        h1 = dd[dd.day < mid].f6.mean() - b[b.day < mid].f6.mean(); h2 = dd[dd.day >= mid].f6.mean() - b[b.day >= mid].f6.mean()
        tt = diff / se if se and se > 0 else np.nan
        rows.append(dict(level=name_, set=lab, n=len(dd), held_pct=100 * (1 - dd.brk.mean()), base_held=100 * (1 - b.brk.mean()),
                         bounce15=dd.f3.mean(), bounce30=x.mean(), bounce60=dd.f12.mean(), base30=bx.mean(), edge30=diff, t=tt,
                         h1=h1, h2=h2, PASS=(len(dd) >= 30 and abs(tt) >= 2 and np.sign(h1) == np.sign(h2) == np.sign(diff)) if name_ != "Random" else False))
P("held_pct = did NOT close through the level by 0.25 ATR within 30 min. bounceN = ES points away from the level in the bounce direction after N min.")
P(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:.1f}"))
open(OUTF, "w").write("\n".join(OUT))
S.to_csv(os.path.join(os.path.dirname(OUTF), "trendbreak_signals.csv"), index=False)
LV.to_csv(os.path.join(os.path.dirname(OUTF), "level_touches.csv"), index=False)
