import importlib.util, io, contextlib, json
spec = importlib.util.spec_from_file_location("c", "study11c.py")
with contextlib.redirect_stdout(io.StringIO()):
    c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
E = c.E
PB = [(-1e9,-10),(-10,-5),(-5,-2),(-2,0),(0,2),(2,5),(5,10),(10,1e9)]
out = []
for lo,hi in PB:
    sub = E[(E.d1>lo)&(E.d1<=hi)] if lo<0 else E[(E.d1>lo)&(E.d1<=hi)]
    row = dict(lo=lo,hi=hi,n=len(sub))
    for lv in ("PC","HALF","D1"):
        for H in (10,20):
            ne,pe,pb,z = c.test(sub, lv, H, False, nbase=30)
            row[f"{lv}{H}"]=(round(pe),round(pb),round(z,1))
    # continuation 20d from day-1 close
    import numpy as np
    rr=[]
    for _,ev in sub.iterrows():
        cc=c.DATA[ev.sym].close.values; i=ev.R; s=1 if ev.d1>0 else -1
        if i+20<len(cc): rr.append(s*((cc[i+20]/cc[i]-1)*100-ev.mu*20))
    row["cont20"]=round(float(np.mean(rr)),1); row["med_mfe"]=None
    out.append(row); print(row)
json.dump(out,open("lookup.json","w"))
