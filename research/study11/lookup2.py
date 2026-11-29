import importlib.util, io, contextlib, json, numpy as np
spec = importlib.util.spec_from_file_location("c", "study11c.py")
with contextlib.redirect_stdout(io.StringIO()):
    c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
E, DATA, rng = c.E, c.DATA, c.rng
PB = [(-1e9,-10),(-10,-5),(-5,-2),(-2,0),(0,2),(2,5),(5,10),(10,1e9)]
def ext(d, i0, lvl, side, H):
    h, l = d.high.values, d.low.values
    for j in range(i0+1, i0+H+1):
        if (side==1 and h[j] >= lvl) or (side==-1 and l[j] <= lvl): return True
    return False
res=json.load(open('lookup.json'))
for (lo,hi),row in zip(PB,res):
    sub = E[(E.d1>lo)&(E.d1<=hi)]
    ev, base, win = [], [], []
    for _,e in sub.iterrows():
        d=DATA[e.sym]; s=1 if e.d1>0 else -1; c1=d.close.values[e.R]
        if e.R+20>=len(d): continue
        dist = s*0.5*abs(e.d1)/100            # extend by half the day-1 move beyond the day-1 close
        ev.append(ext(d,e.R,c1*(1+dist),s,20))
        win.append(s*(d.close.values[e.R+20]/c1-1) > 0)
        for _ in range(30):
            while True:
                i=rng.randrange(60,len(d)-21)
                if i not in c.EXCL[e.sym]: break
            base.append(ext(d,i,d.close.values[i]*(1+dist),s,20))
    row['EXT20']=(round(100*np.mean(ev)),round(100*np.mean(base)))
    row['WIN20']=round(100*np.mean(win))
    print(lo,hi,row['n'],'extend +half move within 20d',row['EXT20'],'still beyond day-1 close at day 20',row['WIN20'],'cont20',row['cont20'])
json.dump(res,open('lookup.json','w'))
