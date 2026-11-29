"""Study 10 — Earnings levels (Mag 7) and higher-timeframe levels / range position (Mag 7 + SPY, QQQ, IWM).

Data: TradingView daily bars (split-adjusted, regular session) 2007-01 .. 2026-11; earnings report dates
from Pine request.earnings (earnings.actual).  All returns are close-to-close %, excess over the symbol's
own unconditional mean return for the same horizon (so a stock that drifts up does not look like an edge).

Pass rule (same as every earlier study): n >= 30, |t| >= 2, and both chronological halves the same sign.
For level touches the tested number is (real level reaction) - (random level reaction).
"""
import os, sys, math, random
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
MAG7 = ["AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA"]
IDX = ["SPY", "QQQ", "IWM"]
ALL = MAG7 + IDX
rng = random.Random(10)
OUT = []
TESTS = []


def p(*a):
    s = " ".join(str(x) for x in a)
    OUT.append(s); print(s)


def load(sym):
    d = pd.read_csv(os.path.join(HERE, "data", sym + ".csv"), parse_dates=["date"])
    return d.reset_index(drop=True)


def tstat(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    if len(x) < 3: return float("nan")
    sd = x.std(ddof=1)
    return x.mean() / (sd / math.sqrt(len(x))) if sd > 0 else float("nan")


def summarize(name, vals, dates, unit="%"):
    """vals: per-event numbers; dates: per-event timestamps (for halves)."""
    v = np.asarray(vals, float); dt = np.asarray(dates)
    ok = ~np.isnan(v); v, dt = v[ok], dt[ok]
    n = len(v)
    if n == 0:
        p(f"  {name:<46} n=0"); return None
    order = np.argsort(dt); v, dt = v[order], dt[order]
    h1, h2 = v[: n // 2], v[n // 2:]
    t = tstat(v)
    m1, m2 = (h1.mean() if len(h1) else float("nan")), (h2.mean() if len(h2) else float("nan"))
    passed = n >= 30 and abs(t) >= 2 and np.sign(m1) == np.sign(m2) and np.sign(m1) == np.sign(v.mean())
    p(f"  {name:<46} n={n:<5} mean={v.mean():+.2f}{unit}  t={t:+.1f}  halves {m1:+.2f} / {m2:+.2f}  {'PASS' if passed else '-'}")
    TESTS.append((name, n, t, passed))
    return dict(name=name, n=n, mean=v.mean(), t=t, h1=m1, h2=m2, passed=passed)


# ---------------------------------------------------------------- per-symbol prep
DATA = {s: load(s) for s in ALL}
MU = {}
for s, d in DATA.items():
    c = d["close"].values
    MU[s] = {h: np.nanmean(c[h:] / c[:-h] - 1) * 100 for h in (1, 5, 10, 20)}


def fwd(c, i, h):
    return (c[i + h] / c[i] - 1) * 100 if i + h < len(c) else float("nan")


def first_touch(d, level, start, end):
    """First bar in [start, end) whose range contains level. Returns (bar, side) where side=+1 if the
    prior close was above (level acts as support), -1 if below (resistance)."""
    hi, lo, c = d["high"].values, d["low"].values, d["close"].values
    for j in range(start, min(end, len(d))):
        if lo[j] <= level <= hi[j]:
            side = 1 if c[j - 1] > level else -1
            return j, side
    return None, 0


def bounce(d, level, j, side, h):
    """Signed % move from the level h bars after the touch bar: + means price moved away from the level
    back to the side it came from (the level held); - means it went through."""
    c = d["close"].values
    if j + h >= len(c): return float("nan")
    return side * (c[j + h] / level - 1) * 100


# ================================================================= PART 1 — EARNINGS (MAG 7)
p("=" * 100)
p("STUDY 10 — PART 1: earnings levels on the Mag 7 (daily bars, 2007-2026; META from 2012, TSLA from 2010)")
p("Reaction day R = report bar or next bar, whichever has the larger open gap (handles before-open vs after-close).")
p("EH/EL = high/low of R.  PC = close before R.  Returns are excess over the stock's own average drift.")
p("=" * 100)

ev = []
for s in MAG7:
    d = DATA[s]
    dates = d["date"].values.astype("datetime64[D]")
    o, h, l, c = (d[k].values for k in ("open", "high", "low", "close"))
    raw = [int(x) for x in open(os.path.join(HERE, "earn", s + ".txt")).read().split(",")]
    for ts in raw:
        day = np.datetime64(pd.Timestamp(ts, unit="s").date(), "D")
        r0 = int(np.searchsorted(dates, day))
        if r0 < 25 or r0 + 2 >= len(d): continue
        g0 = abs(o[r0] / c[r0 - 1] - 1); g1 = abs(o[r0 + 1] / c[r0] - 1)
        R = r0 if g0 >= g1 else r0 + 1
        PC = c[R - 1]
        gap = (o[R] / PC - 1) * 100
        move = (c[R] / PC - 1) * 100
        atr = np.mean(h[R - 20:R] - l[R - 20:R]) / PC * 100
        ev.append(dict(sym=s, R=R, date=dates[R], PC=PC, EH=h[R], EL=l[R], gap=gap, move=move, atr=atr))
EV = pd.DataFrame(ev)
p(f"\nEvents: {len(EV)}  ({', '.join(f'{s} {sum(EV.sym == s)}' for s in MAG7)})")
p(f"Median |gap| {EV.gap.abs().median():.1f}%, median |reaction-day move| {EV.move.abs().median():.1f}%")

# ---- 1a. Post-earnings drift (PEAD) in the reaction-day direction
p("\n1a. Drift after the reaction day, signed by the reaction-day direction (+ = continues, - = reverses)")
for hz in (5, 10, 20):
    vals = []
    for _, e in EV.iterrows():
        cc = DATA[e.sym]["close"].values
        sg = np.sign(e.move)
        vals.append(sg * (fwd(cc, e.R, hz) - MU[e.sym][hz]))
    summarize(f"drift {hz}d after R (all)", vals, EV.date.values)
big = EV[EV.move.abs() >= EV.move.abs().median()]
for hz in (5, 20):
    vals = []
    for _, e in big.iterrows():
        cc = DATA[e.sym]["close"].values
        vals.append(np.sign(e.move) * (fwd(cc, e.R, hz) - MU[e.sym][hz]))
    summarize(f"drift {hz}d, bigger-than-median moves only", vals, big.date.values)
for direction, sub in (("up", EV[EV.move > 0]), ("down", EV[EV.move < 0])):
    vals = []
    for _, e in sub.iterrows():
        cc = DATA[e.sym]["close"].values
        vals.append(np.sign(e.move) * (fwd(cc, e.R, 20) - MU[e.sym][20]))
    summarize(f"drift 20d, reaction {direction} only", vals, sub.date.values)

# ---- 1b. First close beyond the reaction-day high / low (within 60 days)
p("\n1b. First daily close above EH (or below EL) within 60 bars; forward return in the break direction")
rows = {("EH", 5): [], ("EH", 20): [], ("EL", 5): [], ("EL", 20): []}
rdates = {k: [] for k in rows}
agree = []
for _, e in EV.iterrows():
    d = DATA[e.sym]; cc = d["close"].values
    for j in range(e.R + 1, min(e.R + 61, len(d))):
        if cc[j] > e.EH or cc[j] < e.EL:
            lvl = "EH" if cc[j] > e.EH else "EL"; sg = 1 if lvl == "EH" else -1
            agree.append(sg == np.sign(e.move))
            for hz in (5, 20):
                rows[(lvl, hz)].append(sg * (fwd(cc, j, hz) - MU[e.sym][hz])); rdates[(lvl, hz)].append(e.date)
            break
for k in rows:
    summarize(f"close beyond {k[0]} -> {k[1]}d in break direction", rows[k], rdates[k])
p(f"  first break was in the reaction-day direction {100*np.mean(agree):.0f}% of the time (n={len(agree)})")

# ---- 1c. First touch of EH / EL / PC vs random levels (does the level hold?)
p("\n1c. First touch of the level after R (within 60 bars): 5-bar move away from it (+ = held) vs random levels")
p("    Random levels: same distance from the R close as the real level, mirrored above/below; 10 per real level.")
for lvl in ("EH", "EL", "PC"):
    real, rnd, dts = [], [], []
    for _, e in EV.iterrows():
        d = DATA[e.sym]; cc = d["close"].values
        L = getattr(e, lvl)
        j, side = first_touch(d, L, e.R + 1, e.R + 61)
        if j is None: continue
        r = bounce(d, L, j, side, 5)
        dist = L / cc[e.R] - 1
        rr = []
        for _k in range(10):
            Lr = cc[e.R] * (1 + dist * rng.uniform(0.5, 1.5) * rng.choice((-1, 1)))
            jr, sr = first_touch(d, Lr, e.R + 1, e.R + 61)
            if jr is not None: rr.append(bounce(d, Lr, jr, sr, 5))
        rr=[x for x in rr if not np.isnan(x)]
        if np.isnan(r) or not rr: continue
        real.append(r); rnd.append(np.mean(rr)); dts.append(e.date)
    real, rnd = np.array(real), np.array(rnd)
    p(f"  {lvl}: touched {len(real)} times; real {real.mean():+.2f}%  random {rnd.mean():+.2f}%")
    summarize(f"{lvl} touch: real minus random", real - rnd, dts)

# ---- 1d. Gap fill
p("\n1d. Gap fill: price trades back to the pre-earnings close (PC) within N bars (descriptive)")
for lo_, hi_ in ((1, 3), (3, 6), (6, 100)):
    sub = EV[(EV.gap.abs() >= lo_) & (EV.gap.abs() < hi_)]
    fills = {1: 0, 5: 0, 20: 0}
    for _, e in sub.iterrows():
        d = DATA[e.sym]; hh, ll = d["high"].values, d["low"].values
        for N in fills:
            seg = range(e.R, min(e.R + N, len(d)))
            hit = any(ll[j] <= e.PC for j in seg) if e.gap > 0 else any(hh[j] >= e.PC for j in seg)
            fills[N] += hit
    if len(sub):
        p(f"  |gap| {lo_}-{hi_ if hi_ < 100 else '+'}%: n={len(sub):<4} filled same day {100*fills[1]/len(sub):.0f}%, "
          f"within 5 bars {100*fills[5]/len(sub):.0f}%, within 20 bars {100*fills[20]/len(sub):.0f}%")

# ================================================================= PART 2 — HTF LEVELS (all 10)
p("\n" + "=" * 100)
p("STUDY 10 — PART 2: prior week / month / quarter high & low, first touch in the following period")
p("Touch reaction = 5-bar move away from the level (+ = held); tested against random levels at the same")
p("distance from the period's open. Pooled across symbols; also per group (Mag 7 vs indexes).")
p("=" * 100)


def period_keys(d, kind):
    dt = d["date"]
    if kind == "W": return (dt.dt.isocalendar().year.astype(int) * 100 + dt.dt.isocalendar().week.astype(int)).values
    if kind == "M": return (dt.dt.year * 100 + dt.dt.month).values
    return (dt.dt.year * 10 + (dt.dt.month - 1) // 3).values


HTF = {}
for kind, label in (("W", "prior week"), ("M", "prior month"), ("Q", "prior quarter")):
    for which in ("H", "L"):
        HTF[(kind, which)] = dict(label=f"{label} {'high' if which == 'H' else 'low'}", real=[], rnd=[], dts=[], grp=[],
                                   brk5=[], brk_dts=[])
for s in ALL:
    d = DATA[s]; hi, lo, c, op = (d[k].values for k in ("high", "low", "close", "open"))
    for kind in ("W", "M", "Q"):
        keys = period_keys(d, kind)
        starts = np.r_[0, np.nonzero(np.diff(keys))[0] + 1]
        ends = np.r_[starts[1:], len(d)]
        for pi in range(1, len(starts)):
            ps, pe = starts[pi - 1], ends[pi - 1]
            cs, ce = starts[pi], ends[pi]
            if cs < 2: continue
            PH, PL = hi[ps:pe].max(), lo[ps:pe].min()
            for which, L in (("H", PH), ("L", PL)):
                j, side = first_touch(d, L, cs, ce)
                if j is None: continue
                r = bounce(d, L, j, side, 5)
                dist = abs(L / op[cs] - 1)
                rr = []
                for _k in range(5):
                    Lr = op[cs] * (1 + dist * rng.uniform(0.5, 1.5) * rng.choice((-1, 1)))
                    jr, sr = first_touch(d, Lr, cs, ce)
                    if jr is not None: rr.append(bounce(d, Lr, jr, sr, 5))
                rr = [x for x in rr if not np.isnan(x)]
                if np.isnan(r) or not rr: continue
                H = HTF[(kind, which)]
                H["real"].append(r); H["rnd"].append(np.mean(rr)); H["dts"].append(d["date"].values[j])
                H["grp"].append("idx" if s in IDX else "mag7")
                # close beyond the level after the touch: does the break follow through?
                for jj in range(j, ce):
                    beyond = (c[jj] > L) if which == "H" else (c[jj] < L)
                    if beyond and (side == -1 if which == "H" else side == 1):
                        sg = 1 if which == "H" else -1
                        H["brk5"].append(sg * (fwd(c, jj, 5) - MU[s][5])); H["brk_dts"].append(d["date"].values[jj])
                        break

for k, H in HTF.items():
    real, rnd = np.array(H["real"]), np.array(H["rnd"])
    grp = np.array(H["grp"]); dts = np.array(H["dts"])
    p(f"\n  {H['label']}: touched {len(real)}; real {real.mean():+.2f}%  random {rnd.mean():+.2f}%")
    summarize(f"{H['label']}: real-random, all", real - rnd, dts)
    for g in ("mag7", "idx"):
        m = grp == g
        summarize(f"{H['label']}: real-random, {g}", (real - rnd)[m], dts[m])
    summarize(f"{H['label']}: close through it -> 5d follow-through", H["brk5"], H["brk_dts"])

# ================================================================= PART 3 — RANGE POSITION
p("\n" + "=" * 100)
p("STUDY 10 — PART 3: where price sits in its range vs the next 5 / 20 days (excess over own drift)")
p("Non-overlapping samples (every 5th / 20th bar) so t-stats are not inflated.  Buckets are % of range.")
p("=" * 100)
BUCKETS = [(-1e9, 0, "below the low"), (0, 20, "0-20%"), (20, 40, "20-40%"), (40, 60, "40-60%"),
           (60, 80, "60-80%"), (80, 100, "80-100%"), (100, 1e9, "above the high")]


def range_pos(d, kind):
    hi, lo, c = d["high"].values, d["low"].values, d["close"].values
    if kind == "20D":
        H = pd.Series(hi).shift(1).rolling(20).max().values
        L = pd.Series(lo).shift(1).rolling(20).min().values
    else:
        keys = period_keys(d, kind)
        H = np.full(len(d), np.nan); L = np.full(len(d), np.nan)
        starts = np.r_[0, np.nonzero(np.diff(keys))[0] + 1]; ends = np.r_[starts[1:], len(d)]
        for pi in range(1, len(starts)):
            H[starts[pi]:ends[pi]] = hi[starts[pi - 1]:ends[pi - 1]].max()
            L[starts[pi]:ends[pi]] = lo[starts[pi - 1]:ends[pi - 1]].min()
    return (c - L) / (H - L) * 100


for kind, label in (("20D", "20-day range"), ("M", "prior-month range")):
    for hz in (5, 20):
        p(f"\n  {label}, next {hz} days:")
        for g, syms in (("Mag 7", MAG7), ("indexes", IDX)):
            p(f"   [{g}]")
            for b0, b1, bl in BUCKETS:
                vals, dts = [], []
                for s in syms:
                    d = DATA[s]; c = d["close"].values
                    pos = range_pos(d, kind)
                    for i in range(25, len(d) - hz, hz):
                        if b0 <= pos[i] < b1:
                            vals.append(fwd(c, i, hz) - MU[s][hz]); dts.append(d["date"].values[i])
                summarize(f"{bl}", vals, dts)

p("\n" + "=" * 100)
npass = sum(1 for x in TESTS if x[3]); strict = [x for x in TESTS if x[3] and abs(x[2]) >= 3]
p(f"MULTIPLE TESTING: {len(TESTS)} tests run, {npass} pass the usual rule; about {0.05*len(TESTS):.0f} would pass by chance.")
p("Results that also clear |t| >= 3 (much less likely to be luck):")
for x in strict: p(f"  {x[0]:<56} n={x[1]:<5} t={x[2]:+.1f}")
open(os.path.join(HERE, "study10_results.txt"), "w").write("\n".join(OUT) + "\n")
