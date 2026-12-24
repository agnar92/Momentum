import pickle,json,math,statistics as S,datetime as D
P=pickle.load(open('/tmp/claude-0/s/767302081588/scratchpad/r127.pkl','rb'))['USA']
r21={a['t']:a for a in P['2021-12-31']}
def kart(t): return json.load(open(f'docs/data/spolki/{t}.json'))
def met(t):
    k=kart(t); d,c=k['ceny']['d'],k['ceny']['c']
    i0=max(i for i,x in enumerate(d) if x<='2021-12-31')
    d,c=d[i0:],c[i0:]; yrs=(D.date.fromisoformat(d[-1])-D.date.fromisoformat(d[0])).days/365.25
    zw=c[-1]/c[0]-1; cagr=(c[-1]/c[0])**(1/yrs)-1
    pk=c[0];dd=0
    for x in c: pk=max(pk,x); dd=min(dd,x/pk-1)
    # roczne zwroty kalendarzowe
    ye={}
    for x,y in zip(d,c): ye[x[:4]]=y
    ys=sorted(ye); rocz=[ye[ys[i]]/ye[ys[i-1]]-1 for i in range(1,len(ys))]
    # zyskownosc po 2021: NI FY po 2021 i NI TTM dzis
    ni=[(r[0],r[2]) for r in k['hist']['y'] if r[0]>'2021-12-31' and r[2] is not None]
    return dict(t=t,zw=zw,cagr=cagr,dd=dd,rocz=rocz,nitt=k['m'].get('ni_ttm'),ni=ni,k=k,yrs=yrs)
out={}
for nm,filt in [("skaner 4/4",lambda a:all(s=='ok' for s in a['sk'])),("spelnia",lambda a:a.get('wd')=='spelnia')]:
    G=[met(t) for t,a in r21.items() if filt(a)]
    zysk=[g for g in G if g['nitt'] and g['nitt']>0 and all(v>0 for _,v in g['ni'])]
    plus=[g for g in zysk if g['zw']>0]
    kon=[g for g in plus if g['cagr']>=0.08 and g['dd']>=-0.35 and sum(x>0 for x in g['rocz'])>=len(g['rocz'])-1]
    print(nm,len(G),"zysk dzis i każdy rok po 2021:",len(zysk),"+ plus:",len(plus),"+ stabilne (CAGR≥8%, DD≥-35%, ≤1 rok na minusie):",len(kon))
    out[nm]=(G,kon)
G,kon=out["skaner 4/4"]
print("\nmediana CAGR skaner:",f"{S.median(g['cagr'] for g in G)*100:.1f}%","konie:",f"{S.median(g['cagr'] for g in kon)*100:.1f}%", "mediana DD konie",f"{S.median(g['dd'] for g in kon)*100:.0f}%")
for g in sorted(kon,key=lambda g:-g['cagr']):
    a=r21[g['t']]; print(f"{g['t']:6s} {a['s'][:12]:12s} CAGR {g['cagr']*100:5.1f}% DD {g['dd']*100:4.0f}% lata {' '.join(f'{x*100:+.0f}' for x in g['rocz'])} | 2021: pk {a['pk']} et {a['et']} rev {a['rev']*100 if a['rev'] else 0:.0f}% ebit {a['ebit']*100 if a['ebit'] else 0:.0f}% mc {a['mc']/1e9:.0f}mld wd {a['wd']}")
pickle.dump({t:{k:v for k,v in g.items() if k!='k'} for t,g in [(g['t'],g) for g in G]},open('/tmp/claude-0/s/767302081588/scratchpad/r128.pkl','wb'))

