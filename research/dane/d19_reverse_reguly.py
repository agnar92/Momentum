"""Etap 136i: przeszukanie reguł 7 kryteriów, które dałyby ~108 % od końca XII 2024. Protokół: etap 136i."""
import os, itertools
HERE = os.path.dirname(os.path.abspath(__file__))
_s = open(os.path.join(HERE, 'd15_etap136d.py')).read()
exec(_s[:_s.index("CL = P.drop_duplicates")])   # F, FD, pob, ANK, U, UR, UT, SPY wymaga dalszych definicji
CL = P.drop_duplicates(['t', 'ym']).pivot(index='ym', columns='t', values='close').sort_index(); AD = P.drop_duplicates(['t', 'ym']).pivot(index='ym', columns='t', values='adj').sort_index().ffill()
MIES = list(pd.period_range('2012-01', AD.index.max(), freq='M')); DO = MIES[-1]
UR = {(r.rok, r.t): (r.cik, r.akcje) for r in U.itertuples()}; UT = {y: sorted(U[U.rok == y].t) for y in range(2012, 2027)}
# rozszerzone dane na (cik, koniec roku): 6 kryteriów osobno, zysk, wzrost 5 l, 3 l, zrealizowany 2 l
Fall = F[F.k == 'ni']; NID = {c: g.sort_values('end') for c, g in Fall.groupby('cik')}
CK2 = {}
for c in sorted(U.cik.unique()):
    g = FD.get(c)
    if g is None: continue
    for e, f in ANK.get(c, []):
        t = f + pd.Timedelta(days=5); sh = lambda n: e - pd.DateOffset(years=n)
        rev0, rev1, rev5 = pob(g, 'rev', e, t), pob(g, 'rev', sh(1), t, 25), pob(g, 'rev', sh(5), t, 25)
        ni0, ni1, ni3, ni5 = pob(g, 'ni', e, t), pob(g, 'ni', sh(1), t, 25), pob(g, 'ni', sh(3), t, 25), pob(g, 'ni', sh(5), t, 25)
        eq, dlt, dkr, ocf, cx = pob(g, 'eq', e, t), pob(g, 'dlt', e, t), pob(g, 'dkr', e, t), pob(g, 'ocf', e, t), pob(g, 'capex', e, t)
        dlug = (dlt or 0) + (dkr if dkr is not None and dkr != dlt else 0)
        k = [rev0 is not None and rev5 is not None and rev5 > 0 and rev0 / rev5 - 1 > 0.5, rev0 is not None and rev1 is not None and rev1 > 0 and rev0 / rev1 - 1 > 0.05,
             ni0 is not None and ni1 is not None and ni1 > 0 and ni0 / ni1 - 1 > 0.05, ni0 is not None and eq is not None and eq > 0 and ni0 / eq > 0.15,
             eq is not None and eq > 0 and 0 <= dlug / eq < 1, ocf is not None and cx is not None and ocf - abs(cx) > 0]
        g5 = (ni0 / ni5) ** 0.2 - 1 if ni0 is not None and ni5 is not None and ni0 > 0 and ni5 > 0 else np.nan
        g3 = (ni0 / ni3) ** (1 / 3) - 1 if ni0 is not None and ni3 is not None and ni0 > 0 and ni3 > 0 else np.nan
        gf = np.nan; gn = NID.get(c)
        if gn is not None and ni0 is not None and ni0 > 0:
            s2 = gn[(gn.end - (e + pd.DateOffset(years=2))).abs() <= pd.Timedelta(days=45)]
            if len(s2) and float(s2.iloc[0]['val']) > 0: gf = (float(s2.iloc[0]['val']) / ni0) ** 0.5 - 1
        CK2[(c, e)] = ([bool(x) for x in k], ni0 if ni0 is not None else np.nan, g5, g3, gf)
print('zestawy:', len(CK2), flush=True)
TK = sorted({t for y in UT for t in UT[y]}); TI = {t: i for i, t in enumerate(TK)}; NM = len(MIES)
K = np.zeros((6, len(TK), NM), bool); PE = np.full((len(TK), NM), np.nan); G5 = np.full((len(TK), NM), np.nan); G3 = np.full((len(TK), NM), np.nan); GF = np.full((len(TK), NM), np.nan); INU = np.zeros((len(TK), NM), bool); RET = np.full((len(TK), NM), np.nan)
for mi, m in enumerate(MIES):
    y = m.year; d = m.to_timestamp(how='end')
    for t in UT.get(y, []):
        if t not in AD.columns or pd.isna(AD.loc[m, t]): continue
        c, ak = UR[(y, t)]; ank = ANK.get(c)
        if not ank: continue
        ok = [(e, f) for e, f in ank if f <= d and e > d - pd.Timedelta(days=460)]
        if not ok: continue
        kk, ni0, g5, g3, gf = CK2[(c, max(x[0] for x in ok))]; px = CL[t].get(m) if t in CL.columns else np.nan; i = TI[t]
        INU[i, mi] = True; K[:, i, mi] = kk
        if pd.notna(px) and pd.notna(ni0) and ni0 > 0: PE[i, mi] = px * ak / ni0
        G5[i, mi], G3[i, mi], GF[i, mi] = g5, g3, gf
        if mi + 1 < NM and pd.notna(AD.loc[MIES[mi + 1], t]) and pd.notna(AD.loc[m, t]): RET[i, mi] = AD.loc[MIES[mi + 1], t] / AD.loc[m, t] - 1
