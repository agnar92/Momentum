"""Etap 141: compounder wg Terry'ego Smitha (ROCE >= 25 % przez 5 lat, przychody rosły 5/5, OCF >= zysk operacyjny). Protokół: etap 141."""
import os, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
rng = np.random.default_rng(143)
X = pd.read_parquet('cechy.parquet')[['rok', 't', 'cik', 'kap', 'e_anchor']].dropna(subset=['e_anchor']).copy()
F = pd.concat([pd.read_parquet('fundamenty.parquet'), pd.read_parquet('fundamenty_roce.parquet')]); F = F[F.k.isin(['rev', 'ocf', 'oper', 'akt', 'zkr', 'capex', 'ni', 'eq', 'dlt', 'dkr', 'cash'])].copy()
F['end'] = pd.to_datetime(F.end); F['filed'] = pd.to_datetime(F.filed)
PR = ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'SalesRevenueNet', 'SalesRevenueGoodsNet']
F['p'] = [PR.index(t) if k == 'rev' and t in PR else 0 for k, t in zip(F.k, F.tag)]
FD = {c: g.sort_values(['p', 'filed']) for c, g in F.groupby('cik')}
def wart(g, k, end, t, tol=20):
    s = g[(g.k == k) & (g.filed <= t) & ((g.end - end).abs() <= pd.Timedelta(days=tol))]
    return np.nan if s.empty else float(s.iloc[0]['val'])
SP = pd.read_parquet('splity.parquet'); SP['data'] = pd.to_datetime(SP['data'])
SPD = {t: g.sort_values('data') for t, g in SP.groupby('t')}
U = pd.read_parquet('uniwersum.parquet'); UA = U.set_index(['t', 'rok'])['akcje'].to_dict()
DV = pd.read_parquet('dywidendy.parquet'); DV['data'] = pd.to_datetime(DV['data']); DV = DV[DV.wartosc > 0]; DVY = set(zip(DV.t, DV.data.dt.year))
def split_po(t, d0, d1):
    g = SPD.get(t); 
    if g is None: return 1.0
    return float(g[(g.data > d0) & (g.data <= d1)].mnoznik.prod())
rows = []
for r in X.itertuples():
    g = FD.get(r.cik)
    if g is None: continue
    t = pd.Timestamp(f'{r.rok}-01-31'); e = pd.Timestamp(r.e_anchor)
    ends = [e - pd.DateOffset(years=n) for n in range(6)]
    rev = [wart(g, 'rev', x, t) for x in ends]; op = [wart(g, 'oper', x, t) for x in ends]
    s0, s5 = UA.get((r.t, r.rok)), UA.get((r.t, r.rok - 5))
    sh = np.nan
    if s0 and s5 and s5 > 0:
        # akcje sprzed 5 lat doprowadzone do dzisiejszej bazy splitów
        sh = s0 / (s5 * split_po(r.t, pd.Timestamp(f'{r.rok - 5}-01-31'), pd.Timestamp(f'{r.rok}-01-31')))
    okr = np.isfinite(rev[0]) and np.isfinite(rev[5]) and rev[5] > 0 and rev[0] > 0
    oko = np.isfinite(op[0]) and np.isfinite(op[5]) and op[5] > 0 and op[0] > 0
    cr = (rev[0] / rev[5]) ** 0.2 - 1 if okr else np.nan; co = (op[0] / op[5]) ** 0.2 - 1 if oko else np.nan
    gs = (sh ** 0.2 - 1) if np.isfinite(sh) and sh > 0 else np.nan     # roczna zmiana liczby akcji
    cr_ps = (1 + cr) / (1 + gs) - 1 if np.isfinite(cr) and np.isfinite(gs) else np.nan
    co_ps = (1 + co) / (1 + gs) - 1 if np.isfinite(co) and np.isfinite(gs) else np.nan
    reg = float(all(np.isfinite(rev)) and all(np.isfinite(op)) and all(rev[i] > rev[i + 1] and op[i] > op[i + 1] for i in range(5))) if all(np.isfinite(rev)) and all(np.isfinite(op)) else np.nan
    dyw = float(all((r.t, r.rok - k) in DVY for k in range(1, 5)))
    ak = [wart(g, 'akt', x, t, 12) for x in ends[:5]]; zk = [wart(g, 'zkr', x, t, 12) for x in ends[:5]]; oc = [wart(g, 'ocf', x, t) for x in ends[:5]]
    roce = [o / (a - z) if all(np.isfinite([o, a, z])) and a - z > 0 else np.nan for o, a, z in zip(op[:5], ak, zk)]
    roce_min = min(roce) if np.isfinite(roce).all() else np.nan
    rost5 = float(all(np.isfinite(rev)) and all(rev[i] > rev[i + 1] for i in range(5))) if all(np.isfinite(rev)) else np.nan
    ocf_pt = float(sum(oc) >= sum(o * (1 - (0.35 if x.year <= 2017 else 0.21)) for o, x in zip(op[:5], ends[:5]))) if np.isfinite(oc).all() and np.isfinite(op[:5]).all() else np.nan
    ni6=[wart(g,'ni',x,t) for x in ends]; eq6=[wart(g,'eq',x,t) for x in ends]
    dl=[np.nan_to_num(wart(g,'dlt',x,t)) + np.nan_to_num(wart(g,'dkr',x,t)) for x in ends]; ch=[np.nan_to_num(wart(g,'cash',x,t)) for x in ends]
    roe=[n/e if np.isfinite(n) and np.isfinite(e) and e>0 else np.nan for n,e in zip(ni6,eq6)]
    ic=[e+d-c for e,d,c in zip(eq6,dl,ch)]; roic=[o*0.79/i if np.isfinite(o) and np.isfinite(i) and i>0 else np.nan for o,i in zip(op,ic)]
    r1=float(roe[0]>=0.15) if np.isfinite(roe[0]) else np.nan
    r5=float(all(v>=0.15 for v in roe[:5])) if np.isfinite(roe[:5]).all() else np.nan
    ru=float(roe[0]>=roe[3]) if np.isfinite(roe[0]) and np.isfinite(roe[3]) else np.nan
    i1=float(roic[0]>=0.15) if np.isfinite(roic[0]) else np.nan
    i5=float(all(v>=0.15 for v in roic[:5])) if np.isfinite(roic[:5]).all() else np.nan
    rows.append(dict(r1=r1,r5=r5,ru=ru,i1=i1,i5=i5,rok=r.rok, t=r.t, cik=r.cik, kap=r.kap, cr=cr, co=co, cr_ps=cr_ps, co_ps=co_ps, reg=reg, dyw=dyw, roce_min=roce_min, rost5=rost5, ocf_pt=ocf_pt))