print("\n=== cechy 2021: konie vs reszta skanera 4/4 (szerzej: CAGR≥8%, DD≥-40%, ≤1 rok na minusie, zysk dziś i co rok) ===")
FZ=["zysk_gotowka","cfo_rosnie","fcf","dlug_kapital","plynnosc","wyplaty_fcf","roce","zysk_lata","fcf_lata","marza_netto","marza_fcf","naleznosci","sbc","pokrycie_odsetek","dlug_netto_ebit","dlug_krotki","przejecia"]
def szer(g): return g['nitt'] and g['nitt']>0 and all(v>0 for _,v in g['ni']) and g['zw']>0 and g['cagr']>=0.08 and g['dd']>=-0.40 and sum(x>0 for x in g['rocz'])>=len(g['rocz'])-1
H=[g for g in G if szer(g)]; R=[g for g in G if not szer(g)]
print("konie (szerzej)",len(H),"reszta",len(R), "| zysk dziś i co rok, ale nie konie:",sum(1 for g in R if g['nitt'] and g['nitt']>0))
ok=lambda s:s in("ok","nd")
def cech(a):
    f={};
    for n,s in zip(["sk_przych","sk_ebit","sk_kap","sk_dyw"],a['sk']): f[n]=s=='ok'
    for n,s in zip(["h_przych","h_ebit","h_dzwignia","h_kurs"],a['h']): f[n]=s=='ok'
    for n,s in zip(FZ,a['fz']): f[n]=ok(s)
    f['spelnia']=a['wd']=='spelnia'; f['wycena_tania']=a['et'] in('bardzo_tanio','atrakcyjnie'); f['wycena_droga']=a['et'] in('drogo','raczej_drogo')
    f['sz_dowozi']=a['sz'][0]=='ok'; f['sz_bez_przewart']=a['sz'][1]=='ok'
    return f
rows=[]
for n in cech(r21[H[0]['t']]):
    h=sum(cech(r21[g['t']])[n] for g in H)/len(H); r=sum(cech(r21[g['t']])[n] for g in R)/len(R); rows.append((h-r,n,h,r))
for d,n,h,r in sorted(rows,reverse=True): print(f"  {n:18s} konie {h*100:4.0f}%  reszta {r*100:4.0f}%  {d*100:+4.0f}pp")
def liczby(g):
    a=r21[g['t']]; wr,we=a['wr'],a['we']
    m=we[-1]/wr[-1] if wr and we and wr[-1] else None
    return dict(rev=a['rev'],ebit=a['ebit'],marza=m,mc=a['mc']/1e9,pk=a['pk'],cz=a['cz'])
print("\nmediany 2021 (konie / reszta):")
for k in ("rev","ebit","marza","mc","pk","cz"):
    f=lambda L:S.median([liczby(g)[k] for g in L if liczby(g)[k] is not None])
    print(f"  {k:6s} {f(H):.3f} / {f(R):.3f}")
print("\nlista szersza:",", ".join(f"{g['t']}({g['cagr']*100:.0f}%)" for g in sorted(H,key=lambda g:-g['cagr'])))

print("\n=== co je utrzymało: zmiana od 2021 do dziś (mediany; konie vs reszta z zyskiem) ===")
def utrzym(g):
    k=g['k']; y=[r for r in k['hist']['y'] if r[0]<='2021-12-31']; q=k['hist'].get('ltm') or []
    ni0=y[-1][2] if y else None; rev0=y[-1][1] if y else None
    sh0=y[-1][9] if y and len(y[-1])>9 else None; sh1=q[5] if len(q)>5 else None
    ltm=k['hist'].get('ltm') or []
    ni1=g['nitt']; m=k['m']
    rev1=ltm[1] if len(ltm)>1 else None
    yrs=g['yrs']
    f=lambda a,b:(b/a)**(1/yrs)-1 if a and b and a>0 and b>0 else None
    return dict(ni=f(ni0,ni1),rev=f(rev0,rev1),akcje=f(sh0,sh1),marza0=ni0/rev0 if ni0 and rev0 else None,marza1=ni1/rev1 if ni1 and rev1 else None)
RP=[g for g in R if g['nitt'] and g['nitt']>0]
for nm,L in (("konie",H),("reszta z zyskiem",RP)):
    u=[utrzym(g) for g in L]
    print(nm,len(L),{k:(f"{S.median([x[k] for x in u if x[k] is not None])*100:+.1f}%" if k!='x' else '') for k in ('ni','rev','akcje','marza0','marza1')})
print("konie: zmniejszały liczbę akcji (>0.5%/rok):",sum(1 for g in H if (utrzym(g)['akcje'] or 0)<-0.005),"z",len(H),"| reszta:",sum(1 for g in RP if (utrzym(g)['akcje'] or 0)<-0.005),"z",len(RP))
for g in H: u=utrzym(g); print(f"  {g['t']:5s} zysk/rok {u['ni']*100 if u['ni'] is not None else float('nan'):+5.0f}% przych/rok {u['rev']*100 if u['rev'] is not None else float('nan'):+5.0f}% akcje/rok {u['akcje']*100 if u['akcje'] is not None else float('nan'):+5.1f}% marża netto {u['marza0']*100 if u['marza0'] else 0:.0f}→{u['marza1']*100 if u['marza1'] else 0:.0f}%")
