"""Study 11 — PEAD cards 2.4 (long, beat + gap-and-hold up) and 2.6 (short, miss + gap-and-hold down).

Universe: Mag 7 + AVGO, CAT, CSCO, F, HD, INTC, JPM (randomly drawn from a high-volume large-cap list;
the draw also picked others, but the TradingView daily quota ran out before their data could be fetched).
Daily bars (TradingView, split-adjusted). EPS actual vs estimate from Pine request.earnings.
The Mag 7 run from 2007; the other seven from mid-2012.

What is tested (price-only version of the cards):
  Reaction day R = report bar or the next bar, whichever has the larger open gap.  PC = close before R.
  Day-1 move = close[R] / PC - 1.  "Implied move" proxy = average |day-1 move| of the stock's previous
  8 reports (needs 4).  No options data, so the real implied move, IV crush, guidance and short interest
  are NOT tested.
  2.4 long : EPS beat, day-1 move >= +k x IM, R closes in top half of its range;
             day 2 (R+1): low stays above PC (no full gap fill) and close above R's midpoint -> enter at day-2 close.
  2.6 short: mirror image (EPS miss, <= -k x IM, bottom half, day-2 high below PC, close below the midpoint).
  Exit: stop on a close beyond R's low (long) / high (short); time exit 45 calendar days after R.
        Variant "+TP": also take profit if price reaches entry +/- 1 x day-1 move (the card's measured move).
Returns are % in the trade direction, minus the stock's own average drift over the same days.
Pass rule: n >= 30, |t| >= 2, both chronological halves the same sign.
"""
import os, math, numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SYMS = ["AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA", "AVGO", "CAT", "CSCO", "F", "HD", "INTC", "JPM"]
OUT = []


def p(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)


def tstat(x):
    x = np.asarray(x, float)
    if len(x) < 3 or x.std(ddof=1) == 0: return float("nan")
    return x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))


