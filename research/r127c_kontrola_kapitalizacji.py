import pickle, math, itertools, statistics as S, sys
sys.path.insert(0,'/home/user/Momentum'); sys.path.insert(0,'/tmp/claude-0/s/767302081588/scratchpad')
exec(open('/tmp/claude-0/s/767302081588/scratchpad/r127b.py').read().split("res=[]")[0])   # cechy, spearman, P
res=[]
def z2(pw,nw,po,no):
    se=math.sqrt(max(pw*(1-pw)/nw+po*(1-po)/no,1e-9)); return (pw-po)/se
for rynek in ("USA","GPW"):
    R=P[rynek]; daty=sorted(R)
    by={d:{r["t"]:r for r in R[d] if r["_zw"] is not None and r["sk"][2]=="ok"} for d in daty}   # tylko spółki już wtedy powyżej progu kapitalizacji
    wsp=set.intersection(*[set(v) for v in by.values()])
    W={t for t in wsp if all(by[d][t]["_zw"]>0 for d in daty)}
    res.append(f"\n===== {rynek}: tylko spółki z kapitalizacją ≥ progu już w danym dniu (usuwa efekt „urosła do progu”) =====")
    res.append(f"obecne w 5 datach i ≥ progu we wszystkich: {len(wsp)}; na plusie od każdej daty: {len(W)} ({len(W)/len(wsp)*100:.0f}%)")
    res.append("bazowo % na plusie: "+", ".join(f"{d[:4]}: {sum(r['_zw']>0 for r in by[d].values())/len(by[d])*100:.0f}% (n={len(by[d])})" for d in daty))
    for d in daty:
        L=list(by[d].values()); res.append(f"  Spearman pk↔zwrot {d[:4]}: {spearman([r['pk'] for r in L],[r['_zw'] for r in L]):+.3f}")
    F={(t,d):cechy(by[d][t]) for t in wsp for d in daty}
    nazwy=[n for n in cechy(by[daty[0]][next(iter(wsp))]) if n not in ("skaner_kapitalizacja","spr_dlug_krotki","spr_przejecia")]
    tab=[]
    for n in nazwy:
        w=[F[t,d][n] for t in W for d in daty]; o=[F[t,d][n] for t in wsp-W for d in daty]
        pw,po=sum(w)/len(w),sum(o)/len(o)
        tw=sum(all(F[t,d][n] for d in daty) for t in W)/len(W); to=sum(all(F[t,d][n] for d in daty) for t in wsp-W)/len(wsp-W)
        tab.append((n,pw,po,pw-po,z2(pw,len(w),po,len(o)),tw,to))
    tab.sort(key=lambda x:-x[3])
    res.append("cecha | wśród zwycięzców | wśród reszty | różnica | z | trwale 5/5 dat (zw. vs reszta)")
    for n,pw,po,dd,z,tw,to in tab: res.append(f"  {n:26s} {pw*100:5.1f} {po*100:5.1f} {dd*100:+6.1f} z={z:+5.1f}   {tw*100:5.1f} vs {to*100:5.1f}")
    # per-date P(plus|cecha)
    res.append("\n% na plusie z cechą vs bez (po filtrze kapitalizacji):")
    rows3=[]
    for n in nazwy:
        a,b,ra=[],[],[]
        for d in daty:
            ws=[(cechy(r)[n],r["_zw"]>0) for r in by[d].values()]
            ya=[p for c,p in ws if c]; yb=[p for c,p in ws if not c]
            if len(ya)<15 or len(yb)<15: break
            a.append(sum(ya)/len(ya)); b.append(sum(yb)/len(yb)); ra.append(a[-1]-b[-1])
        if len(ra)==len(daty): rows3.append((n,S.mean(a),S.mean(b),S.mean(ra),min(ra),max(ra)))
    rows3.sort(key=lambda x:-x[3])
    for n,a,b,m,lo,hi in rows3: res.append(f"  {n:26s} {a*100:5.1f}% vs {b*100:5.1f}% | {m*100:+5.1f} pp ({lo*100:+.0f}…{hi*100:+.0f})"+(" ✔5/5" if lo>0 else " ✖5/5" if hi<0 else ""))
    # kombinacje: pary/trójki z cech, które mają dodatnią różnicę
    kand=[n for n,*_ in rows3[:12]]
    res.append(f"\nKombinacje (2–3 cechy z 12 najlepszych) — odsetek spółek na plusie od KAŻDEJ z 5 dat, gdy w dniu 2021-12-31 spełniały kombinację (n ≥ 15); baza {len(W)/len(wsp)*100:.0f}%")
    d0=daty[0]; out=[]
    for k in (1,2,3):
        for c in itertools.combinations(kand,k):
            g=[t for t in wsp if all(cechy(by[d0][t])[n] for n in c)]
            if len(g)<15: continue
            gw=sum(t in W for t in g)/len(g); out.append((gw,len(g),c))
    out.sort(key=lambda x:(-x[0],-x[1]))
    for gw,n,c in out[:12]: res.append(f"  {gw*100:5.1f}% (n={n}) "+" + ".join(c))
    # walidacja: reguła z 2021 → te same warunki na dacie 2023: P(plus od 2023)
    res.append("  walidacja (te same reguły, cechy z dnia 2023-12-31 → zwrot od 2023 do dziś; baza = % na plusie wszystkich w 2023):")
    d2=daty[2]; b2=sum(r['_zw']>0 for r in by[d2].values())/len(by[d2])
    for gw,n,c in out[:6]:
        g=[r for r in by[d2].values() if all(cechy(r)[x] for x in c)]
        if len(g)>=10: res.append(f"    n={len(g)} na plusie {sum(r['_zw']>0 for r in g)/len(g)*100:.0f}% (baza {b2*100:.0f}%), mediana zwrotu {S.median([r['_zw'] for r in g])*100:+.0f}% vs wszyscy {S.median([r['_zw'] for r in by[d2].values()])*100:+.0f}% | "+" + ".join(c))
open('/tmp/claude-0/s/767302081588/scratchpad/r127_wynik2.txt','w').write("\n".join(res)); print("\n".join(res))
