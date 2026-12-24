import pickle,statistics as S,math,json
SP='/tmp/claude-0/s/767302081588/scratchpad/'
rows=pickle.load(open(SP+'r129.pkl','rb')); DATY=sorted({r['data'] for r in rows})
ok=lambda s:s in('ok','nd')
V={
 "1 C/Z ≤ 17,4":lambda r:r.get('cz') and r['cz']<=17.4,
 "2 C/Z ≤ 17,4 + marża netto ok":lambda r:r.get('cz') and r['cz']<=17.4 and r['marza_netto']=='ok',
 "3 (2) + stabilny EBIT (odch. wzrostów ≤ 24 pp)":lambda r:r.get('cz') and r['cz']<=17.4 and r['marza_netto']=='ok' and (r.get('ebit_std') is not None and r['ebit_std']<=0.236),
 "4 (3) + wzrost przychodów ≤ 4,7 %/rok":lambda r:r.get('cz') and r['cz']<=17.4 and r['marza_netto']=='ok' and (r.get('ebit_std') is not None and r['ebit_std']<=0.236) and (r.get('rev_cagr') is not None and r['rev_cagr']<=0.0466),
 "5 C/Z ≤ 17,4 + marża EBIT ≥ 17 % + stabilna marża (odch. ≤ 2,5 pp)":lambda r:r.get('cz') and r['cz']<=17.4 and (r.get('marza_ebit') or 0)>=0.17 and (r.get('marza_std') if r.get('marza_std') is not None else 9)<=0.0245,
 "6 spełnia (książka)":lambda r:r['wd']=='spelnia',
}
def pr(x,q): x=sorted(x); return x[int(q*(len(x)-1))]
for nm,f in V.items():
    print("\n"+nm)
    for d in DATY:
        L=[r for r in rows if r['data']==d]; g=[r for r in L if f(r)]
        if not g: continue
        print(f"  {d[:4]}: n={len(g):3d} konie {sum(r['kon'] for r in g)/len(g)*100:3.0f}% (baza {sum(r['kon'] for r in L)/len(L)*100:.0f}%) | zysk co rok {sum(r['e_zysk'] for r in g)/len(g)*100:3.0f}% | plus {sum(r['e_zw']>0 for r in g)/len(g)*100:3.0f}% | CAGR med {S.median(r['e_cagr'] for r in g)*100:5.1f}% (10. pct {pr([r['e_cagr'] for r in g],.1)*100:5.1f}%) | DD med {S.median(r['e_dd'] for r in g)*100:4.0f}% (najgorszy {min(r['e_dd'] for r in g)*100:.0f}%) | wszyscy CAGR med {S.median(r['e_cagr'] for r in L)*100:.1f}%")

for nm in ("3 (2) + stabilny EBIT (odch. wzrostów ≤ 24 pp)","5 C/Z ≤ 17,4 + marża EBIT ≥ 17 % + stabilna marża (odch. ≤ 2,5 pp)"):
    f=V[nm]; print("\n",nm)
    for d in ("2021-12-31","2023-12-31"):
        g=[r for r in rows if r['data']==d and f(r)]; print(" ",d[:4],len(g),", ".join(f"{r['t']}{'✓' if r['kon'] else '✗'}" for r in sorted(g,key=lambda r:-r['e_cagr'])))
    print("  sektory:",{s2:sum(1 for r in rows if f(r) and r['sektor']==s2) for s2 in sorted({r['sektor'] or '-' for r in rows})})
