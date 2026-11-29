"""Card studies A, B, C, D, I: the vault cards' own rules, with option spreads modelled from VIX + a skew curve.

Usage: python3 card_study.py [data_dir]      -> prints results (redirect to card_results.txt)

Model (a SCREEN, not a fill record):
  * ATM implied vol = ATM_K x VIX (VIX is a variance-swap level and sits above ATM IV).
  * Skew: iv(K) = atm * (1 + PUT_SKEW * -x) for K below spot, atm * (1 - CALL_SKEW * x) above,
    x = ln(K/S) / (atm * sqrt(T)) (moneyness in standard deviations); flattening in the wings (tanh), so far strikes top out near 1.75x ATM (puts) / 0.63x (calls).
    Calibrated to typical SPX 30-day skew: at VIX 16 the 25-delta put ~ -3.4% OTM at IV ~19, the 10-delta ~ -7.5% at ~22, the 25-delta call ~ +2.5% at ~12.
  * Black-Scholes, r = q = 0. Every open spread is re-priced at each daily close from that day's VIX and SPX.
  * Costs: COST_FRAC x width per side (entry and each exit that is not at expiry).
  * Exits follow the vault's Exit Conventions: "stop at Nx credit" = close when the mark reaches N x credit.
"""
import sys, math
import numpy as np, pandas as pd
from math import log, sqrt, exp, erf

D = sys.argv[1] if len(sys.argv) > 1 else "data"
ATM_K, PUT_SKEW, CALL_SKEW, COST_FRAC = 0.90, 0.40, 0.25, 0.01

def load(n):
    d = pd.read_csv(f"{D}/{n}.csv", parse_dates=["date"]).set_index("date")
    return d
spx = load("SPX"); vix = load("VIX")["close"].rename("vix"); v3 = load("VIX3M")["close"].rename("v3m")
hyg = load("HYG")["close"].rename("hyg")
df = spx.join(vix, how="inner").join(v3, how="left").join(hyg, how="left")
df = df[df.index >= "2009-08-12"].copy()        # VIX3M starts here
df["hyg"] = df["hyg"].ffill()
c = df["close"]
df["ma20"] = c.rolling(20).mean(); df["ma50"] = c.rolling(50).mean(); df["ma200"] = c.rolling(200).mean()
d1 = c.diff(); up = d1.clip(lower=0); dn = (-d1).clip(lower=0)
rs = up.ewm(alpha=0.5, adjust=False).mean() / dn.ewm(alpha=0.5, adjust=False).mean()
df["rsi2"] = 100 - 100 / (1 + rs)
df["ivr"] = (df.vix - df.vix.rolling(252).min()) / (df.vix.rolling(252).max() - df.vix.rolling(252).min()) * 100
df["ratio"] = df.vix / df.v3m
df["contango"] = df.ratio < 1.0
df["back"] = df.ratio >= 1.0
# ADX(14), Wilder
h, l = df.high, df.low
tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
pdm = (h.diff()).where((h.diff() > -l.diff()) & (h.diff() > 0), 0.0)
ndm = (-l.diff()).where((-l.diff() > h.diff()) & (-l.diff() > 0), 0.0)
atr = tr.ewm(alpha=1/14, adjust=False).mean()
pdi = 100 * pdm.ewm(alpha=1/14, adjust=False).mean() / atr; ndi = 100 * ndm.ewm(alpha=1/14, adjust=False).mean() / atr
df["adx"] = (100 * (pdi - ndi).abs() / (pdi + ndi)).ewm(alpha=1/14, adjust=False).mean()
df["ema20v"] = df.vix.ewm(span=20, adjust=False).mean()
df["vixpct"] = df.vix.rolling(252).apply(lambda a: (a[:-1] < a[-1]).mean() * 100, raw=True)
df = df.dropna(subset=["ma200", "ivr", "v3m", "adx", "vixpct"]).copy()
dates = df.index; N = len(df)
C = df.close.values; VIX = df.vix.values; L = df.low.values; H = df.high.values

