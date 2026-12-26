"""Etap 136b: screener 7/7 z PEG liczonym z ZREALIZOWANEGO wzrostu zysku w kolejnych 5 latach (górna granica dla prognozy analityków). Protokół: uzupełnienie etapu 136."""
import os, json, numpy as np, pandas as pd, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
rng = np.random.default_rng(136)
P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.to_datetime(P['data']).dt.to_period('M')
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['rank2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); U = U[U.rank2 <= 500]
F = pd.read_parquet('fundamenty.parquet'); F['end'] = pd.to_datetime(F['end']); F['filed'] = pd.to_datetime(F['filed'])
LISTY = {'rev': ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'SalesRevenueNet', 'SalesRevenueGoodsNet'], 'ni': ['NetIncomeLoss', 'ProfitLoss'],
         'dlt': ['LongTermDebtNoncurrent', 'LongTermDebt', 'LongTermNotesPayable'], 'dkr': ['LongTermDebtCurrent', 'DebtCurrent', 'ShortTermBorrowings'], 'eq': ['StockholdersEquity', 'StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest'], 'capex': ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets']}
F['p'] = [LISTY[k].index(t) if k in LISTY and t in LISTY[k] else 0 for k, t in zip(F.k, F.tag)]
F = F[F.k.isin(['rev', 'ni', 'dlt', 'dkr', 'eq', 'ocf', 'capex'])]; FD = {c: g for c, g in F.groupby('cik')}
def pob(g, k, end, t, tol=15):
    s = g[(g.k == k) & (g.filed <= t) & ((g.end - end).abs() <= pd.Timedelta(days=tol))]
    return None if s.empty else float(s.sort_values(['p', 'filed']).iloc[0]['val'])
rows = []
for r in U.itertuples():
    g = FD.get(r.cik)
    if g is None: continue
    t = pd.Timestamp(f'{r.rok}-01-31'); rv = g[(g.k == 'rev') & (g.filed <= t) & (g.end > t - pd.Timedelta(days=460))]
    if rv.empty: continue
    e = rv['end'].max(); sh = lambda n: e - pd.DateOffset(years=n)
    rev0, rev1, rev5 = pob(g, 'rev', e, t), pob(g, 'rev', sh(1), t, 25), pob(g, 'rev', sh(5), t, 25)
    ni0, ni1, ni5 = pob(g, 'ni', e, t), pob(g, 'ni', sh(1), t, 25), pob(g, 'ni', sh(5), t, 25)
    eq, dlt, dkr, ocf, cx = pob(g, 'eq', e, t), pob(g, 'dlt', e, t), pob(g, 'dkr', e, t), pob(g, 'ocf', e, t), pob(g, 'capex', e, t)
    dlug = (dlt or 0) + (dkr if dkr is not None and dkr != dlt else 0)
    c = {}
    c[1] = rev0 is not None and rev5 is not None and rev5 > 0 and rev0 / rev5 - 1 > 0.5
    c[2] = rev0 is not None and rev1 is not None and rev1 > 0 and rev0 / rev1 - 1 > 0.05
    c[3] = ni0 is not None and ni1 is not None and ni1 > 0 and ni0 / ni1 - 1 > 0.05
    c[4] = ni0 is not None and eq is not None and eq > 0 and ni0 / eq > 0.15
    c[5] = eq is not None and eq > 0 and 0 <= dlug / eq < 1
    c[6] = ocf is not None and cx is not None and ocf - abs(cx) > 0
    nf = g[(g.k == 'ni') & ((g.end - (e + pd.DateOffset(years=5))).abs() <= pd.Timedelta(days=45))]; nif = float(nf.sort_values(['p', 'filed']).iloc[0]['val']) if len(nf) else None
    gr5 = (nif / ni0) ** 0.2 - 1 if ni0 is not None and nif is not None and ni0 > 0 and nif > 0 else None
    c[7] = gr5 is not None and gr5 > 0 and 0 < (r.kap / ni0) / (100 * gr5) < 1
    rows.append(dict(rok=r.rok, t=r.t, cik=r.cik, **{f'k{i}': bool(v) for i, v in c.items()}))
X = pd.DataFrame(rows); X['n7'] = X[[f'k{i}' for i in range(1, 8)]].sum(1); X['p7'] = X.n7 == 7; X['p6'] = X[[f'k{i}' for i in (1, 2, 3, 4, 5, 6)]].all(axis=1)
print('próba:', X.groupby('rok').size().to_dict(), flush=True); print('spełnia 7/7:', X.groupby('rok').p7.sum().to_dict(), flush=True); print('spełnia 1–6 (bez PEG):', X.groupby('rok').p6.sum().to_dict(), flush=True)
print('odsetek spełniających każde kryterium:', {f'k{i}': round(float(X[f'k{i}'].mean()), 2) for i in range(1, 8)}, flush=True)
AP = P[P.t.isin(set(X.t))].drop_duplicates(['t', 'ym']).pivot(index='ym', columns='t', values='adj').sort_index(); DO = AP.index.max()
def zw(t, y, h):
    m0 = pd.Period(f'{y}-01', 'M'); m1 = m0 + h
    if m1 > DO or t not in AP.columns or m0 not in AP.index: return np.nan
    a, b = AP.loc[m0, t], AP.loc[:m1, t].dropna(); return b.iloc[-1] / a - 1 if pd.notna(a) and len(b) else np.nan
for h in (12, 36, 60): X[f'r{h}'] = [zw(t, y, h) for t, y in zip(X.t, X.rok)]; X[f'x{h}'] = X[f'r{h}'] - X.groupby('rok')[f'r{h}'].transform('median')
H = {12: (list(range(2012, 2019)), list(range(2019, 2026))), 36: (list(range(2012, 2019)), list(range(2019, 2024))), 60: (list(range(2012, 2017)), list(range(2017, 2022)))}
def ci(w): return np.percentile([np.mean(rng.choice(w, len(w))) for _ in range(3000)], [2.5, 97.5]) if len(w) >= 4 else (np.nan, np.nan)
def roznica(g, h, lata):
    w = []
    for y in lata:
        s = X[(X.rok == y) & X[f'x{h}'].notna()]; a, b = s[s[g]], s[~s[g]]
        if len(a) >= 3 and len(b) >= 10: w.append(100 * (a[f'x{h}'].median() - b[f'x{h}'].median()))
    return w
rowsT = []
for g, n in (('p7', 'spełnia 7/7'), ('p6', 'spełnia 6 kryteriów bez PEG')):
    r = {'grupa': n, 'śr. liczba': f"{X[X[g]].groupby('rok').size().mean():.1f}"}
    for h in (12, 36, 60):
        la = H[h][0] + H[h][1]; w = roznica(g, h, la)
        if len(w) >= 4: lo, hi = ci(w); r[f'{h} m (pp)'] = f'{np.mean(w):+.1f} [{lo:+.1f}; {hi:+.1f}] (lat: {len(w)})'; r[f'połowy {h} m'] = f"{np.mean(roznica(g, h, H[h][0])):+.1f} / {np.mean(roznica(g, h, H[h][1])):+.1f}"
        else: r[f'{h} m (pp)'] = f'za mało lat ({len(w)})'; r[f'połowy {h} m'] = '–'
    rowsT.append(r); print(r, flush=True)
SPYj = json.loads(urllib.request.urlopen(f"https://eodhd.com/api/eod/SPY.US?period=m&from=2011-12-01&api_token={os.environ['EODHD_API_KEY']}&fmt=json", timeout=60).read())
SPY = pd.Series({pd.Period(r['date'][:7], 'M'): r['adjusted_close'] for r in SPYj}); LATA = list(range(2012, 2022)); DO = pd.Period('2022-01', 'M')
def portfel(kol, limit=0.10, gotowka=True):
    wart = [1.0]; pop = set(); lc = []; inw = []
    for y in LATA:
        m0 = pd.Period(f'{y}-01', 'M'); s = X[(X.rok == y) & X[kol] & X.t.isin(AP.columns)]; tk = [t for t in s.t if pd.notna(AP.loc[m0, t])]; N = len(tk)
        lc.append(N); konc = min(pd.Period(f'{y + 1}-01', 'M'), DO); nowe = set(tk); obrot = 1.0 if not pop else (len(nowe - pop) / max(1, len(nowe)) if nowe else 1.0); pop = nowe
        w = min(limit, 1 / N) if (N and gotowka) else (1 / N if N else 0); f = N * w; inw.append(f); v = wart[-1] * (1 - 0.001 * 2 * obrot * f)
        if N: seg = AP.loc[m0:konc, tk].ffill(); ser = v * ((1 - f) + f * (seg / seg.iloc[0]).mean(axis=1))
        else: ser = pd.Series(v, index=pd.period_range(m0, konc, freq='M'))
        wart += list(ser.iloc[1:].values)
        if konc >= DO: break
    return pd.Series(wart, index=pd.period_range('2012-01', periods=len(wart), freq='M')), lc, inw
def cagr(s, a, b=None):
    x = s.loc[a:b] if b else s.loc[a:]; return (x.iloc[-1] / x.iloc[0]) ** (12 / (len(x) - 1)) - 1
P0, P1 = pd.Period('2012-01', 'M'), pd.Period('2017-01', 'M')
def linia(n, s, lc=None, inw=None): return {'portfel': n, 'rocznie 2012–21': f'{100 * cagr(s, P0, DO):.1f} %', '2012–16': f'{100 * cagr(s, P0, P1):.1f} %', '2017–21': f'{100 * cagr(s, P1, DO):.1f} %', 'obsunięcie': f"{100 * float((s / s.cummax() - 1).min()):.0f} %", 'śr. spółek': '—' if lc is None else f'{np.mean(lc):.1f}', 'zainwestowane': '—' if inw is None else f'{100 * np.mean(inw):.0f} %'}
S0 = SPY.loc[P0:DO]; S0 = S0 / S0.iloc[0]; rowsP = [linia('SPY (S&P 500)', S0)]
for kol, n, gt in (('p7', '7/7, max 10 % na spółkę, reszta w gotówce (reguła użytkownika)', True), ('p6', '6 kryteriów bez PEG, max 10 % na spółkę, reszta w gotówce', True), ('p7', '7/7 — tylko zainwestowana część (równe wagi, bez limitu)', False), ('p6', '6 bez PEG — tylko zainwestowana część (równe wagi)', False)):
    s, lc, inw = portfel(kol, gotowka=gt); rowsP.append(linia(n, s, lc, inw)); print(rowsP[-1], flush=True)
lat7 = X[X.p7].groupby('rok').t.apply(lambda s: ', '.join(s)).to_dict()
out = ['# Etap 136b: screener 7/7 z PEG z zrealizowanego wzrostu zysku (górna granica prognozy), starty 2012–2021', '', 'Top 500 spółek 10-K bez wykluczonych sektorów; fundamenty roczne PIT z SEC; styczeń 2012–2026. PEG = P/E ÷ (100 × zrealizowany CAGR zysku netto z kolejnych 5 lat) — patrzenie w przyszłość (górna granica dla prognozy).', '', '## Portfele', '', pd.DataFrame(rowsP).to_markdown(index=False), '',
       '## Test grupowy (nadwyżka mediany zwrotu spełniających vs reszta)', '', pd.DataFrame(rowsT).to_markdown(index=False), '', '## Liczba spółek spełniających 7/7 w kolejnych latach', '', str(X.groupby('rok').p7.sum().to_dict()), '', '## Składy 7/7', ''] + [f'- {y}: {v}' for y, v in lat7.items()]
open('../wyniki/r162_etap136b.md', 'w').write('\n'.join(out) + '\n'); print('KONIEC')
