"""Etap 136i (wersja TTM): kryteria liczone z danych kwartalnych (TTM, 10-Q), przeszukanie reguł dających ~108 % od końca XII 2024. Protokół: etap 136i."""
import os, itertools, json, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.to_datetime(P['data']).dt.to_period('M')
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['rank2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); U = U[U.rank2 <= 500]
Q = pd.read_parquet('fundamenty_q.parquet'); Q['end'] = pd.to_datetime(Q['end']); Q['filed'] = pd.to_datetime(Q['filed']); Q['start'] = pd.to_datetime(Q['start'])
LISTY = {'rev': ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'SalesRevenueNet', 'SalesRevenueGoodsNet'], 'ni': ['NetIncomeLoss', 'ProfitLoss'],
         'dlt': ['LongTermDebtNoncurrent', 'LongTermDebt', 'LongTermNotesPayable'], 'dkr': ['LongTermDebtCurrent', 'DebtCurrent', 'ShortTermBorrowings'], 'eq': ['StockholdersEquity', 'StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest'], 'capex': ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets']}
Q['p'] = [LISTY[k].index(t) if k in LISTY and t in LISTY[k] else 0 for k, t in zip(Q.k, Q.tag)]
Q = Q.sort_values(['cik', 'k', 'start', 'end', 'p', 'filed']).drop_duplicates(['cik', 'k', 'start', 'end'])   # najlepszy tag, najwcześniej złożony
D1 = pd.Timedelta(days=1)
def blisko(dct, e, tol=15):
    """dct: {end: (val, avail)} -> wartość o końcu najbliższym e (±tol dni)"""
    best = None
    for k, v in dct.items():
        d = abs((k - e).days)
        if d <= tol and (best is None or d < best[0]): best = (d, v)
    return None if best is None else best[1]
def ttm_dict(g):
    """g: fakty przepływowe jednego (cik, k) -> {koniec okresu: (TTM, data dostępności)}"""
    fy = {r.end: (r.val, r.filed) for r in g[g.dlugosc >= 350].itertuples()}; out = dict(fy)
    for r in g[g.dlugosc < 350].itertuples():
        e = r.end; cand = [x for x in fy if 0 < (e - x).days <= 300]
        if not cand: continue
        fe = max(cand); fy_prev = [x for x in fy if abs((x - (fe - pd.DateOffset(years=1))).days) <= 20]
        if not fy_prev: continue
        prev = g[(g.dlugosc == r.dlugosc) & ((g.end - (e - pd.DateOffset(years=1))).abs() <= pd.Timedelta(days=12)) & ((g.start - (fy_prev[0] + D1)).abs() <= pd.Timedelta(days=12))]
        if prev.empty or abs((r.start - (fe + D1)).days) > 12: continue
        out[e] = (fy[fe][0] + r.val - float(prev.iloc[0]['val']), max(fy[fe][1], r.filed, prev.iloc[0]['filed']))
    return out
TT = {}; INS = {}
for (c, k), g in Q.groupby(['cik', 'k']):
    if k in ('dlt', 'dkr', 'eq'): INS[(c, k)] = {r.end: (r.val, r.filed) for r in g.itertuples()}
    else: TT[(c, k)] = ttm_dict(g)
print('TTM słowniki:', len(TT), flush=True)
REC = {}   # (cik, e) -> (kryteria[6], ni0, g1, g3, g5, avail)
for c in sorted(U.cik.unique()):
    rev, ni = TT.get((c, 'rev')), TT.get((c, 'ni'))
    if not rev or not ni: continue
    ocf, cx = TT.get((c, 'ocf'), {}), TT.get((c, 'capex'), {})
    for e, (rev0, av0) in rev.items():
        if e not in ni: continue
        ni0, avn = ni[e]; sh = lambda n: e - pd.DateOffset(years=n)
        rv1, rv5 = blisko(rev, sh(1)), blisko(rev, sh(5)); n1, n3, n5 = blisko(ni, sh(1)), blisko(ni, sh(3)), blisko(ni, sh(5))
        eq = blisko(INS.get((c, 'eq'), {}), e); dlt = blisko(INS.get((c, 'dlt'), {}), e); dkr = blisko(INS.get((c, 'dkr'), {}), e); o = blisko(ocf, e); x = blisko(cx, e)
        eqv = eq[0] if eq else None; dlug = (dlt[0] if dlt else 0) + (dkr[0] if dkr and (not dlt or dkr[0] != dlt[0]) else 0)
        rv1v, rv5v, n1v, n3v, n5v = (v[0] if v else None for v in (rv1, rv5, n1, n3, n5))
        k = [rv5v is not None and rv5v > 0 and rev0 / rv5v - 1 > 0.5, rv1v is not None and rv1v > 0 and rev0 / rv1v - 1 > 0.05, n1v is not None and n1v > 0 and ni0 / n1v - 1 > 0.05,
             eqv is not None and eqv > 0 and ni0 / eqv > 0.15, eqv is not None and eqv > 0 and 0 <= dlug / eqv < 1, o is not None and x is not None and o[0] - abs(x[0]) > 0]
        g1 = ni0 / n1v - 1 if n1v is not None and n1v > 0 and ni0 > 0 else np.nan
        g3 = (ni0 / n3v) ** (1 / 3) - 1 if n3v is not None and n3v > 0 and ni0 > 0 else np.nan
        g5 = (ni0 / n5v) ** 0.2 - 1 if n5v is not None and n5v > 0 and ni0 > 0 else np.nan
        REC[(c, e)] = ([bool(z) for z in k], ni0, g1, g3, g5, max(av0, avn))
print('rekordy TTM:', len(REC), flush=True)
ANK = {}
for (c, e), r in REC.items(): ANK.setdefault(c, []).append((e, r[5]))
CL = P.drop_duplicates(['t', 'ym']).pivot(index='ym', columns='t', values='close').sort_index(); AD = P.drop_duplicates(['t', 'ym']).pivot(index='ym', columns='t', values='adj').sort_index().ffill()
MIES = list(pd.period_range('2012-01', AD.index.max(), freq='M')); NM = len(MIES)
UR = {(r.rok, r.t): (r.cik, r.akcje) for r in U.itertuples()}; UT = {y: sorted(U[U.rok == y].t) for y in range(2012, 2027)}
TK = sorted({t for y in UT for t in UT[y]}); TI = {t: i for i, t in enumerate(TK)}
K = np.zeros((6, len(TK), NM), bool); PE = np.full((len(TK), NM), np.nan); G1 = np.full((len(TK), NM), np.nan); G3 = G1.copy(); G5 = G1.copy(); INU = np.zeros((len(TK), NM), bool); RET = np.full((len(TK), NM), np.nan)
for mi, m in enumerate(MIES):
    y = m.year; d = m.to_timestamp(how='end')
    for t in UT.get(y, []):
        if t not in AD.columns or pd.isna(AD.loc[m, t]): continue
        c, ak = UR[(y, t)]; ank = ANK.get(c)
        if not ank: continue
        ok = [(e, f) for e, f in ank if f <= d and e > d - pd.Timedelta(days=200)]
        if not ok: continue
        kk, ni0, g1, g3, g5, _ = REC[(c, max(x[0] for x in ok))]; px = CL[t].get(m) if t in CL.columns else np.nan; i = TI[t]
        INU[i, mi] = True; K[:, i, mi] = kk
        if pd.notna(px) and ni0 > 0: PE[i, mi] = px * ak / ni0
        G1[i, mi], G3[i, mi], G5[i, mi] = g1, g3, g5
        if mi + 1 < NM and pd.notna(AD.loc[MIES[mi + 1], t]): RET[i, mi] = AD.loc[MIES[mi + 1], t] / AD.loc[m, t] - 1
print('macierze gotowe; pokrycie:', int(INU.sum(0)[-12:].mean()), 'spółek/mies. w ostatnim roku', flush=True)
_c = pd.read_csv('spy_miesieczne.csv', index_col=0); SPY = pd.Series(_c.iloc[:, 0].values, index=[pd.Period(x, 'M') for x in _c.index])
mx = np.fmax.reduce([np.nan_to_num(G1, nan=-9), np.nan_to_num(G3, nan=-9), np.nan_to_num(G5, nan=-9)]); mx = np.where(mx <= -9, np.nan, mx)
GB = {'g5': G5, 'g3': G3, 'g1': G1, 'max(g1,g3,g5)': mx}
def k7(thr, basis):
    g = GB[basis]; return INU & np.isfinite(PE) & np.isfinite(g) & (g > 0) & (PE > 0) & (PE / (100 * np.where(g > 0, g, np.nan)) < thr)
idx_dec24 = MIES.index(pd.Period('2024-12', 'M'))
def symulacja(S, thr, basis, slack):
    n = np.zeros(K[0].shape, int)
    for i in S: n += (K[i] if i < 6 else k7(thr, basis)).astype(int)
    tot = len(S); hold = np.zeros(len(TK), bool); r = np.zeros(NM - 1); licz = np.zeros(NM - 1, int)
    for mi in range(NM - 1):
        hold = ((n[:, mi] >= tot) | (hold & (n[:, mi] >= tot - slack))) & INU[:, mi]
        rr = RET[hold, mi]; rr = rr[np.isfinite(rr)]; licz[mi] = len(rr); r[mi] = rr.mean() if len(rr) else 0.0
    return r, licz
zwrot = lambda r, a, b: float(np.prod(1 + r[a:b]) - 1)
spy_m = np.array([SPY[MIES[i + 1]] / SPY[MIES[i]] - 1 for i in range(NM - 1)]); spy24 = 100 * (np.prod(1 + spy_m[:idx_dec24]) ** (12 / idx_dec24) - 1); spy25 = 100 * zwrot(spy_m, idx_dec24, NM - 1)
wyn = []
for ile in (0, 1, 2):
    for Dr in itertools.combinations(range(1, 8), ile):
        S = [i - 1 for i in range(1, 8) if i not in Dr]
        for thr in (1, 1.5, 2, 3):
            for basis in ('g5', 'g3', 'g1', 'max(g1,g3,g5)'):
                if 7 in Dr and (thr != 1 or basis != 'g5'): continue
                for slack in (0, 1, 2):
                    r, licz = symulacja(S, thr, basis, slack)
                    wyn.append(dict(odrzucone=Dr, PEG_prog=thr if 7 not in Dr else '-', PEG_wzrost=basis if 7 not in Dr else '-', trzymanie=f'−{slack}', od_XII2024=100 * zwrot(r, idx_dec24, NM - 1), rocznie_2012_24=100 * (np.prod(1 + r[:idx_dec24]) ** (12 / idx_dec24) - 1),
                                    h1_2012_18=100 * (np.prod(1 + r[:84]) ** (12 / 84) - 1), h2_2019_24=100 * (np.prod(1 + r[84:idx_dec24]) ** (12 / (idx_dec24 - 84)) - 1), spolek_2025_26=float(np.mean(licz[idx_dec24:])), spolek_2012_24=float(np.mean(licz[:idx_dec24]))))
W = pd.DataFrame(wyn); top = W.sort_values('od_XII2024', ascending=False); print('reguł:', len(W), ' SPY 2012–24 rocznie', round(spy24, 1), ' SPY od XII 2024', round(spy25, 1), flush=True)
print(top.head(20).round(1).to_string(), flush=True)
bl = W[(W.od_XII2024 >= 90) & (W.od_XII2024 <= 130)].sort_values('od_XII2024', ascending=False); print('reguły 90–130 %:', len(bl), flush=True)
orig = W[(W.odrzucone == ()) & (W.PEG_prog == 1)]; print(orig.round(1).to_string(), flush=True)
out = ['# Etap 136i: reverse engineering 108,3 % z danymi kwartalnymi (TTM)', '', f'Indeks równych wag przestawiany co miesiąc, top 500 spółek 10-K, kryteria z TTM (10-Q). SPY od końca XII 2024: {spy25:.1f} %; SPY 2012–24 rocznie: {spy24:.1f} %. Przeszukano {len(W)} reguł.', '', '## 25 reguł z najwyższym zwrotem od XII 2024', '', top.head(25).round(1).to_markdown(index=False), '', f'## Reguły 90–130 % od XII 2024 ({len(bl)})', '', bl.round(1).to_markdown(index=False) if len(bl) else 'brak', '', '## Reguły z wszystkimi 7 kryteriami, PEG < 1', '', orig.round(1).to_markdown(index=False)]
open('../wyniki/r170_etap136i_ttm.md', 'w').write('\n'.join(out) + '\n'); print('KONIEC')
