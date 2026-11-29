import pandas as pd, numpy as np, glob, os
rows=[]
for f in sorted(glob.glob("data/*_eps.csv")):
    s=os.path.basename(f)[:-8]
    d=pd.read_csv(f"data/{s}.csv",parse_dates=["date"]); e=pd.read_csv(f,parse_dates=["date"])
    dates=d.date.values.astype("datetime64[D]"); o=d.open.values;c=d.close.values;v=d.volume.values
    for ev in e.itertuples():
        r0=int(np.searchsorted(dates,np.datetime64(ev.date.date(),"D")))
        if r0<25 or r0+2>=len(d): continue
        g=lambda i: abs(o[i]/c[i-1]-1)*100
        av=v[r0-22:r0-2].mean()
        gaps={k:g(r0+k) for k in (-1,0,1)}; vols={k:v[r0+k]/av for k in (-1,0,1)}
        rows.append(dict(s=s,date=ev.date,g=gaps,v=vols))
print("reports",len(rows))
vt=[max(r['v'],key=r['v'].get) for r in rows]
print("volume-max bar share:",pd.Series(vt).value_counts(normalize=True).round(3).to_dict())
def rule(r,k):  # move off r0 only if a neighbour's gap is k times r0's gap
    best=max(r['g'],key=r['g'].get)
    return best if best!=0 and r['g'][best]>=k*max(r['g'][0],0.05) else 0
for k in (1.0,1.5,2.0,3.0):
    pick=[rule(r,k) for r in rows]
    agree=np.mean([p==t for p,t in zip(pick,vt)])
    off=np.mean([p!=0 for p in pick])
    base=np.mean([t==0 for t in vt])
    # among moved picks, how often volume agrees
    mv=[(p,t) for p,t in zip(pick,vt) if p!=0]
    print(f"k={k}: agree w/ volume {agree:.3f} (stamp-only {base:.3f}); moved {off:.3f}; moved&vol-agrees {np.mean([p==t for p,t in mv]):.3f} n={len(mv)}")
# stamp wrong by volume, strongly (vol ratio >2x r0's)
strong=[r for r,t in zip(rows,vt) if t!=0 and r['v'][t]>2*r['v'][0]]
print("stamp clearly wrong by volume:",len(strong), "of", len(rows))
for k in (1.5,2.0):
    print(k,"fixed among those:",np.mean([rule(r,k)==max(r['v'],key=r['v'].get) for r in strong]).round(3),
      "broke correct ones:", np.mean([rule(r,k)!=0 for r,t in zip(rows,vt) if t==0 and r['v'][0]>2*max(r['v'][-1],r['v'][1])]).round(3))
df=pd.DataFrame([dict(y=r['date'].year,s=r['s'],vt=t,vr=r['v'][t]/r['v'][0],gm=max(r['g'],key=r['g'].get),g0=r['g'][0],gt=r['g'][t]) for r,t in zip(rows,vt)])
df['era']=pd.cut(df.y,[2000,2012,2018,2022,2027])
print(df.groupby('era').vt.value_counts(normalize=True).unstack().round(2))
print("vol ratio when -1 wins:",df[df.vt==-1].vr.describe().round(2).to_dict())
print("gap&volume agree on same non-0 bar:",((df.vt!=0)&(df.gm==df.vt)).mean().round(3), " both say 0:",((df.vt==0)&(df.gm==0)).mean().round(3))
print(df[(df.vt!=0)&(df.gm==df.vt)].groupby('s').size().to_dict())
def A(r): return max(r['g'],key=r['g'].get)
def B(r):
    k=max(r['g'],key=r['g'].get); return k if k==0 or r['v'][k]>=r['v'][0] else 0
def C(r):
    k=max(r['v'],key=r['v'].get); return k if k==0 or r['g'][k]>=r['g'][0] else 0
def D(r):  # combined score
    sc={k:r['v'][k]*(r['g'][k]+0.5) for k in r['g']}; return max(sc,key=sc.get)
truth=[(r,t) for r,t in zip(rows,vt) if A(r)==t]
amb=[(r,t) for r,t in zip(rows,vt) if A(r)!=t]
for f in (A,B,C,D):
    print(f.__name__, "acc on clear cases %.3f"%np.mean([f(r)==t for r,t in truth]), "moved %.3f"%np.mean([f(r)!=0 for r in rows]),
          "ambiguous: picks gap %.2f vol %.2f stamp %.2f"%(np.mean([f(r)==A(r) for r,t in amb]),np.mean([f(r)==t for r,t in amb]),np.mean([f(r)==0 for r,t in amb])))