X = pd.DataFrame(rows); print('pokrycie EBIT CAGR:', X.co.notna().groupby(X.rok).mean().round(2).to_dict(), flush=True); print('pokrycie na akcję:', X.co_ps.notna().groupby(X.rok).mean().round(2).to_dict(), flush=True)
P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.to_datetime(P['data']).dt.to_period('M')
AP = P[P.t.isin(set(X.t))].drop_duplicates(['t', 'ym']).pivot(index='ym', columns='t', values='adj').sort_index(); DO = AP.index.max()
_c = pd.read_csv('spy_miesieczne.csv', index_col=0); SPY = pd.Series(_c.iloc[:, 0].values, index=[pd.Period(x, 'M') for x in _c.index])
def zw(t, y, h):
    m0 = pd.Period(f'{y}-01', 'M'); m1 = m0 + h
    if m1 > DO or t not in AP.columns or m0 not in AP.index: return np.nan
    a, b = AP.loc[m0, t], AP.loc[:m1, t].dropna(); return b.iloc[-1] / a - 1 if pd.notna(a) and len(b) else np.nan
for h in (12, 36, 60): X[f'r{h}'] = [zw(t, y, h) for t, y in zip(X.t, X.rok)]; X[f'x{h}'] = X[f'r{h}'] - X.groupby('rok')[f'r{h}'].transform('median')
X['W'] = X.co_ps.notna()
# trend ceny
PXm = AP
def trend(t, y):
    m0 = pd.Period(f'{y}-01', 'M')
    if t not in PXm.columns or m0 not in PXm.index: return np.nan
    s = PXm[t].dropna(); s = s[:m0]
    if len(s) < 37: return np.nan
    p0 = s.iloc[-1]; p36 = s.iloc[-37]; mx = s.iloc[-12:].max()
    return float(p0 > p36 and p0 >= 0.7 * mx)
CE = pd.read_parquet('cechy.parquet')[['rok', 't', 'nm', 'ltd_ni', 'sga_gp']]; X = X.merge(CE, on=['rok', 't'], how='left'); X['zamek'] = (X.nm > 0.20) & (X.ltd_ni <= 4) & (X.sga_gp < 0.30)
X['trend'] = [trend(t, y) for t, y in zip(X.t, X.rok)]
X['K'] = (X.cr_ps >= 0.07) & (X.co_ps >= 0.07) & (X.dyw == 1)
X['S1'] = X.roce_min >= 0.25; X['S2'] = X.rost5 == 1; X['S3'] = X.ocf_pt == 1
X['KS1'] = X.K & X.S1; X['KS12'] = X.KS1 & X.S2; X['PELNA'] = X.KS12 & X.S3; X['KZ'] = X.K & X.zamek; X['KS1Z'] = X.KS1 & X.zamek; X['PELNAZ'] = X.PELNA & X.zamek; X['K20'] = X.K & (X.roce_min >= 0.20); X['S123'] = X.S1 & X.S2 & X.S3
NAZ = {'K': 'K: skaner z książki (rev i EBIT/akcję ≥ 7 %, dywidenda 4 l)', 'K20': 'K + ROCE ≥ 20 % (5 l)', 'KS1': 'K + ROCE ≥ 25 % (5 l)', 'KS12': 'K + ROCE 25 % + przychody 5/5', 'PELNA': 'PEŁNA: K + ROCE + przychody 5/5 + OCF po podatku', 'KZ': 'K + 🏰', 'KS1Z': 'K + ROCE 25 % + 🏰', 'PELNAZ': 'PEŁNA + 🏰', 'S123': 'sam Smith (S1+S2+S3) w tym samym oknie'}

