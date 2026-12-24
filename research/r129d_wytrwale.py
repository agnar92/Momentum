import pickle,itertools,statistics as S,math
SP='/tmp/claude-0/s/767302081588/scratchpad/'
rows=[r for r in pickle.load(open(SP+'r129.pkl','rb')) if r['sektor']!='Financial']; DATY=sorted({r['data'] for r in rows})
ok=lambda s:s=='ok'
STAT=["sk_przych","sk_ebit","sk_dyw","h_przych","h_ebit","h_dzwignia","h_kurs","sz_dowozi","sz_przewart"]+["zysk_gotowka","cfo_rosnie","fcf","dlug_kapital","plynnosc","wyplaty_fcf","roce","zysk_lata","fcf_lata","marza_netto","marza_fcf","naleznosci","sbc","pokrycie_odsetek","dlug_netto_ebit","dlug_krotki","przejecia"]
NUM=["rev_cagr","rev_min","rev_std","rev_ost","marza_ebit","marza_zm","marza_min","marza_std","ebit_min","ebit_std","rev","ebit","wyp","cz","mc_ln","pk","ret12","ret3","vol52","dd3","od_max","sma"]
# warunki binarne: statusy ok, numeryczne: progi = tercyle liczone na wszystkich datach łącznie
war={}
for n in STAT: war[n+"=ok"]=lambda r,n=n:ok(r.get(n))
war["wycena_tania"]=lambda r:r['et'] in('bardzo_tanio','atrakcyjnie'); war["wycena_nie_droga"]=lambda r:r['et'] not in('drogo','raczej_drogo'); war["spelnia"]=lambda r:r['wd']=='spelnia'
for n in NUM:
    v=sorted(r[n] for r in rows if r.get(n) is not None)
    if len(v)<100: print("brak danych:",n,len(v)); continue
    for q,nm in ((1/3,'dol'),(2/3,'gora')):
        t=v[int(len(v)*q)]
        war[f"{n}<={t:.3g}"]=lambda r,n=n,t=t:r.get(n) is not None and r[n]<=t
        war[f"{n}>={t:.3g}"]=lambda r,n=n,t=t:r.get(n) is not None and r[n]>=t
base={d:S.mean(r['kon'] for r in rows if r['data']==d) for d in DATY}
print("baza:",{d[:4]:f"{b*100:.0f}%" for d,b in base.items()})
def lift(f,sel=None):
    out=[]
    for d in DATY:
        L=[r for r in rows if r['data']==d]; g=[r for r in L if f(r)]
        out.append((len(g),(S.mean(r['kon'] for r in g) if g else None)))
    return out
tab=[]
for n,f in war.items():
    o=lift(f)
    if any(x[0]<25 for x in o): continue
    dl=[(x[1]-base[d]) for x,d in zip(o,DATY)]
    tab.append((min(dl),S.mean(dl),n,o,dl))
tab.sort(key=lambda x:-x[0])
print("\n== pojedyncze warunki, trwale lepsze od bazy w KAŻDEJ z 3 dat (sortowane po najgorszej dacie) ==")
for mn,me,n,o,dl in tab[:25]: print(f"  {n:28s} "+" | ".join(f"{d[:4]}: n={x[0]} {x[1]*100:.0f}% ({dd*100:+.0f})" for d,x,dd in zip(DATY,o,dl)))
print("\n== trwale GORSZE ==")
for mn,me,n,o,dl in sorted(tab,key=lambda x:max(x[4]))[:10]: print(f"  {n:28s} "+" | ".join(f"{d[:4]}: n={x[0]} {x[1]*100:.0f}% ({dd*100:+.0f})" for d,x,dd in zip(DATY,o,dl)))
# kombinacje: zachłannie do 4 warunków, odkrycie na 2 datach (precyzja ≥, wsparcie ≥30), walidacja na trzeciej
def prec(f,ds):
    g=[r for r in rows if r['data'] in ds and f(r)]
    return len(g),(S.mean(r['kon'] for r in g) if g else 0)
kand=[n for mn,me,n,o,dl in tab[:60]]
def szukaj(ds,minn=30):
    best=[]
    # beam search
    beam=[((),lambda r:True)]
    for glebokosc in range(4):
        nowe=[]
        for nm,f in beam:
            for n in kand:
                if n in nm: continue
                g=lambda r,f=f,n=n:f(r) and war[n](r)
                c,p=prec(g,ds)
                if c>=minn: nowe.append((p,nm+(n,),g))
        nowe.sort(key=lambda x:-x[0]); beam=[(nm,g) for p,nm,g in nowe[:40]]; best+= [(p,nm,g) for p,nm,g in nowe[:5]]
    return best
print("\n== KOMBINACJE: odkrycie na dwóch datach, walidacja na trzeciej ==")
for val in DATY:
    ds=[d for d in DATY if d!=val]
    best=szukaj(ds); best.sort(key=lambda x:-x[0]); seen=set()
    print(f"\nodkrycie {', '.join(d[:4] for d in ds)} → walidacja {val[:4]} (baza {base[val]*100:.0f}%)")
    k=0
    for p,nm,g in best:
        if nm in seen: continue
        seen.add(nm); c,_=prec(g,ds); cv,pv=prec(g,[val])
        print(f"  odkr {p*100:.0f}% (n={c}) | walid {pv*100:.0f}% (n={cv}) | "+" + ".join(nm)); k+=1
        if k>=6: break