def ncdf(x): return 0.5 * (1 + erf(x / sqrt(2)))
def iv_at(S, K, vix, T):
    atm = ATM_K * vix / 100
    x = log(K / S) / (atm * sqrt(max(T, 1e-6)))
    # saturating smile: slope PUT_SKEW / CALL_SKEW per SD near the money, flattening in the wings
    m = 1 + 1.5 * PUT_SKEW * math.tanh(-x / 1.5) if x < 0 else 1 - 1.5 * CALL_SKEW * math.tanh(x / 1.5)
    return atm * m
def bs(S, K, T, vol, put):
    if T <= 1e-6:
        return max(K - S, 0) if put else max(S - K, 0)
    d1 = (log(S / K) + 0.5 * vol * vol * T) / (vol * sqrt(T)); d2 = d1 - vol * sqrt(T)
    return K * ncdf(-d2) - S * ncdf(-d1) if put else S * ncdf(d1) - K * ncdf(d2)
def opt(S, K, T, vix, put): return bs(S, K, T, iv_at(S, K, vix, T), put)
def delta(S, K, T, vix, put):
    vol = iv_at(S, K, vix, T); d1 = (log(S / K) + 0.5 * vol * vol * T) / (vol * sqrt(T))
    return ncdf(d1) - 1 if put else ncdf(d1)
def strike_for_delta(S, T, vix, target, put):
    lo, hi = (S * 0.5, S) if put else (S, S * 1.5)
    for _ in range(60):
        mid = (lo + hi) / 2; d = abs(delta(S, mid, T, vix, put))
        if put: lo, hi = (mid, hi) if d < target else (lo, mid)
        else:   lo, hi = (lo, mid) if d < target else (mid, hi)
    return (lo + hi) / 2
def rnd(x, step): return max(step, round(x / step) * step)
def width_for(S, frac=0.006): return rnd(S * frac, 5 if S > 1500 else 1)

def spread_mark(S, legs, T, vix):
    # legs: list of (K, put, qty) qty +1 long, -1 short ; returns value of the SHORT structure (what you pay to close)
    return -sum(q * opt(S, K, T, vix, p) for K, p, q in legs)

def run_trade(i0, legs, dte, tp=0.5, stop=2.0, max_sessions=None, exit_dte=None, cost=COST_FRAC):
    """Enter at close of day i0 for credit; manage at daily closes. Returns dict."""
    S0 = C[i0]; T0 = dte / 365
    credit = spread_mark(S0, legs, T0, VIX[i0])
    widths = {}
    for K, p, q in legs: widths.setdefault(p, []).append(K)
    width = max(max(v) - min(v) for v in widths.values())
    maxrisk = width - credit
    if credit <= 0 or maxrisk <= 0: return None
    exp_date = dates[i0] + pd.Timedelta(days=dte)
    res = None
    for j in range(i0 + 1, N):
        rem = (exp_date - dates[j]).days
        T = max(rem, 0) / 365
        mark = spread_mark(C[j], legs, T, VIX[j])
        sess = j - i0
        why = None
        if rem <= 0: why = "expiry"
        elif mark <= tp * credit: why = "TP"
        elif mark >= stop * credit: why = "stop"
        elif exit_dte is not None and rem <= exit_dte: why = "time"
        elif max_sessions is not None and sess >= max_sessions: why = "time"
        if why:
            pnl = credit - mark - cost * width * (1 if why == "expiry" else 2)
            res = dict(i=i0, date=dates[i0], exit=dates[j], why=why, credit=credit, width=width,
                       pnl=pnl, R=pnl / maxrisk, cw=credit / width, sess=sess)
            break
    return res

