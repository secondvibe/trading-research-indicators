"""Study 11c — Does the post-earnings move HOLD? (not: does it keep going)

Question: after an earnings reaction, how often does price stay on the right side of a level for the next N
trading days?  That is what a short put spread below an up-move (or short call spread above a down-move) needs.
Same 14 stocks / 874 reports as Study 11.

Levels (up reaction; mirrored for down):
  PC    = pre-earnings close (the whole gap gets given back if this breaks)
  HALF  = halfway between PC and the reaction-day close (50% retrace)
  D1LOW = reaction-day low
"Breach" = any daily LOW below the level (a touch, the strict test for a short strike), and separately any
daily CLOSE below it.  Clock starts at the reaction-day close.
Baseline: the same stock on random non-earnings days, with the level placed the SAME % distance below that
day's close.  So the comparison asks: is a post-earnings level any stickier than a random level at the same
distance?  Difference tested with a two-proportion z-score.
"""
import os, math, random, numpy as np, pandas as pd, importlib.util, io, contextlib

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("s11", os.path.join(HERE, "study11.py"))
with contextlib.redirect_stdout(io.StringIO()):
    s11 = importlib.util.module_from_spec(spec); spec.loader.exec_module(s11)
E, DATA = s11.EV.dropna(subset=["im"]).copy(), s11.DATA
E["z"] = E.d1 / E.im
rng = random.Random(7)
OUT = []


def p(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)


# earnings windows to exclude from the baseline
EXCL = {s: set() for s in s11.SYMS}
for _, ev in s11.EV.iterrows():
    for k in range(ev.R - 3, ev.R + 50): EXCL[ev.sym].add(k)


def breached(d, i0, level, side, H, use_close):
    lo, hi, c = d.low.values, d.high.values, d.close.values
    for j in range(i0 + 1, i0 + H + 1):
        x = (c[j] if use_close else lo[j]) if side == 1 else (c[j] if use_close else hi[j])
        if (side == 1 and x < level) or (side == -1 and x > level): return True
    return False


def level_of(ev, which):
    side = 1 if ev.d1 > 0 else -1
    c1 = ev.PC * (1 + ev.d1 / 100)
    if which == "PC": return ev.PC
    if which == "HALF": return (ev.PC + c1) / 2
    return ev.loR if side == 1 else ev.hiR


ATRS = {}
for _s, _d in DATA.items():
    tr = np.maximum(_d.high - _d.low, np.maximum(abs(_d.high - _d.close.shift()), abs(_d.low - _d.close.shift())))
    ATRS[_s] = (tr.rolling(20).mean() / _d.close).shift(1).values      # % ATR known BEFORE the day


def test(sub, which, H, use_close, nbase=20, atr_match=False):
    ev_b, base_b = [], []
    for _, ev in sub.iterrows():
        d = DATA[ev.sym]; side = 1 if ev.d1 > 0 else -1
        if ev.R + H >= len(d): continue
        c1 = d.close.values[ev.R]; L = level_of(ev, which)
        dist = L / c1 - 1                               # signed distance from entry to level
        ev_b.append(breached(d, ev.R, L, side, H, use_close))
        n = len(d)
        for _ in range(nbase):
            for _try in range(50):
                i = rng.randrange(60, n - H - 1)
                if i not in EXCL[ev.sym]: break
            dd = dist
            if atr_match:
                a_e, a_b = ATRS[ev.sym][ev.R - 1], ATRS[ev.sym][i]
                if not (a_e > 0 and a_b > 0): continue
                dd = dist / a_e * a_b                      # same distance in ATR units, not in %
            base_b.append(breached(d, i, d.close.values[i] * (1 + dd), side, H, use_close))
    if not ev_b: return None
    pe, pb = 1 - np.mean(ev_b), 1 - np.mean(base_b)   # HOLD rates
    ne, nb = len(ev_b), len(base_b)
    pp = (pe * ne + pb * nb) / (ne + nb)
    se = math.sqrt(pp * (1 - pp) * (1 / ne + 1 / nb)) if 0 < pp < 1 else float("nan")
    z = (pe - pb) / se if se and se > 0 else float("nan")
    return ne, pe * 100, pb * 100, z


