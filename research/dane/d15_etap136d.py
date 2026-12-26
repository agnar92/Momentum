"""Etap 136d: screener 7/7 z regułą użytkownika w wersji miesięcznej (wejście 7/7, trzymanie ≥ 6/7). Protokół: etap 136d."""
import os, json, numpy as np, pandas as pd, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.to_datetime(P['data']).dt.to_period('M')
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['rank2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); U = U[U.rank2 <= 500]
F = pd.read_parquet('fundamenty.parquet'); F['end'] = pd.to_datetime(F['end']); F['filed'] = pd.to_datetime(F['filed'])
LISTY = {'rev': ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'SalesRevenueNet', 'SalesRevenueGoodsNet'], 'ni': ['NetIncomeLoss', 'ProfitLoss'],
         'dlt': ['LongTermDebtNoncurrent', 'LongTermDebt', 'LongTermNotesPayable'], 'dkr': ['LongTermDebtCurrent', 'DebtCurrent', 'ShortTermBorrowings'], 'eq': ['StockholdersEquity', 'StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest']}
F['p'] = [LISTY[k].index(t) if k in LISTY and t in LISTY[k] else 0 for k, t in zip(F.k, F.tag)]
F = F[F.k.isin(['rev', 'ni', 'dlt', 'dkr', 'eq', 'ocf', 'capex'])]; FD = {c: g for c, g in F.groupby('cik')}
def pob(g, k, end, t, tol=15):
    s = g[(g.k == k) & (g.filed <= t) & ((g.end - end).abs() <= pd.Timedelta(days=tol))]
    return None if s.empty else float(s.sort_values(['p', 'filed']).iloc[0]['val'])
# oceny kryteriów 1–6 i dane do PEG dla każdego (cik, koniec roku obrotowego), PIT w dniu pierwszego złożenia przychodów
CK = {}; ANK = {}
for c in sorted(U.cik.unique()):
    g = FD.get(c)
    if g is None: continue
    rv = g[g.k == 'rev'].groupby('end')['filed'].min().sort_index(); ANK[c] = [(e, f) for e, f in rv.items()]
    for e, f in ANK[c]:
        t = f + pd.Timedelta(days=5); sh = lambda n: e - pd.DateOffset(years=n)
        rev0, rev1, rev5 = pob(g, 'rev', e, t), pob(g, 'rev', sh(1), t, 25), pob(g, 'rev', sh(5), t, 25)
        ni0, ni1, ni5 = pob(g, 'ni', e, t), pob(g, 'ni', sh(1), t, 25), pob(g, 'ni', sh(5), t, 25)
        eq, dlt, dkr, ocf, cx = pob(g, 'eq', e, t), pob(g, 'dlt', e, t), pob(g, 'dkr', e, t), pob(g, 'ocf', e, t), pob(g, 'capex', e, t)
        dlug = (dlt or 0) + (dkr if dkr is not None and dkr != dlt else 0)
        k = [rev0 is not None and rev5 is not None and rev5 > 0 and rev0 / rev5 - 1 > 0.5, rev0 is not None and rev1 is not None and rev1 > 0 and rev0 / rev1 - 1 > 0.05,
             ni0 is not None and ni1 is not None and ni1 > 0 and ni0 / ni1 - 1 > 0.05, ni0 is not None and eq is not None and eq > 0 and ni0 / eq > 0.15,
             eq is not None and eq > 0 and 0 <= dlug / eq < 1, ocf is not None and cx is not None and ocf - abs(cx) > 0]
        gr5 = (ni0 / ni5) ** 0.2 - 1 if ni0 is not None and ni5 is not None and ni0 > 0 and ni5 > 0 else None
        CK[(c, e)] = (sum(bool(x) for x in k), ni0, gr5)
print('ocenione roczne zestawy:', len(CK), flush=True)
CL = P.drop_duplicates(['t', 'ym']).pivot(index='ym', columns='t', values='close').sort_index(); AD = P.drop_duplicates(['t', 'ym']).pivot(index='ym', columns='t', values='adj').sort_index().ffill()
MIES = [m for m in pd.period_range('2012-01', AD.index.max(), freq='M')]; DO = MIES[-1]
UR = {(r.rok, r.t): (r.cik, r.akcje) for r in U.itertuples()}; UT = {y: sorted(U[U.rok == y].t) for y in range(2012, 2027)}
def status(y, t, m):
    c, ak = UR[(y, t)]; ank = ANK.get(c)
    if not ank: return None
    d = m.to_timestamp(how='end'); ok = [(e, f) for e, f in ank if f <= d and e > d - pd.Timedelta(days=460)]
    if not ok: return None
    e = max(x[0] for x in ok); n6, ni0, gr5 = CK[(c, e)]; px = CL[t].get(m) if t in CL.columns else None
    k7 = bool(gr5 is not None and gr5 > 0 and ni0 is not None and ni0 > 0 and px is not None and pd.notna(px) and 0 < (px * ak / ni0) / (100 * gr5) < 1)
    return n6 + (1 if k7 else 0)