def summ(name, df, col="ret"):
    if len(df) == 0:
        p(f"  {name:<52} n=0"); return
    df = df.sort_values("date"); v = df[col].values; n = len(v)
    h1, h2 = v[: n // 2], v[n // 2:]
    t = tstat(v)
    m1 = h1.mean() if len(h1) else float("nan"); m2 = h2.mean() if len(h2) else float("nan")
    ok = n >= 30 and abs(t) >= 2 and np.sign(m1) == np.sign(m2) == np.sign(v.mean())
    win = (v > 0).mean() * 100
    extra = f"  avg R {df['R'].mean():+.2f}" if "R" in df and col == "ret" else ""
    p(f"  {name:<52} n={n:<4} mean={v.mean():+.2f}%  t={t:+.1f}  win {win:.0f}%  halves {m1:+.2f}/{m2:+.2f}{extra}  {'PASS' if ok else '-'}")


# ------------------------------------------------------------------ events
rows = []
for s in SYMS:
    d = pd.read_csv(os.path.join(HERE, "data", s + ".csv"), parse_dates=["date"])
    e = pd.read_csv(os.path.join(HERE, "data", s + "_eps.csv"), parse_dates=["date"])
    e = e[e.date != "2012-05-18"]                       # first bar of the META-based run: carried-over value, not a report
    dates = d.date.values.astype("datetime64[D]")
    o, h, l, c = (d[k].values for k in ("open", "high", "low", "close"))
    vol = d["volume"].values
    mu = np.nanmean(c[1:] / c[:-1] - 1) * 100            # average daily % drift
    past = []
    for _, ev in e.iterrows():
        r0 = int(np.searchsorted(dates, np.datetime64(ev.date.date(), "D")))
        if r0 < 2 or r0 + 2 >= len(d): continue
        # v3 (indicator v2.4): confirm the stamp; move to a neighbour only if it has the biggest open gap AND >= the stamp's volume
        if r0 < 3 or r0 + 1 >= len(d): continue
        gg = {k: abs(o[r0 + k] / c[r0 + k - 1] - 1) for k in (-1, 0, 1)}
        kk = -1 if (gg[-1] > gg[0] and gg[-1] >= gg[1]) else (1 if (gg[1] > gg[0] and gg[1] > gg[-1]) else 0)
        if kk != 0 and not (vol[r0 + kk] >= vol[r0] and vol[r0] > 0): kk = 0
        R = r0 + kk
        if R + 2 >= len(d): continue
        PC = c[R - 1]; d1 = (c[R] / PC - 1) * 100
        im = np.mean(past[-8:]) if len(past) >= 4 else np.nan
        past.append(abs(d1))
        mid = (h[R] + l[R]) / 2
        end_day = dates[R] + np.timedelta64(45, "D")
        rows.append(dict(sym=s, date=pd.Timestamp(dates[R]), R=R, PC=PC, d1=d1, im=im,
                         beat=ev.eps_actual > ev.eps_estimate, miss=ev.eps_actual < ev.eps_estimate,
                         surp=(ev.eps_actual - ev.eps_estimate) / abs(ev.eps_estimate) * 100 if ev.eps_estimate else np.nan,
                         top=c[R] >= mid, bot=c[R] <= mid, mid=mid, hiR=h[R], loR=l[R],
                         d2_hold_up=(l[R + 1] > PC) and (c[R + 1] > mid),
                         d2_hold_dn=(h[R + 1] < PC) and (c[R + 1] < mid),
                         end_day=end_day, mu=mu))
EV = pd.DataFrame(rows)
DATA = {s: pd.read_csv(os.path.join(HERE, "data", s + ".csv"), parse_dates=["date"]) for s in SYMS}


def trade(ev, side, tp=False):
    """Enter at day-2 close; side +1 long / -1 short. Returns (ret %, R-multiple, bars held) drift-adjusted."""
    d = DATA[ev.sym]; dates = d.date.values.astype("datetime64[D]")
    h, l, c = d.high.values, d.low.values, d.close.values
    i0 = ev.R + 1; entry = c[i0]
    stop = ev.loR if side == 1 else ev.hiR
    risk = abs(entry - stop)
    tgt = entry + side * abs(c[ev.R] - ev.PC)
    exitp, j = None, i0
    for j in range(i0 + 1, len(d)):
        if tp and ((side == 1 and h[j] >= tgt) or (side == -1 and l[j] <= tgt)):
            exitp = tgt; break
        if (side == 1 and c[j] < stop) or (side == -1 and c[j] > stop):
            exitp = c[j]; break
        if dates[j] >= ev.end_day:
            exitp = c[j]; break
    if exitp is None: return np.nan, np.nan, 0          # still open at the end of the data
    raw = side * (exitp / entry - 1) * 100
    ret = raw - side * ev.mu * (j - i0)
    return ret, (side * (exitp - entry) / risk if risk > 0 else np.nan), j - i0


def run(sub, side, tp=False):
    out = []
    for _, ev in sub.iterrows():
        r, rm, bars = trade(ev, side, tp)
        if not np.isnan(r): out.append(dict(date=ev.date, ret=r, R=rm, bars=bars, sym=ev.sym))
    return pd.DataFrame(out)


E = EV.dropna(subset=["im"])
p("=" * 110)
p("STUDY 11 — PEAD cards 2.4 (long) and 2.6 (short), price-only version, 14 large caps, daily bars")
p(f"Events with an implied-move proxy: {len(E)}  (Mag 7 {E.sym.isin(SYMS[:7]).sum()}, others {(~E.sym.isin(SYMS[:7])).sum()})."
  f"  Beats {E.beat.mean()*100:.0f}%, misses {E.miss.mean()*100:.0f}%.")
p("Returns: % in the trade direction minus the stock's own drift; R = move / distance to the card's stop.")
p("=" * 110)

for k in (1.0, 0.5):
    p(f"\n--- day-1 move threshold: {k:g} x implied-move proxy ---")
    L = E[(E.d1 >= k * E.im) & E.top]
    S = E[(E.d1 <= -k * E.im) & E.bot]
    p(" Card 2.4 LONG")
    summ("gap-and-hold up only (no EPS filter, no day-2 rule)", run(L, 1))
    summ("+ EPS beat", run(L[L.beat], 1))
    summ("+ EPS beat + day-2 hold (full card trigger)", run(L[L.beat & L.d2_hold_up], 1))
    summ("full card trigger, with +1x day-1 target", run(L[L.beat & L.d2_hold_up], 1, tp=True))
    p(" Card 2.6 SHORT")
    summ("gap-and-hold down only (no EPS filter, no day-2 rule)", run(S, -1))
    summ("+ EPS miss", run(S[S.miss], -1))
    summ("+ EPS miss + day-2 hold (full card trigger)", run(S[S.miss & S.d2_hold_dn], -1))
    summ("full card trigger, with +1x day-1 target", run(S[S.miss & S.d2_hold_dn], -1, tp=True))
    summ("day-2 hold down, ANY EPS (miss not required)", run(S[S.d2_hold_dn], -1))

# Controls: every report, entered day 2 in the direction of the day-1 move, no filters
p("\n--- controls ---")
up = E[E.d1 > 0]; dn = E[E.d1 < 0]
summ("ALL up reactions, long from day 2 (no filters)", run(up, 1))
summ("ALL down reactions, short from day 2 (no filters)", run(dn, -1))
p("\n--- by group (full card trigger, 1x) ---")
for g, syms in (("Mag 7", SYMS[:7]), ("other 7", SYMS[7:])):
    G = E[E.sym.isin(syms)]
    summ(f"2.4 long, {g}", run(G[(G.d1 >= G.im) & G.top & G.beat & G.d2_hold_up], 1))
    summ(f"2.6 short, {g}", run(G[(G.d1 <= -G.im) & G.bot & G.miss & G.d2_hold_dn], -1))

p("\n--- diagnostic: plain drift with NO stop (signed in the reaction direction, drift-adjusted) ---")
for nm, sub, side in (("down reactions", E[E.d1 < 0], -1), ("up reactions", E[E.d1 > 0], 1),
                      ("2.6 trigger", E[(E.d1 <= -E.im) & E.bot & E.miss & E.d2_hold_dn], -1),
                      ("2.4 trigger", E[(E.d1 >= E.im) & E.top & E.beat & E.d2_hold_up], 1)):
    for start, lab in ((0, "from day-1 close"), (1, "from day-2 close")):
        rr = []
        for _, ev in sub.iterrows():
            cc = DATA[ev.sym].close.values; i = ev.R + start
            if i + 20 < len(cc): rr.append(dict(date=ev.date, ret=side * ((cc[i + 20] / cc[i] - 1) * 100 - ev.mu * 20)))
        summ(f"{nm}, 20 bars {lab}", pd.DataFrame(rr))

p("\nExit mix and holding time (full card trigger, 1x):")
for nm, sub, side in (("2.4", E[(E.d1 >= E.im) & E.top & E.beat & E.d2_hold_up], 1),
                      ("2.6", E[(E.d1 <= -E.im) & E.bot & E.miss & E.d2_hold_dn], -1)):
    r = run(sub, side)
    if len(r):
        p(f"  {nm}: median hold {r.bars.median():.0f} bars; stopped/negative {100*(r.ret<0).mean():.0f}%; "
          f"best {r.ret.max():+.1f}%  worst {r.ret.min():+.1f}%; per symbol n: " +
          ", ".join(f"{s} {n}" for s, n in r.sym.value_counts().items()))

open(os.path.join(HERE, "study11_results.txt"), "w").write("\n".join(OUT) + "\n")