def row(name, sub, which, H, use_close, atr_match=False):
    r = test(sub, which, H, use_close, atr_match=atr_match)
    if r is None: p(f"  {name:<44} n=0"); return
    ne, pe, pb, z = r
    flag = "MORE sticky" if z >= 2 else ("LESS sticky" if z <= -2 else "same as random")
    p(f"  {name:<44} n={ne:<4} held {pe:5.1f}%   random {pb:5.1f}%   diff {pe-pb:+5.1f} pts  z={z:+.1f}  {flag}")


p("=" * 115)
p("STUDY 11c — after an earnings reaction, how often does price HOLD the level for the next N days?")
p("Up reactions must stay above the level; down reactions must stay below it.  'random' = same stock, random")
p("non-earnings day, level at the same % distance.  Breach = any intraday touch unless marked 'close'.")
p("=" * 115)

for side_nm, S in (("UP reactions (short put side)", E[E.d1 > 0]), ("DOWN reactions (short call side)", E[E.d1 < 0])):
    p(f"\n##### {side_nm}: n={len(S)}, median move {S.d1.median():+.1f}%")
    for which, lab in (("PC", "pre-earnings close (gap fully filled)"), ("HALF", "50% retrace of the day-1 move"), ("D1", "reaction-day low/high")):
        p(f" Level: {lab}")
        for H in (5, 10, 20, 30):
            row(f"{H:>2} days, touch", S, which, H, False)
        row("20 days, CLOSE beyond", S, which, 20, True)

p("\n##### By size of the move (pre-earnings close level, 20 days, touch)")
for nm, m in (("up 0-2%", (E.d1 > 0) & (E.d1 <= 2)), ("up 2-5%", (E.d1 > 2) & (E.d1 <= 5)), ("up 5-10%", (E.d1 > 5) & (E.d1 <= 10)),
              ("up >10%", E.d1 > 10), ("down 0-2%", (E.d1 < 0) & (E.d1 >= -2)), ("down 2-5%", (E.d1 < -2) & (E.d1 >= -5)),
              ("down 5-10%", (E.d1 < -5) & (E.d1 >= -10)), ("down >10%", E.d1 < -10)):
    row(nm, E[m], "PC", 20, False)

p("\n##### Gap-and-hold filter (closed in the strong half of the reaction day) — pre-earnings close, 20 days, touch")
row("up, closed in top half", E[(E.d1 > 0) & E.top], "PC", 20, False)
row("up, closed in bottom half (faded)", E[(E.d1 > 0) & E.bot], "PC", 20, False)
row("down, closed in bottom half", E[(E.d1 < 0) & E.bot], "PC", 20, False)
row("down, closed in top half (bounced)", E[(E.d1 < 0) & E.top], "PC", 20, False)

p("\n##### Robustness 1: random levels placed at the same distance in ATR units (pre-event volatility), not %")
for side_nm, S in (("up", E[E.d1 > 0]), ("down", E[E.d1 < 0])):
    for which in ("PC", "D1"):
        row(f"{side_nm}, level {which}, 20 days, touch, ATR-matched", S, which, 20, False, atr_match=True)
        row(f"{side_nm}, level {which}, 10 days, touch, ATR-matched", S, which, 10, False, atr_match=True)
p("\n##### Robustness 2: halves (level = pre-earnings close, 20 days, touch)")
for side_nm, S in (("up", E[E.d1 > 0]), ("down", E[E.d1 < 0])):
    S = S.sort_values("date"); h = len(S) // 2
    row(f"{side_nm}, first half (to {S.date.iloc[h].year})", S.iloc[:h], "PC", 20, False)
    row(f"{side_nm}, second half", S.iloc[h:], "PC", 20, False)
    for g, syms in (("Mag 7", s11.SYMS[:7]), ("other 7", s11.SYMS[7:])):
        row(f"{side_nm}, {g}", S[S.sym.isin(syms)], "PC", 20, False)

open(os.path.join(HERE, "study11c_results.txt"), "w").write("\n".join(OUT) + "\n")
