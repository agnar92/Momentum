"""Etap 134: nasza jakość (Q = średni percentyl cech Siła/Buffett) na odbudowanych danych. Protokół: etap 134."""
import os, json, numpy as np, pandas as pd, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
rng = np.random.default_rng(134)
P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.to_datetime(P['data']).dt.to_period('M')
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['rank2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); U = U[U.rank2 <= 500]
F = pd.read_parquet('fundamenty.parquet')
PR = {'rev': ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'SalesRevenueNet', 'SalesRevenueGoodsNet']}
def prio(r):
    return {'ni': ['NetIncomeLoss', 'ProfitLoss'], **PR}.get(r.k, [r.tag]).index(r.tag) if r.k in ('ni', 'rev') else 0
F['end'] = pd.to_datetime(F['end']); F['filed'] = pd.to_datetime(F['filed'])
LISTY = {'rev': PR['rev'], 'ni': ['NetIncomeLoss', 'ProfitLoss'], 'koszt': ['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold'], 'cash': ['CashAndCashEquivalentsAtCarryingValue', 'CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents'],
         'inw': ['ShortTermInvestments', 'MarketableSecuritiesCurrent', 'AvailableForSaleSecuritiesDebtSecuritiesCurrent'], 'dlt': ['LongTermDebtNoncurrent', 'LongTermDebt', 'LongTermNotesPayable'], 'dkr': ['LongTermDebtCurrent', 'DebtCurrent', 'ShortTermBorrowings'], 'sm': ['SellingAndMarketingExpense', 'SellingExpense'], 'capex': ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets']}
F['p'] = [LISTY[k].index(t) if k in LISTY and t in LISTY[k] else 0 for k, t in zip(F.k, F.tag)]
F = F.sort_values(['cik', 'k', 'end', 'p', 'filed'])
FD = {c: g for c, g in F.groupby('cik')}
def pobierz(g, k, end, t, tol=12):
    s = g[(g.k == k) & (g.filed <= t) & ((g.end - end).abs() <= pd.Timedelta(days=tol))]
    return None if s.empty else float(s.sort_values(['p', 'filed']).iloc[0]['val'])
rows = []
for r in U.itertuples():
    g = FD.get(r.cik)
    if g is None: continue
    t = pd.Timestamp(f'{r.rok}-01-31'); rv = g[(g.k == 'rev') & (g.filed <= t) & (g.end > t - pd.Timedelta(days=460))]
    if rv.empty: continue
    e = rv['end'].max(); rev = pobierz(g, 'rev', e, t)
    if not rev or rev <= 0: continue
    gp = pobierz(g, 'gp', e, t)
    if gp is None:
        ko = pobierz(g, 'koszt', e, t); gp = rev - ko if ko is not None else None
    sga = pobierz(g, 'sga', e, t)
    if sga is None:
        sm, ga = pobierz(g, 'sm', e, t), pobierz(g, 'ga', e, t); sga = (sm or 0) + (ga or 0) if (sm is not None or ga is not None) else None
    ocf, cx, ni = pobierz(g, 'ocf', e, t), pobierz(g, 'capex', e, t), pobierz(g, 'ni', e, t)
    cash = (pobierz(g, 'cash', e, t) or 0) + (pobierz(g, 'inw', e, t) or 0); dlt, dkr = pobierz(g, 'dlt', e, t), pobierz(g, 'dkr', e, t)
    dlug = (dlt or 0) + (dkr if dkr is not None and dkr != dlt else 0)
    revs = [pobierz(g, 'rev', e - pd.DateOffset(years=n), t, 20) for n in range(6)]
    gr = [revs[i] / revs[i + 1] - 1 for i in range(5) if revs[i] and revs[i + 1]]
    rows.append(dict(rok=r.rok, t=r.t, cik=r.cik, kap=r.kap, nm=ni / rev if ni is not None else np.nan, gm=gp / rev if gp is not None else np.nan, sga_gp=sga / gp if sga is not None and gp and gp > 0 else np.nan,
                     fcf_m=(ocf - abs(cx)) / rev if ocf is not None and cx is not None else np.nan, ltd_ni=(dlug / ni if ni and ni > 0 else (99.0 if ni is not None else np.nan)) if (dlt is not None or dkr is not None) or ni is not None else np.nan,
                     nc_mc=(cash - dlug) / r.kap if (cash or dlug) else np.nan, capex_ni=abs(cx) / ni if cx is not None and ni and ni > 0 else (99.0 if cx is not None and ni is not None else np.nan), lata10=sum(1 for x in gr if x > 0.10) if len(gr) >= 4 else np.nan, pos5=sum(1 for x in gr if x > 0) if len(gr) == 5 else np.nan, cagr5=(revs[0] / revs[5]) ** 0.2 - 1 if revs[0] and revs[5] and revs[5] > 0 else np.nan, e_anchor=e))
X = pd.DataFrame(rows); X.to_parquet('cechy.parquet', index=False); print('wiersze z fundamentami:', len(X), X.groupby('rok').size().to_dict(), flush=True)
CE = {'SG&A ÷ zysk brutto (mniej = lepiej)': ('sga_gp', -1), 'marża FCF': ('fcf_m', 1), 'marża netto': ('nm', 1), 'marża brutto': ('gm', 1), 'gotówka netto ÷ kapitalizacja': ('nc_mc', 1), 'capex ÷ zysk netto (mniej = lepiej)': ('capex_ni', -1)}
for n, (c, k) in CE.items(): X['p_' + c] = X.groupby('rok')[c].rank(pct=True) if k == 1 else 1 - X.groupby('rok')[c].rank(pct=True)
pc = [f'p_{c}' for c, k in CE.values()]; X['n'] = X[pc].notna().sum(1); X['Q'] = np.where(X['n'] >= 3, (X[pc].sum(1) + 0.5 * (len(pc) - X['n'])) / len(pc), np.nan)
X['bf'] = (X.nm > 0.20) & (X.ltd_ni <= 4) & (X.sga_gp < 0.30)
# zwroty
AP = P[P.t.isin(set(X.t))].drop_duplicates(['t', 'ym']).pivot(index='ym', columns='t', values='adj').sort_index(); DO = AP.index.max()
def zw(t, y, h):
    m0 = pd.Period(f'{y}-01', 'M'); m1 = m0 + h
    if m1 > DO or t not in AP.columns or m0 not in AP.index: return np.nan
    a, b = AP.loc[m0, t], AP.loc[:m1, t].dropna(); return b.iloc[-1] / a - 1 if pd.notna(a) and len(b) else np.nan
for h in (12, 36, 60): X[f'r{h}'] = [zw(t, y, h) for t, y in zip(X.t, X.rok)]; X[f'x{h}'] = X[f'r{h}'] - X.groupby('rok')[f'r{h}'].transform('median')
def ic(col, h, lata, mask=None):
    w = []
    for y in lata:
        s = X[(X.rok == y) & X[col].notna() & X[f'r{h}'].notna()]
        if mask is not None: s = s[mask[s.index]]
        if len(s) >= 40: w.append(s[col].corr(s[f'r{h}'], method='spearman'))
    return w
def ci(w): return np.percentile([np.mean(rng.choice(w, len(w))) for _ in range(3000)], [2.5, 97.5]) if len(w) >= 4 else (np.nan, np.nan)
H = {12: (list(range(2012, 2019)), list(range(2019, 2026))), 36: (list(range(2012, 2019)), list(range(2019, 2024))), 60: (list(range(2012, 2017)), list(range(2017, 2022)))}
def spread(col, h, lata, q=0.8):
    w = []
    for y in lata:
        s = X[(X.rok == y) & X[col].notna() & X[f'x{h}'].notna()]
        if len(s) >= 40: c = s[col].quantile(q); w.append(100 * (s[s[col] >= c][f'x{h}'].median() - s[s[col] < c][f'x{h}'].median()))
    return w
rowsI = []
for nm, col in [('Q — wynik jakości (6 cech)', 'Q')] + [(n, 'p_' + c) for n, (c, k) in CE.items()] + [('lata przychodów > 10 % (z 5)', 'lata10')]:
    r = {'cecha': nm}
    for h in (12, 36, 60):
        la = H[h][0] + H[h][1]; w = ic(col, h, la); lo, hi = ci(w); w1, w2 = ic(col, h, H[h][0]), ic(col, h, H[h][1]); sp = spread(col, h, la)
        r[f'IC {h} m'] = f'{np.mean(w):+.3f} [{lo:+.3f}; {hi:+.3f}]'; r[f'połowy {h} m'] = f'{np.mean(w1):+.3f} / {np.mean(w2):+.3f}'; r[f'góra 1/5 − reszta {h} m (pp)'] = f'{np.mean(sp):+.1f}'
    rowsI.append(r); print(r, flush=True)
rowsB = []
for h in (12, 36, 60):
    la = H[h][0] + H[h][1]; w = []
    for y in la:
        s = X[(X.rok == y) & X[f'x{h}'].notna() & X.nm.notna() & X.sga_gp.notna() & X.ltd_ni.notna()]
        if s.bf.sum() >= 3 and (~s.bf).sum() >= 10: w.append(100 * (s[s.bf][f'x{h}'].median() - s[~s.bf][f'x{h}'].median()))
    lo, hi = ci(w); h1 = [v for v, y in zip(w, [y for y in la]) if False]
    rowsB.append({'horyzont': f'{h} mies.', 'znacznik 🏰 − reszta (pp)': f'{np.mean(w):+.1f} [{lo:+.1f}; {hi:+.1f}]', 'lat z 🏰': len(w), 'śr. liczba 🏰': f"{X[X.bf].groupby('rok').size().mean():.0f}"}); print(rowsB[-1], flush=True)
# portfele
SPYj = json.loads(urllib.request.urlopen(f"https://eodhd.com/api/eod/SPY.US?period=m&from=2011-12-01&api_token={os.environ['EODHD_API_KEY']}&fmt=json", timeout=60).read())
SPY = pd.Series({pd.Period(r['date'][:7], 'M'): r['adjusted_close'] for r in SPYj}); LATA = list(range(2012, 2027))
def lista(y, k):
    s = X[(X.rok == y) & X.Q.notna() & X.t.isin(AP.columns)]; s = s[[pd.notna(AP.loc[pd.Period(f'{y}-01', 'M'), t]) for t in s.t]]
    return {'wszystkie': s, 'Q20': s.nlargest(20, 'Q'), 'Q100': s.nlargest(100, 'Q'), 'bf': s[s.bf]}[k].t.tolist()
def portfel(k):
    wart = [1.0]; pop = set(); lc = []
    for y in LATA:
        m0 = pd.Period(f'{y}-01', 'M'); tk = lista(y, k); lc.append(len(tk)); konc = min(pd.Period(f'{y + 1}-01', 'M'), DO)
        nowe = set(tk); obrot = 1.0 if not pop else (len(nowe - pop) / max(1, len(nowe)) if nowe else 1.0); pop = nowe; v = wart[-1] * (1 - 0.001 * 2 * obrot)
        seg = AP.loc[m0:konc, tk].ffill() if tk else None
        ser = (seg / seg.iloc[0]).mean(axis=1) * v if tk else SPY.loc[m0:konc] / SPY[m0] * v
        wart += list(ser.iloc[1:].values)
        if konc >= DO: break
    idx = pd.period_range('2012-01', periods=len(wart), freq='M'); return pd.Series(wart, index=idx), lc
def cagr(s, a, b=None):
    x = s.loc[a:b] if b else s.loc[a:]; return (x.iloc[-1] / x.iloc[0]) ** (12 / (len(x) - 1)) - 1
P0, P1 = pd.Period('2012-01', 'M'), pd.Period('2019-01', 'M')
def linia(n, s, lc=None): return {'portfel': n, 'rocznie 2012–26': f'{100 * cagr(s, P0):.1f} %', '2012–18': f'{100 * cagr(s, P0, P1):.1f} %', '2019–26': f'{100 * cagr(s, P1):.1f} %', 'obsunięcie': f"{100 * float((s / s.cummax() - 1).min()):.0f} %", 'śr. spółek': '—' if lc is None else f'{np.mean(lc):.0f}'}
S0 = SPY.loc[P0:DO]; S0 = S0 / S0.iloc[0]; rowsP = [linia('SPY (S&P 500)', S0)]
for k, n in (('wszystkie', 'wszystkie z top 500 (z danymi), równe wagi'), ('Q20', 'top 20 po Q'), ('Q100', 'górna 1/5 po Q (100 spółek)'), ('bf', 'znacznik 🏰 (3 klucze Buffetta)')):
    s, lc = portfel(k); rowsP.append(linia(n, s, lc)); print(rowsP[-1], flush=True)
out = ['# Etap 134: nasza jakość na odbudowanych danych', '', 'Top 500 spółek 10-K bez wykluczonych sektorów, fundamenty PIT z SEC (złożono ≤ 31 stycznia), styczeń 2012–2026; połowy: 60 m 2012–16 / 2017–21, 36 m 2012–18 / 2019–23, 12 m 2012–18 / 2019–25.', '', '## IC (Spearman) i górna 1/5 − reszta (nadwyżka mediany)', '', pd.DataFrame(rowsI).to_markdown(index=False), '',
       '## Znacznik 🏰 vs reszta', '', pd.DataFrame(rowsB).to_markdown(index=False), '', '## Portfele (przegląd w styczniu, równe wagi, koszt 0,1 %)', '', pd.DataFrame(rowsP).to_markdown(index=False)]
open('../wyniki/r159_etap134.md', 'w').write('\n'.join(out) + '\n'); print('KONIEC')
