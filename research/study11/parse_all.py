import json,glob,os,csv,datetime as d
D='/tmp/claude-tool-results/b82b51e5-609e-5fe5-a88f-68b5c73adb14/'
def load(f):
    s=open(f).read()
    j=json.loads(s)
    if isinstance(j,list): j=json.loads(j[0]['text'])
    return j
def wr_eps(sym,ev):
    rows=sorted(ev.items())
    with open(f'data/{sym}_eps.csv','w') as fh:
        w=csv.writer(fh); w.writerow(['t','date','eps_actual','eps_estimate'])
        for t,(x,y) in rows: w.writerow([t,d.datetime.utcfromtimestamp(t).date(),x,y])
    print('eps',sym,len(rows),rows[0][0] and d.datetime.utcfromtimestamp(rows[0][0]).date() if rows else None)
for f in sorted(glob.glob(D+'mcp-TradingView_MCP-*')):
    if os.path.getmtime(f) < 1795965600: continue
    try: j=load(f)
    except Exception as e: print('skip',f,e); continue
    if 'run-pine' in f:
        title=j['metainfo']['title']; P=j['values']['plots']; names={p['id']:p['title'] for p in j['metainfo']['plots']}
        byname={names[k]:v for k,v in P.items()}
        if title=='eps daily':
            sym=j['symbol'].split(':')[1]; ev={}
            for a,b,c in (('t0','a0','e0'),('t1','a1','e1')):
                for t,x,y in zip(byname[a],byname[b],byname[c]):
                    if t is not None: ev[int(t)]=(x,y)
            wr_eps(sym,ev)
        elif title=='eps multi':
            syms={n.split('_')[0] for n in byname if '_' in n}
            for sym in syms:
                ev={}
                for s in ('0','1'):
                    for t,x,y in zip(byname[f'{sym}_t{s}'],byname[f'{sym}_a{s}'],byname[f'{sym}_e{s}']):
                        if t is not None: ev[int(t)]=(x,y)
                wr_eps(sym,ev)
    elif 'get-ohlcv' in f and 'symbol' in j and 'bars' in j:
        b=j['bars']; sym=j['symbol'].split(':')[1]
        if isinstance(b,dict):
            rows=zip(b['t'],b['o'],b['h'],b['l'],b['c'],b['v'])
        else: rows=((r['t'],r['o'],r['h'],r['l'],r['c'],r['v']) for r in b)
        rows=list(rows)
        with open(f'data/{sym}.csv','w') as fh:
            w=csv.writer(fh); w.writerow(['date','open','high','low','close','volume'])
            for t,o,h,l,c,v in rows: w.writerow([d.datetime.utcfromtimestamp(t).date(),o,h,l,c,v])
        print('ohlcv',sym,len(rows),d.datetime.utcfromtimestamp(rows[0][0]).date())