print('macierze gotowe', flush=True)
_c = pd.read_csv('spy_miesieczne.csv', index_col=0); SPY = pd.Series(_c.iloc[:, 0].values, index=[pd.Period(x, 'M') for x in _c.index])
GB = {'g5': G5, 'g3': G3, 'max(g5,g3,fwd2y)': np.fmax.reduce([np.nan_to_num(G5, nan=-9), np.nan_to_num(G3, nan=-9), np.nan_to_num(GF, nan=-9)])}
GB['max(g5,g3,fwd2y)'] = np.where(GB['max(g5,g3,fwd2y)'] <= -9, np.nan, GB['max(g5,g3,fwd2y)'])
def k7(thr, basis):
    g = GB[basis]; return INU & np.isfinite(PE) & np.isfinite(g) & (g > 0) & (PE / (100 * np.where(g > 0, g, np.nan)) < thr) & (PE > 0)
idx_dec24 = MIES.index(pd.Period('2024-12', 'M')); idx_jan12 = 0
def symulacja(S, thr, basis, slack):
    A = [K[i] for i in S if i < 6]; n = np.zeros(K[0].shape, int); tot = len(S)
    for i in S: n += (K[i] if i < 6 else k7(thr, basis)).astype(int)
    wejscie, trzymaj = tot, tot - slack; hold = np.zeros(len(TK), bool); r = np.zeros(NM - 1); licz = np.zeros(NM - 1, int)
    for mi in range(NM - 1):
        hold = ((n[:, mi] >= wejscie) | (hold & (n[:, mi] >= trzymaj))) & INU[:, mi]
        rr = RET[hold, mi]; rr = rr[np.isfinite(rr)]; licz[mi] = len(rr); r[mi] = rr.mean() if len(rr) else 0.0
    return r, licz
def zwrot(r, a, b): return float(np.prod(1 + r[a:b]) - 1)
spy_m = np.array([SPY[MIES[i + 1]] / SPY[MIES[i]] - 1 for i in range(NM - 1)])
wyn = []; kryt = [1, 2, 3, 4, 5, 6, 7]
for ile in (0, 1, 2):
    for D in itertools.combinations(kryt, ile):
        S = [i - 1 for i in kryt if i not in D]
        for thr in (1, 1.5, 2, 3):
            for basis in ('g5', 'g3', 'max(g5,g3,fwd2y)'):
                if 7 in D and (thr != 1 or basis != 'g5'): continue
                for slack in (0, 1, 2):
                    r, licz = symulacja(S, thr, basis, slack)
                    wyn.append(dict(odrzucone=D, PEG_prog=thr if 7 not in D else '-', PEG_wzrost=basis if 7 not in D else '-', trzymanie=f'wejście wszystkie, trzymanie −{slack}', od_XII2024=100 * zwrot(r, idx_dec24, NM - 1),
                                    rocznie_2012_24=100 * ((np.prod(1 + r[:idx_dec24]) ** (12 / idx_dec24)) - 1), srednio_spolek_2025_26=float(np.mean(licz[idx_dec24:])), srednio_spolek_2012_24=float(np.mean(licz[:idx_dec24]))))
W = pd.DataFrame(wyn); print('reguł:', len(W), flush=True)
spy24 = 100 * ((np.prod(1 + spy_m[:idx_dec24]) ** (12 / idx_dec24)) - 1); spy25 = 100 * zwrot(spy_m, idx_dec24, NM - 1)
print('SPY 2012–24 rocznie', round(spy24, 1), ' SPY od XII 2024', round(spy25, 1), flush=True)
top = W.sort_values('od_XII2024', ascending=False)
print(top.head(25).round(1).to_string(), flush=True)
bliskie = W[(W.od_XII2024 >= 90) & (W.od_XII2024 <= 130)].sort_values('od_XII2024', ascending=False); print('reguły 90–130 %:', len(bliskie), flush=True)
out = ['# Etap 136i: reverse engineering 108,3 % — jakie reguły 7 kryteriów dają ~108 % od końca XII 2024', '', f'Indeks równych wag przestawiany co miesiąc, top 500 spółek 10-K. SPY od końca XII 2024: {spy25:.1f} %; SPY 2012–24 rocznie: {spy24:.1f} %. Przeszukano {len(W)} reguł (odrzucenie 0–2 kryteriów, próg i podstawa PEG, trzymanie).', '',
       '## 25 reguł z najwyższym zwrotem od XII 2024', '', top.head(25).round(1).to_markdown(index=False), '', f'## Reguły ze zwrotem 90–130 % od XII 2024 ({len(bliskie)})', '', bliskie.round(1).to_markdown(index=False) if len(bliskie) else 'brak', '',
       '## Reguły oryginalne (wszystkie 7 kryteriów, PEG < 1)', '', W[(W.odrzucone == ()) & (W.PEG_prog == 1)].round(1).to_markdown(index=False)]
open('../wyniki/r169_etap136i.md', 'w').write('\n'.join(out) + '\n'); print('KONIEC')
