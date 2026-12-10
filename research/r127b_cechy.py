import pickle, math, itertools, statistics as S
sys=__import__('sys'); sys.path.insert(0,'/home/user/Momentum')
from momentum import metoda
P = pickle.load(open('/tmp/claude-0/s/767302081588/scratchpad/r127.pkl','rb'))
FZ = ["zysk_gotowka","cfo_rosnie","fcf","dlug_kapital","plynnosc","wyplaty_fcf","roce","zysk_lata","fcf_lata","marza_netto","marza_fcf","naleznosci","sbc","pokrycie_odsetek","dlug_netto_ebit","dlug_krotki","przejecia"]
def cechy(r):
    f = {}
    ok = lambda s: s in ("ok","nd")
    for n,s in zip(["skaner_przychody","skaner_ebit","skaner_kapitalizacja","skaner_dywidenda"], r.get("sk") or []): f[n]=s=="ok"
    for n,s in zip(["hist_przychody","hist_ebit","hist_dzwignia","hist_kurs"], r.get("h") or []): f[n]=s=="ok"
    for n,s in zip(FZ, r.get("fz") or []): f["spr_"+n]=ok(s)
    sz = r.get("sz") or [None,None]
    f["sprzedaz_dowozi"]=sz[0]=="ok"; f["sprzedaz_bez_przewart"]=len(sz)>1 and sz[1]=="ok"
    f["przychody_5z5"]=bool(metoda.rok_po_roku(r)); f["smith"]=r.get("sm")==1; f["roce_25_x5"]=r.get("rc")==1
    f["spelnia"]=r.get("wd")=="spelnia"; f["krotka"]=bool(r.get("kl")); f["pk>=24"]=r["pk"]>=24; f["pk>=20"]=r["pk"]>=20; f["pk<=14"]=r["pk"]<=14
    f["wycena_tania"]=r.get("et") in ("bardzo_tanio","atrakcyjnie"); f["wycena_droga"]=r.get("et") in ("drogo","raczej_drogo")
    return f
def spearman(x,y):
    def rk(v):
        o=sorted(range(len(v)),key=lambda i:v[i]); r=[0]*len(v)
        for p,i in enumerate(o): r[i]=p
        return r
    a,b=rk(x),rk(y); n=len(x); ma=mb=(n-1)/2
    c=sum((a[i]-ma)*(b[i]-mb) for i in range(n)); return c/math.sqrt(sum((a[i]-ma)**2 for i in range(n))*sum((b[i]-mb)**2 for i in range(n)))
res=[]
for rynek in ("USA","GPW"):
    R=P[rynek]; daty=sorted(R)
    res.append(f"\n===== {rynek} =====")
    # 1) zwiazek punktow z wynikiem
    res.append("1) Punkty (pk) a zwrot do dziś — Spearman i mediana zwrotu wg kwartyli punktów, per data startu")
    for d in daty:
        L=[r for r in R[d] if r["_zw"] is not None]
        sp=spearman([r["pk"] for r in L],[r["_zw"] for r in L])
        L.sort(key=lambda r:r["pk"]); n=len(L); q=[L[i*n//4:(i+1)*n//4] for i in range(4)]
        med=[S.median([r["_zw"] for r in x]) for x in q]; pos=[sum(r["_zw"]>0 for r in x)/len(x) for x in q]
        res.append(f"  {d} n={n} Spearman={sp:+.3f} | mediana zwrotu kwartyle pk (najniższy→najwyższy): "+" / ".join(f"{m*100:+.0f}%" for m in med)+" | % na plusie: "+" / ".join(f"{p*100:.0f}" for p in pos))
    # 2) zwyciezcy we wszystkich 5 datach
    by={d:{r["t"]:r for r in R[d] if r["_zw"] is not None} for d in daty}
    wspolne=set.intersection(*[set(v) for v in by.values()])
    W={t for t in wspolne if all(by[d][t]["_zw"]>0 for d in daty)}
    res.append(f"\n2) Spółki obecne we wszystkich {len(daty)} datach: {len(wspolne)}; na plusie od KAŻDEJ daty startu: {len(W)} ({len(W)/len(wspolne)*100:.0f}%)")
    res.append("   bazowo % na plusie od danej daty (wszystkie): "+", ".join(f"{d[:4]}: {sum(r['_zw']>0 for r in by[d].values())/len(by[d])*100:.0f}%" for d in daty))
    # cechy: udział wśród zwycięzców vs pozostałych (stock-daty)
    nazwy=list(cechy(by[daty[0]][next(iter(wspolne))]))
    tab=[]
    for n in nazwy:
        w=[cechy(by[d][t])[n] for t in W for d in daty]; o=[cechy(by[d][t])[n] for t in wspolne-W for d in daty]
        pw,po=sum(w)/len(w),sum(o)/len(o)
        # trwale: cecha w kazdej z 5 dat
        tw=sum(all(cechy(by[d][t])[n] for d in daty) for t in W)/len(W); to=sum(all(cechy(by[d][t])[n] for d in daty) for t in wspolne-W)/len(wspolne-W)
        se=math.sqrt(max(pw*(1-pw)/len(w)+po*(1-po)/len(o),1e-9))
        tab.append((n,pw,po,pw-po,(pw-po)/se,tw,to))
    tab.sort(key=lambda x:-x[3])
    res.append("   cecha | % wśród zwycięzców | % wśród reszty | różnica pp | z | trwale w 5/5 dat (zw. vs reszta)")
    for n,pw,po,dd,z,tw,to in tab: res.append(f"   {n:26s} {pw*100:5.1f} {po*100:5.1f} {dd*100:+6.1f} z={z:+5.1f}   {tw*100:5.1f} vs {to*100:5.1f}")
    # 3) trafnosc cech: P(plus od danej daty | cecha) vs bez
    res.append("\n3) Dla każdej daty startu: % spółek na plusie z cechą vs bez (średnia z dat; dolne/gorne = min..max po datach)")
    rows3=[]
    for n in nazwy:
        a,b,ra=[],[],[]
        for d in daty:
            ws=[(cechy(r)[n],r["_zw"]>0) for r in by[d].values()]
            ya=[p for c,p in ws if c]; yb=[p for c,p in ws if not c]
            if len(ya)<15 or len(yb)<15: continue
            a.append(sum(ya)/len(ya)); b.append(sum(yb)/len(yb)); ra.append(sum(ya)/len(ya)-sum(yb)/len(yb))
        if len(ra)==len(daty): rows3.append((n,S.mean(a),S.mean(b),S.mean(ra),min(ra),max(ra)))
    rows3.sort(key=lambda x:-x[3])
    for n,a,b,m,lo,hi in rows3: res.append(f"   {n:26s} z cechą {a*100:5.1f}% | bez {b*100:5.1f}% | różnica {m*100:+5.1f} pp (zakres po datach {lo*100:+.0f}…{hi*100:+.0f})"+("  ✔ każdy rok +" if lo>0 else "  ✖ każdy rok −" if hi<0 else ""))
    pickle.dump((W,wspolne),open(f'/tmp/claude-0/s/767302081588/scratchpad/W_{rynek}.pkl','wb'))
open('/tmp/claude-0/s/767302081588/scratchpad/r127_wynik.txt','w').write("\n".join(res)); print("\n".join(res))