def nw_t(x, lag):
    x = np.asarray(x, float); n = len(x)
    if n < 3: return float("nan")
    m = x.mean(); e = x - m; v = (e @ e) / n
    for k in range(1, min(lag, n - 1) + 1):
        v += 2 * (1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / n
    return m / sqrt(v / n) if v > 0 else float("nan")

def summarize(name, trades, lag=4):
    t = pd.DataFrame([x for x in trades if x])
    if len(t) == 0:
        return dict(test=name, n=0)
    t = t.sort_values("date"); h = len(t) // 2
    yrs = t.date.dt.year
    worst = t.R.min()
    # equity of 1 unit max risk per trade, summed by exit date
    eq = t.groupby("exit").R.sum().cumsum(); dd = (eq - eq.cummax()).min()
    win = (t.pnl > 0).mean() * 100
    return dict(test=name, n=len(t), avgR=round(t.R.mean(), 3), t=round(nw_t(t.R.values, lag), 2),
                win=round(win, 1), cw=round(t.cw.mean(), 2), worstR=round(worst, 2), maxDD_R=round(dd, 1),
                h1=round(t.R.iloc[:h].mean(), 3), h2=round(t.R.iloc[h:].mean(), 3),
                stops=round((t.why == "stop").mean() * 100, 1),
                pass_=bool(len(t) >= 30 and abs(nw_t(t.R.values, lag)) >= 2 and np.sign(t.R.iloc[:h].mean()) == np.sign(t.R.iloc[h:].mean())))

def diff_t(a, b):
    a = np.array([x["R"] for x in a if x]); b = np.array([x["R"] for x in b if x])
    se = sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return round(a.mean() - b.mean(), 3), round((a.mean() - b.mean()) / se, 2)

def windows(name, trades):
    t = pd.DataFrame([x for x in trades if x])
    out = []
    for lbl, a, b in [("2018 Q4", "2018-10-01", "2018-12-31"), ("2020 Feb-Apr", "2020-02-15", "2020-04-30"), ("2022", "2022-01-01", "2022-12-31")]:
        s = t[(t.date >= a) & (t.date <= b)] if len(t) else t
        out.append(f"{lbl}: n {len(s)}, sum R {s.R.sum():+.2f}" + (f", worst {s.R.min():+.2f}" if len(s) else ""))
    return f"  {name} | " + " · ".join(out)

def table(rows):
    print(pd.DataFrame(rows).to_string(index=False)); print()

weekly = list(range(0, N - 1, 5))   # ladder: one entry per week

# ───────────────────────── Study A: card 1.1 ─────────────────────────
def gate_11(i):
    r = df.iloc[i]
    trend = r.close > r.ma50 or (r.close >= 1.02 * df.close.iloc[max(0, i-19):i+1].min()
                                  and df.close.iloc[max(0, i-9):i+1].min() > df.close.iloc[max(0, i-19):max(1, i-9)].min())
    fail = r.ivr < 20 or r.back or (r.close < r.ma50 and r.close < r.ma200)
    return (r.ivr >= 25) and r.contango and trend and not fail
def put_spread(i, dte, d=0.175, wfrac=0.006, below=None):
    S = C[i]; T = dte / 365
    K = strike_for_delta(S, T, VIX[i], d, True)
    if below is not None: K = min(K, below)
    step = 5 if S > 1500 else 1
    K = math.floor(K / step) * step; w = width_for(S, wfrac)
    return [(K, True, -1), (K - w, True, +1)]
def call_spread(i, dte, d=0.175, wfrac=0.006):
    S = C[i]; T = dte / 365
    K = strike_for_delta(S, T, VIX[i], d, False); step = 5 if S > 1500 else 1
    K = math.ceil(K / step) * step; w = width_for(S, wfrac)
    return [(K, False, -1), (K + w, False, +1)]

def card11(idx, dte=38, cw_min=None, **kw):
    out = []
    for i in idx:
        legs = put_spread(i, dte)
        r = run_trade(i, legs, dte, 0.5, 2.0, exit_dte=21, **kw)
        if r and (cw_min is None or r["cw"] >= cw_min): out.append(r)
    return out

print("# Card studies A, B, C, D, I  ·  SPX", dates[0].date(), "to", dates[-1].date(), f"({N} days)")
print(f"# Model: ATM IV = {ATM_K} x VIX, put skew {PUT_SKEW}, call skew {CALL_SKEW} per SD; costs {COST_FRAC*100:.0f}% of width per side")
print("# R = P&L / max risk (width - credit). t = Newey-West on trades in entry order. pass_ = n>=30, |t|>=2, halves same sign\n")

print("## Study A: Card 1.1 put credit spread (17.5 delta, 38 DTE, width 0.6% of SPX, 50% TP / 2x-credit stop / 21 DTE; weekly ladder)")
gA = [i for i in weekly if gate_11(i)]
allA = card11(weekly); gatedA = card11(gA)
rows = [summarize("Every week, no gates", allA), summarize("Card 1.1 gates (IVR>=25, contango, trend)", gatedA),
        summarize("Card gates + credit >= 25% of width", [t for t in gatedA if t["cw"] >= 0.25]),
        summarize("Weeks the gates were OFF", [t for t in allA if t["i"] not in set(gA)])]
# each gate alone
for nm, fn in [("Only IVR>=25", lambda i: df.ivr.iloc[i] >= 25), ("Only contango", lambda i: bool(df.contango.iloc[i])),
               ("Only trend (>50d or higher low)", lambda i: df.close.iloc[i] > df.ma50.iloc[i])]:
    rows.append(summarize(nm, card11([i for i in weekly if fn(i)])))
table(rows)
print(windows("Card gates", gatedA)); print(windows("No gates", allA))
print("  Gates on vs off (avg R difference, Welch t):", diff_t(gatedA, [t for t in allA if t["i"] not in set(gA)]))
# D1: hard gate vs size dial (trend part only)
dn = lambda i: df.close.iloc[i] < df.ma50.iloc[i] and df.close.iloc[i] < df.ma200.iloc[i]
volgate = lambda i: df.ivr.iloc[i] >= 25 and bool(df.contango.iloc[i])
hard = [t for t in card11([i for i in weekly if volgate(i) and not dn(i)])]
dial_dn = [t for t in card11([i for i in weekly if volgate(i) and dn(i)])]
print("\nD1 check (IVR + contango gates on; trend rule as hard gate vs size dial):")
table([summarize("Taken: not below 50d & 200d (hard gate)", hard), summarize("Skipped by hard gate: below 50d & 200d", dial_dn)])
# sensitivity
print("Sensitivity of 'Card 1.1 gates' to the model:")
sens = []
for ak, ps, cf in [(0.85, 0.40, 0.01), (0.95, 0.40, 0.01), (0.90, 0.30, 0.01), (0.90, 0.50, 0.01), (0.90, 0.40, 0.0), (0.90, 0.40, 0.02)]:
    ATM_K, PUT_SKEW, COST_FRAC = ak, ps, cf
    s = summarize(f"ATM {ak} / skew {ps} / cost {cf*100:.0f}%", card11(gA, cost=cf)); sens.append(s)
ATM_K, PUT_SKEW, COST_FRAC = 0.90, 0.40, 0.01
table(sens)

# ───────────────────────── Study B: card 1.6 ─────────────────────────
print("## Study B: Card 1.6 index pullback (XSP put spread 22.5 delta at/below the support MA, 17 DTE, 50% / 2x / 10 sessions or 7 DTE)")
def trig16(i):
    r = df.iloc[i]
    if not (r.close > r.ma200 and r.contango): return False, None
    three = i >= 3 and all(C[i-k] < C[i-k-1] for k in range(3)) and C[i] / C[i-3] - 1 <= -0.02
    pull = r.rsi2 < 10 or three
    near = False; sup = None
    for m in ("ma20", "ma50"):
        ma = df[m].iloc[i]; rising = ma > df[m].iloc[i-5]
        if rising and 0.98 * ma <= r.close <= 1.02 * ma:
            near = True; sup = ma if sup is None else min(sup, ma)
    return (pull and near), sup
def card16(cands, dte=17, need_free=True):
    out = []; busy_until = -1
    for i, sup in cands:
        if need_free and i <= busy_until: continue
        legs = put_spread(i, dte, d=0.225, below=sup)
        r = run_trade(i, legs, dte, 0.5, 2.0, max_sessions=10, exit_dte=7)
        if r: out.append(r); busy_until = i + r["sess"]
    return out
c16 = []; pullonly = []; regime = []
for i in range(5, N - 1):
    t, sup = trig16(i)
    if t: c16.append((i, sup))
    r = df.iloc[i]
    if r.close > r.ma200 and r.contango:
        regime.append((i, None))
        three = all(C[i-k] < C[i-k-1] for k in range(3)) and C[i] / C[i-3] - 1 <= -0.02
        if r.rsi2 < 10 or three: pullonly.append((i, None))
rng = np.random.default_rng(7)
rand = sorted([regime[k] for k in rng.choice(len(regime), size=min(600, len(regime)), replace=False)])
B = card16(c16)
table([summarize("Card 1.6 exact trigger", B, lag=2), summarize("Pullback only (no 'near rising MA' rule)", card16(pullonly), lag=2),
       summarize("Baseline: random days above 200d + contango", card16(rand), lag=2)])
print(windows("Card 1.6", B))
print("  Card 1.6 vs random baseline (avg R difference, Welch t):", diff_t(B, card16(rand)))
sensB = []
for ak, ps, cf in [(0.85, 0.40, 0.01), (0.95, 0.40, 0.01), (0.90, 0.30, 0.01), (0.90, 0.50, 0.01), (0.90, 0.40, 0.0), (0.90, 0.40, 0.02)]:
    ATM_K, PUT_SKEW, COST_FRAC = ak, ps, cf
    sensB.append(summarize(f"Card 1.6 · ATM {ak} / skew {ps} / cost {cf*100:.0f}%", [run_trade(t["i"], put_spread(t["i"], 17, d=0.225, below=dict(c16)[t["i"]]), 17, 0.5, 2.0, max_sessions=10, exit_dte=7, cost=cf) for t in B], lag=2))
ATM_K, PUT_SKEW, COST_FRAC = 0.90, 0.40, 0.01
table(sensB)
print(f"  Signals before the one-at-a-time rule: {len(c16)}")
print()

# ───────────────────────── Study C: card 1.8 vs 1.1 ─────────────────────────
print("## Study C: Card 1.8 iron condor vs 1.1 put spread on the same entries (45 DTE, 50% / 2x / 21 DTE, no adjustment)")
gC = [i for i in weekly if df.ivr.iloc[i] >= 30 and df.contango.iloc[i] and df.adx.iloc[i] < 20
      and not (C[i] >= df.close.iloc[max(0, i-19):i+1].max() or C[i] <= df.close.iloc[max(0, i-19):i+1].min())]
def condor(i, dte, pd_=0.18, cd_=0.18, pw=0.006, cwf=0.006):
    return put_spread(i, dte, pd_, pw) + call_spread(i, dte, cd_, cwf)
def runC(idx, fn):
    return [run_trade(i, fn(i), 45, 0.5, 2.0, exit_dte=21) for i in idx]
rowsC = [summarize("1.1 put spread only (18 delta)", runC(gC, lambda i: put_spread(i, 45, 0.18))),
         summarize("1.8 balanced condor 18/18 delta", runC(gC, lambda i: condor(i, 45))),
         summarize("1.8 call side at 16 delta", runC(gC, lambda i: condor(i, 45, 0.18, 0.16))),
         summarize("1.8 skew-aware: put wing 1.5x call wing", runC(gC, lambda i: condor(i, 45, 0.18, 0.16, 0.009, 0.006))),
         summarize("Call spread alone (16 delta)", runC(gC, lambda i: call_spread(i, 45, 0.16)))]
table(rowsC)
print(f"  Card 1.8 entry weeks: {len(gC)} of {len(weekly)}")
print(windows("1.8 balanced", runC(gC, lambda i: condor(i, 45)))); print(windows("1.1 same weeks", runC(gC, lambda i: put_spread(i, 45, 0.18))))
print()

# ───────────────────────── Study D: card 2.5 ─────────────────────────
print("## Study D: Card 2.5 vol regime shift (forward SPX return and VIX change vs all days)")
rv10 = np.log(df.close).diff().rolling(10).std() * sqrt(252) * 100
spx5 = df.close.pct_change(5) * 100; hyg5 = df.hyg.pct_change(5) * 100
f_ratio_cross = (df.ratio >= 0.95) & (df.ratio.shift() < 0.95) & (df.ratio > df.ratio.shift(5))
f_hyg = (hyg5 < -1) & (spx5 > -0.5)
f_rv = (rv10 - ATM_K * df.vix).abs() <= 2
fwd = {}
for k in (5, 10, 21):
    fwd[f"spx{k}"] = (df.close.shift(-k) / df.close - 1) * 100
    fwd[f"vix{k}"] = df.vix.shift(-k) - df.vix
fwd["vix30hit"] = df.vix[::-1].rolling(21, min_periods=1).max()[::-1].shift(-1) >= 30
F = pd.DataFrame(fwd)
def evrow(name, mask, lag=10):
    m = mask.fillna(False) & F.spx21.notna()
    idx = np.where(m.values)[0]
    # de-cluster: count independent episodes (signals >10 days apart)
    ep = 0; last = -99
    for k in idx:
        if k - last > 10: ep += 1
        last = k
    out = dict(test=name, days=len(idx), episodes=ep)
    for k in (5, 21):
        x = F[f"spx{k}"].values[idx] - F[f"spx{k}"].mean(); out[f"spx{k}_ex"] = round(np.nanmean(x), 2)
        out[f"t{k}"] = round(nw_t(x[~np.isnan(x)], lag), 2)
        out[f"vix{k}"] = round(np.nanmean(F[f"vix{k}"].values[idx]), 2)
    out["vix>=30 within 21d %"] = round(F.vix30hit.values[idx].mean() * 100, 1)
    hh = len(idx) // 2; x21 = F.spx21.values[idx] - F.spx21.mean()
    out["h1/h2 spx21"] = f"{np.nanmean(x21[:hh]):+.2f} / {np.nanmean(x21[hh:]):+.2f}" if len(idx) > 3 else ""
    v21 = F.vix21.values[idx]; out["h1/h2 vix21"] = f"{np.nanmean(v21[:hh]):+.2f} / {np.nanmean(v21[hh:]):+.2f}" if len(idx) > 3 else ""
    return out
table([evrow("All days", pd.Series(True, index=df.index)),
       evrow("Offense 1: VIX/VIX3M up through 0.95 (F1/F3 proxy)", f_ratio_cross),
       evrow("Offense 2: HYG 5d < -1% while SPX 5d > -0.5%", f_hyg),
       evrow("Offense 3: RV10 within 2 pts of ATM IV", f_rv),
       evrow("Any two offense triggers within 5 days", (f_ratio_cross.astype(int).rolling(5).max() + f_hyg.astype(int).rolling(5).max() + f_rv.astype(int).rolling(5).max()) >= 2)])
print("  Base rate: VIX >= 30 within 21 days on", round(F.vix30hit.mean() * 100, 1), "% of all days")
# fade
state = (df.vix >= 28) & df.back
ddn = (df.vix < df.vix.shift()) & (df.close < df.close.shift())
first = []; seen = False
for i in range(N):
    if not state.iloc[i]: seen = False; continue
    if ddn.iloc[i] and not seen: first.append(i); seen = True
others = [i for i in range(N) if state.iloc[i] and i not in first]
def fade(idx, stop):
    return [run_trade(i, put_spread(i, 38), 38, 0.5, stop, exit_dte=21) for i in idx if i < N - 2]
print("\nSpike fade: XSP put spread 17.5 delta, 38 DTE, 50% TP / 1.5x-credit stop / 21 DTE")
table([summarize("Card 2.5 fade: first VIX-down + SPX-down day (VIX>=28, backwardation)", fade(first, 1.5), lag=1),
       summarize("Same entries, 2x stop (Tier 1 standard)", fade(first, 2.0), lag=1),
       summarize("Other days in the same state (VIX>=28, backwardation)", fade(others, 1.5), lag=5)])
fx = np.array(first)
print("  Fade entries: forward SPX 5d excess", round(np.nanmean(F.spx5.values[fx] - F.spx5.mean()), 2), "%, 21d excess", round(np.nanmean(F.spx21.values[fx] - F.spx21.mean()), 2), "%")
print("  Entry dates:", ", ".join(str(dates[i].date()) for i in first))
print()

# ───────────────────────── Study I: 2-5 DTE spreads ─────────────────────────
print("## Study I: short-DTE credit spreads at 1.5x expected move (enter >= 2 DTE, out by the 1-DTE close; 50% TP / 2x stop at closes)")
ema20 = df.close.ewm(span=20, adjust=False).mean()
d1s = (df.close > df.ma200) & (df.rsi2 < 10)
d2s = (df.close > df.ma200) & (df.close < df.close.shift()) & (df.close.shift() < df.close.shift(2)) & (df.close.shift(2) < df.close.shift(3))
d4s = (df.ratio < 1) & (df.ratio.shift() >= 1)
d4w = d4s.astype(int).rolling(5).max() > 0
bull = (d1s | d2s | d4w)
s1 = (df.close < df.ma200) & (df.rsi2 > 90)
hiris = (df.vixpct > 80) & (df.vix > df.ema20v)
def sdte_spread(i, dte, put, mult=1.5, wfrac=0.003):
    S = C[i]; em = S * VIX[i] / 100 * sqrt(dte / 365) ; step = 5 if S > 1500 else 1
    w = width_for(S, wfrac)
    if put:
        K = math.floor((S - mult * em) / step) * step; return [(K, True, -1), (K - w, True, +1)]
    K = math.ceil((S + mult * em) / step) * step; return [(K, False, -1), (K + w, False, +1)]
def runI(mask, dte, put, mult=1.5):
    idx = [i for i in range(N - 8) if mask.iloc[i]]
    out = []; busy = -1
    for i in idx:
        if i <= busy: continue
        r = run_trade(i, sdte_spread(i, dte, put, mult), dte, 0.5, 2.0, exit_dte=1)
        if r:
            # did the low (put) / high (call) touch the short strike before exit?
            K = sdte_spread(i, dte, put, mult)[0][0]
            j1 = i + r["sess"]
            r["touch"] = (L[i+1:j1+1].min() <= K) if put else (H[i+1:j1+1].max() >= K)
            out.append(r); busy = j1
    return out
def sumI(name, tr):
    s = summarize(name, tr, lag=1)
    if tr: s["touch%"] = round(np.mean([t["touch"] for t in tr]) * 100, 1)
    return s
okP = df.contango & ~hiris
rowsI = []
for dte in (2, 3, 5):
    rowsI += [sumI(f"PUT {dte} DTE · every day (contango only)", runI(df.contango, dte, True)),
              sumI(f"PUT {dte} DTE · bullish gate + not HIGH&RISING", runI(bull & okP, dte, True)),
              sumI(f"CALL {dte} DTE · every day (contango only)", runI(df.contango, dte, False)),
              sumI(f"CALL {dte} DTE · S1 or below-200d-stretched + not HIGH&RISING", runI((s1 | ((df.close < df.ma200) & (df.rsi2 > 80))) & okP, dte, False))]
table(rowsI)
print("  touch% = share of trades where the day's low/high reached the short strike before exit (closes-only exits miss these)")
rowsI2 = []
for m in (1.0, 2.0):
    rowsI2 += [sumI(f"PUT 3 DTE at {m}x EM · every contango day", runI(df.contango, 3, True, m)),
               sumI(f"CALL 3 DTE at {m}x EM · every contango day", runI(df.contango, 3, False, m))]
table(rowsI2)
print("Sensitivity: PUT 3 DTE, bullish gate + not HIGH&RISING")
sensI = []
for ak, ps, cf in [(0.85, 0.40, 0.01), (0.95, 0.40, 0.01), (0.90, 0.30, 0.01), (0.90, 0.50, 0.01), (0.90, 0.40, 0.0), (0.90, 0.40, 0.02)]:
    ATM_K, PUT_SKEW, COST_FRAC = ak, ps, cf
    tr = []
    busy = -1
    for i in [i for i in range(N - 8) if (bull & okP).iloc[i]]:
        if i <= busy: continue
        r = run_trade(i, sdte_spread(i, 3, True), 3, 0.5, 2.0, exit_dte=1, cost=cf)
        if r: r["touch"] = False; tr.append(r); busy = i + r["sess"]
    sensI.append(summarize(f"ATM {ak} / skew {ps} / cost {cf*100:.0f}%", tr, lag=1))
ATM_K, PUT_SKEW, COST_FRAC = 0.90, 0.40, 0.01
table(sensI)
print("  Bullish gate vs every contango day, PUT 3 DTE (avg R difference, Welch t):", diff_t(runI(bull & okP, 3, True), runI(df.contango & ~(bull & okP), 3, True)))
print("\nCross-check, 2022-2026 only: PUT 3 DTE every contango day priced off VIX vs off VIX9D (the 9-day index)")
v9 = load("VIX9D")["close"].reindex(dates)
sub = pd.Series(dates >= v9.first_valid_index(), index=dates) & df.contango
rowsX = [sumI("Priced off VIX", runI(sub, 3, True))]
VIX_SAVE = VIX.copy(); VIX = np.where(np.isnan(v9.values), VIX_SAVE, v9.values)
rowsX.append(sumI("Priced off VIX9D", runI(sub, 3, True)))
rowsX.append(sumI("Priced off VIX9D, CALL", runI(sub, 3, False)))
VIX = VIX_SAVE
table(rowsX)
