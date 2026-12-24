import pickle,statistics as S,math,json
SP='/tmp/claude-0/s/767302081588/scratchpad/'
rows=pickle.load(open(SP+'r129.pkl','rb')); DATY=sorted({r['data'] for r in rows})
ok=lambda s:s in('ok','nd')
V={
 "A pokrycie odsetek ok":lambda r:ok(r['pokrycie_odsetek']),
 "B A + C/Z ≤ 16":lambda r:ok(r['pokrycie_odsetek']) and r.get('cz') and r['cz']<=16,
 "C B + kapitalizacja ≥ 20 mld":lambda r:ok(r['pokrycie_odsetek']) and r.get('cz') and r['cz']<=16 and r['mc_ln']>=math.log(20e9),
 "D C + stabilna marża (zm ≥ −1,6 pp)":lambda r:ok(r['pokrycie_odsetek']) and r.get('cz') and r['cz']<=16 and r['mc_ln']>=math.log(20e9) and (r.get('marza_zm') or -9)>=-0.016,
 "E C + wypłaty z FCF ok":lambda r:ok(r['pokrycie_odsetek']) and r.get('cz') and r['cz']<=16 and r['mc_ln']>=math.log(20e9) and ok(r['wyplaty_fcf']),
 "F spełnia (książka)":lambda r:r['wd']=='spelnia',
 "G krótka lista pk≥20":lambda r:r['pk']>=20,
}
def pr(x,q): x=sorted(x); return x[int(q*(len(x)-1))]
for nm,f in V.items():
    print("\n"+nm)
    for d in DATY:
        L=[r for r in rows if r['data']==d]; g=[r for r in L if f(r)]
        if not g: continue
        print(f"  {d[:4]}: n={len(g):3d} konie {sum(r['kon'] for r in g)/len(g)*100:3.0f}% (baza {sum(r['kon'] for r in L)/len(L)*100:.0f}%) | zysk co rok {sum(r['e_zysk'] for r in g)/len(g)*100:3.0f}% | plus {sum(r['e_zw']>0 for r in g)/len(g)*100:3.0f}% | CAGR med {S.median(r['e_cagr'] for r in g)*100:5.1f}% (10. pct {pr([r['e_cagr'] for r in g],.1)*100:5.1f}%) | DD med {S.median(r['e_dd'] for r in g)*100:4.0f}% (najgorszy {min(r['e_dd'] for r in g)*100:.0f}%) | wszyscy CAGR med {S.median(r['e_cagr'] for r in L)*100:.1f}%")
print("\nspółki z reguły D (2021): ")
g=[r for r in rows if r['data']=='2021-12-31' and V["D C + stabilna marża (zm ≥ −1,6 pp)"](r)]
print(", ".join(f"{r['t']}{'✓' if r['kon'] else '✗'}({r['e_cagr']*100:.0f}%)" for r in sorted(g,key=lambda r:-r['e_cagr'])))
print("sektory reguły C (łącznie):",{s:sum(1 for r in rows if V["C B + kapitalizacja ≥ 20 mld"](r) and r['sektor']==s) for s in {r['sektor'] for r in rows}})