rng=np.random.default_rng(147)
X=X[(X.rok>=2017)&(X.rok<=2021)&X.W].copy()
print('pokrycie ROE5/ROIC5:',X.r5.notna().mean().round(2),X.i5.notna().mean().round(2),'#',int((X.r1==1).sum()),int((X.r5==1).sum()),int((X.ru==1).sum()),int((X.i1==1).sum()),int((X.i5==1).sum()))
def czas(t,y):
    m0=pd.Period(f'{y}-01','M')
    if t not in AP.columns or m0 not in AP.index: return np.nan,False
    w=AP.loc[m0:,t].dropna()
    if not len(w) or w.index[0]!=m0: return np.nan,False
    w=w/w.iloc[0]; i=np.where(w.values>=2)[0]
    return (float((w.index[i[0]]-m0).n),True) if len(i) else (float((w.index[-1]-m0).n),False)
r=[czas(t,y) for t,y in zip(X.t,X.rok)]; X['m']=[a for a,b in r]; X['pod']=[b for a,b in r]; X=X[X.m.notna()].copy()
X['d']=(X.pod&(X.m<=60)).astype(float); X['k60']=[zw(t,y,60)+1 for t,y in zip(X.t,X.rok)]
def km(m,e):
    d=pd.DataFrame(dict(m=m,e=e)).sort_values('m'); n=len(d); S=1.0
    for mm,g in d.groupby('m'):
        S*=1-g.e.sum()/n; n-=len(g)
        if S<=0.5: return mm/12
    return np.nan
R1=X.r1==1;R5=X.r5==1;RU=X.ru==1;I1=X.i1==1;I5=X.i5==1
G={'wszystkie z danymi':X.d.notna(),'ROE ≥ 15 % (ost. rok)':R1,'ROE ≥ 15 % w 5 latach':R5,'ROE rośnie (≥ sprzed 3 l)':RU,'ROIC ≥ 15 % (ost. rok)':I1,'ROIC ≥ 15 % w 5 latach':I5,
'K: książka':X.K,'K + ROE 15 %':X.K&R1,'K + ROE 5 l':X.K&R5,'K + ROE rośnie':X.K&RU,'K + ROIC 15 %':X.K&I1,
'S1: ROCE ≥ 25 %':X.S1,'S1 + ROE 15 %':X.S1&R1,'S1 + ROE 5 l':X.S1&R5,'S1 + ROE rośnie':X.S1&RU,'S1 + ROIC 15 %':X.S1&I1,'S1 + ROIC 5 l':X.S1&I5,
'K + ROCE 25 %':X.KS1,'K + ROCE + ROE 15 %':X.KS1&R1,'K + ROCE + ROE rośnie':X.KS1&RU,'K + ROCE + ROIC 15 %':X.KS1&I1,
'S123: pełny Smith':X.S123,'S123 + ROE 15 %':X.S123&R1,'S123 + ROE rośnie':X.S123&RU,'S123 + ROIC 15 %':X.S123&I1,
'PEŁNA':X.PELNA,'PEŁNA + ROE 15 %':X.PELNA&R1,'PEŁNA + ROE rośnie':X.PELNA&RU,'PEŁNA + ROIC 15 %':X.PELNA&I1}
tot=X.d.sum()
out=['# Etap 147: ROE, ROIC, rosnące ROE jako dodatkowe filtry','',f'Starty I 2017–2021, {len(X)} obserwacji, bazowo podwoiło {X.d.mean()*100:.0f} %.','','| metoda | śr. spółek/rok | % podwojeń w 60 m | przewaga nad resztą pp [CI] | mediana KM (lata) | % straty po 5 l | zasięg |','|---|---|---|---|---|---|---|']
for n,mk in G.items():
    mk=mk.fillna(False); d=X[mk]; rest=X[~mk]
    if len(d)<10: out.append(f'| {n} | {len(d)/5:.1f} | za mało | | | | |'); continue
    ra=(d.groupby('rok').d.mean()-rest.groupby('rok').d.mean()).dropna()
    if len(ra)>=3:
        bs=[ra.sample(len(ra),replace=True,random_state=int(rng.integers(1e9))).mean() for _ in range(2000)]; lo,hi=np.percentile(bs,[2.5,97.5]); pp=f'{100*ra.mean():+.0f} [{100*lo:+.0f}; {100*hi:+.0f}]'
    else: pp=''
    out.append(f'| {n} | {len(d)/5:.1f} | {d.d.mean()*100:.0f} % | {pp} | {km(d.m,d.pod):.1f} | {(d.k60<1).mean()*100:.0f} % | {d.d.sum()/tot*100:.0f} % |')
open('../wyniki/r185_etap147.md','w').write('\n'.join(out)); print('\n'.join(out))