SPYj = json.loads(urllib.request.urlopen(f"https://eodhd.com/api/eod/SPY.US?period=m&from=2011-12-01&api_token={os.environ['EODHD_API_KEY']}&fmt=json", timeout=60).read())
SPY = pd.Series({pd.Period(r['date'][:7], 'M'): r['adjusted_close'] for r in SPYj})
def symuluj(wejscie, trzymaj, limit=0.10):
    wart = {MIES[0]: 1.0}; hold = set(); poz = {}; lista_n = {}
    for i, m in enumerate(MIES[:-1]):
        y = m.year; st = {t: status(y, t, m) for t in UT.get(y, []) if t in AD.columns and pd.notna(AD.loc[m, t])}
        nowe = {t for t in hold if st.get(t) is not None and st[t] >= trzymaj} | {t for t, v in st.items() if v is not None and v >= wejscie}
        N = len(nowe); w = min(limit, 1 / N) if N else 0; f = N * w; obrot = len(nowe ^ hold) / max(1, len(nowe | hold)) if (nowe or hold) else 0
        nxt = MIES[i + 1]
        if N: r = float(np.mean([AD.loc[nxt, t] / AD.loc[m, t] - 1 for t in nowe]))
        else: r = 0.0
        wart[nxt] = wart[m] * (1 - 0.001 * obrot * (f if f else 0.1)) * (1 + f * r); hold = nowe; poz[m] = N
    return pd.Series(wart), poz
def cagr(s, a, b=None):
    x = s.loc[a:b] if b else s.loc[a:]; return (x.iloc[-1] / x.iloc[0]) ** (12 / (len(x) - 1)) - 1
P0, P1, P25 = pd.Period('2012-01', 'M'), pd.Period('2019-01', 'M'), pd.Period('2024-12', 'M')
S0 = SPY.loc[P0:DO]; S0 = S0 / S0.iloc[0]
def linia(n, s, poz=None):
    return {'portfel': n, 'rocznie 2012–26': f'{100 * cagr(s, P0):.1f} %', '2012–18': f'{100 * cagr(s, P0, P1):.1f} %', '2019–26': f'{100 * cagr(s, P1):.1f} %', 'obsunięcie': f"{100 * float((s / s.cummax() - 1).min()):.0f} %", 'śr. pozycji': '—' if poz is None else f'{np.mean(list(poz.values())):.1f}',
            'od końca XII 2024': f'{100 * (s.loc[DO] / s.loc[P25] - 1):+.1f} %', 'pozycji XI 2026': '—' if poz is None else str(poz[MIES[-2]]) + ' (przegląd X 2026)'}
rows = [linia('SPY (S&P 500)', S0)]; wyn = {}
for n, we, tr in (('A: wejście 7/7, trzymanie ≥ 6/7 (reguła użytkownika, przegląd miesięczny, PEG z historii)', 7, 6), ('dla porównania: wejście ≥ 6/7, trzymanie ≥ 6/7', 6, 6), ('dla porównania: co miesiąc od nowa 7/7', 7, 7)):
    s, poz = symuluj(we, tr); wyn[n] = (s, poz); rows.append(linia(n, s, poz)); print(rows[-1], flush=True)
sA, pA = wyn[list(wyn)[0]]
print('liczba pozycji A na koniec roku:', {str(m): pA[m] for m in MIES[:-1] if m.month == 12 or m == MIES[-2]}, flush=True)
out = ['# Etap 136d: reguła użytkownika (wejście 7/7, trzymanie ≥ 6/7), przegląd miesięczny', '', 'Top 500 spółek 10-K bez wykluczonych sektorów; fundamenty PIT z SEC; PEG z historii 5 l (brak prognoz); max 10 % na spółkę; koszt 0,1 %.', '', pd.DataFrame(rows).to_markdown(index=False), '', 'Liczba pozycji A na koniec roku: ' + str({str(m): pA[m] for m in MIES[:-1] if m.month == 12 or m == MIES[-2]})]
open('../wyniki/r164_etap136d.md', 'w').write('\n'.join(out) + '\n'); print('KONIEC')
