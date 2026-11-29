"""Study 11b — PEAD using only the price reaction (no EPS beat/miss), same 14 stocks / 874 reports as Study 11.

Signal = the reaction-day move (R = first trading day that reacts to the report), measured in units of the
stock's own "implied move" proxy (average |reaction| of its prior 8 reports).  Direction of the trade = the
direction of the reaction (continuation).  Entry at the reaction-day close (day 1) or the next close (day 2).
Exits tested: fixed time (5 / 10 / 20 / 45 trading days, no stop), and 20 days with a stop on a close back
beyond the reaction-day high (short) / low (long).
Returns: % in the trade direction minus the stock's own average drift over the same days.
Pass rule: n >= 30, |t| >= 2, both halves same sign.  Many cells are tested, so only |t| >= 3 counts as solid.
"""
import os, math, numpy as np, pandas as pd
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("s11", os.path.join(HERE, "study11.py"))
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    s11 = importlib.util.module_from_spec(spec); spec.loader.exec_module(s11)
E, DATA = s11.EV.dropna(subset=["im"]).copy(), s11.DATA
E["z"] = E.d1 / E.im
OUT, TESTS = [], []


def p(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)


def summ(name, df):
    if len(df) < 3:
        p(f"  {name:<46} n={len(df)}"); return
    df = df.sort_values("date"); v = df.ret.values; n = len(v)
    t = v.mean() / (v.std(ddof=1) / math.sqrt(n)) if v.std(ddof=1) > 0 else float("nan")
    m1, m2 = v[: n // 2].mean(), v[n // 2:].mean()
    ok = n >= 30 and abs(t) >= 2 and np.sign(m1) == np.sign(m2) == np.sign(v.mean())
    TESTS.append((name, n, t, ok, v.mean()))
    p(f"  {name:<46} n={n:<4} mean={v.mean():+.2f}%  t={t:+.1f}  win {100*(v>0).mean():.0f}%  halves {m1:+.2f}/{m2:+.2f}  {'PASS' if ok else '-'}")


def trades(sub, start, hold, stop=False):
    out = []
    for _, ev in sub.iterrows():
        d = DATA[ev.sym]; c = d.close.values
        side = 1 if ev.d1 > 0 else -1
        i0 = ev.R + start
        if i0 + hold >= len(c): continue
        j_exit = i0 + hold
        if stop:
            lvl = ev.loR if side == 1 else ev.hiR
            for j in range(i0 + 1, i0 + hold + 1):
                if (side == 1 and c[j] < lvl) or (side == -1 and c[j] > lvl):
                    j_exit = j; break
        ret = side * ((c[j_exit] / c[i0] - 1) * 100 - ev.mu * (j_exit - i0))
        out.append(dict(date=ev.date, ret=ret, sym=ev.sym))
    return pd.DataFrame(out)


p("=" * 110)
p("STUDY 11b — PEAD on the price reaction only (no EPS), 14 large caps, 874 reports")
p("Trade in the direction of the reaction day; z = reaction-day move / the stock's usual earnings move.")
p("=" * 110)

BUCKETS = [("big down   (z <= -1)", E.z <= -1), ("mod down   (-1 < z <= -0.5)", (E.z > -1) & (E.z <= -0.5)),
           ("small down (-0.5 < z < 0)", (E.z > -0.5) & (E.z < 0)), ("small up   (0 < z < 0.5)", (E.z > 0) & (E.z < 0.5)),
           ("mod up     (0.5 <= z < 1)", (E.z >= 0.5) & (E.z < 1)), ("big up     (z >= 1)", E.z >= 1)]

for start, lab in ((0, "ENTRY AT REACTION-DAY CLOSE (day 1)"), (1, "ENTRY AT NEXT CLOSE (day 2)")):
    p(f"\n--- {lab}: continuation return, no stop ---")
    for hold in (5, 10, 20, 45):
        p(f" hold {hold} trading days")
        for nm, m in BUCKETS:
            summ(nm, trades(E[m], start, hold))

p("\n--- SAME TEST WITH THE REACTION IN PLAIN % (entry at reaction-day close, no stop) ---")
p(f"  Share of reports: up {100*(E.d1>0).mean():.0f}%, down {100*(E.d1<0).mean():.0f}%; median up move {E.d1[E.d1>0].median():+.1f}%, median down move {E.d1[E.d1<0].median():+.1f}%")
PB = [(-1e9, -10), (-10, -5), (-5, -2), (-2, 0), (0, 2), (2, 5), (5, 10), (10, 1e9)]
for hold in (5, 20, 45):
    p(f" hold {hold} trading days")
    for lo, hi in PB:
        m = (E.d1 > lo) & (E.d1 <= hi) if lo < 0 else (E.d1 > lo) & (E.d1 <= hi)
        nm = (f"down more than {abs(hi):g}%" if lo == -1e9 else f"up more than {lo:g}%" if hi == 1e9 else f"{lo:+g}% to {hi:+g}%")
        summ(f"reaction {nm}", trades(E[m], 0, hold))

p("\n--- reaction-day close location (big moves only, entry day 1, hold 20, no stop) ---")
summ("big down, closed in bottom half of the day", trades(E[(E.z <= -1) & E.bot], 0, 20))
summ("big down, closed in top half (bounced intraday)", trades(E[(E.z <= -1) & E.top], 0, 20))
summ("big up, closed in top half", trades(E[(E.z >= 1) & E.top], 0, 20))
summ("big up, closed in bottom half (faded intraday)", trades(E[(E.z >= 1) & E.bot], 0, 20))

p("\n--- does the card's stop help? (entry day 1, 20 days) ---")
for nm, m in (("big down", E.z <= -1), ("mod down", (E.z > -1) & (E.z <= -0.5)), ("big up", E.z >= 1)):
    summ(f"{nm}: no stop", trades(E[m], 0, 20))
    summ(f"{nm}: stop on close back beyond the day-1 extreme", trades(E[m], 0, 20, stop=True))

p("\n--- robustness for the strongest cell (big down, day 1, 20 days) ---")
bd = trades(E[E.z <= -1], 0, 20)
if len(bd):
    for g, syms in (("Mag 7", s11.SYMS[:7]), ("other 7", s11.SYMS[7:])):
        summ(f"big down, {g}", bd[bd.sym.isin(syms)])
    yrs = bd.date.dt.year
    summ("big down, excluding 2008 / 2020 / 2022", bd[~yrs.isin([2008, 2020, 2022])])
    p("  per symbol mean %: " + ", ".join(f"{s} {g.ret.mean():+.1f} (n{len(g)})" for s, g in bd.groupby("sym")))

p("\n" + "=" * 110)
npass = sum(1 for x in TESTS if x[3])
p(f"MULTIPLE TESTING: {len(TESTS)} cells, {npass} pass the usual rule (about {0.05*len(TESTS):.0f} expected by chance). |t| >= 3:")
for x in TESTS:
    if x[3] and abs(x[2]) >= 3: p(f"  {x[0]:<52} n={x[1]:<4} mean={x[4]:+.2f}%  t={x[2]:+.1f}")
open(os.path.join(HERE, "study11b_results.txt"), "w").write("\n".join(OUT) + "\n")
