"""Etap 135: rosnąca sprzedaż przez 5 lat vs następne 5 lat. Protokół: etap 135. Wymaga cechy.parquet z d08."""
import os, json, numpy as np, pandas as pd, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
rng = np.random.default_rng(135)
X = pd.read_parquet('cechy.parquet'); X = X[X.cagr5.notna() & X.pos5.notna()].copy()
P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.to_datetime(P['data']).dt.to_period('M')
AP = P[P.t.isin(set(X.t))].drop_duplicates(['t', 'ym']).pivot(index='ym', columns='t', values='adj').sort_index(); DO = AP.index.max()
def zw(t, y, h):
    m0 = pd.Period(f'{y}-01', 'M'); m1 = m0 + h
    if m1 > DO or t not in AP.columns or m0 not in AP.index: return np.nan
    a, b = AP.loc[m0, t], AP.loc[:m1, t].dropna(); return b.iloc[-1] / a - 1 if pd.notna(a) and len(b) else np.nan
for h in (12, 36, 60): X[f'r{h}'] = [zw(t, y, h) for t, y in zip(X.t, X.rok)]; X[f'x{h}'] = X[f'r{h}'] - X.groupby('rok')[f'r{h}'].transform('median')
# przyszłe przychody i zysk (bez PIT — tylko do oceny trwałości)
F = pd.read_parquet('fundamenty.parquet'); F['end'] = pd.to_datetime(F.end); F = F[F.k.isin(['rev', 'ni'])]
FD = {(c, k): g.sort_values('end') for (c, k), g in F.groupby(['cik', 'k'])}
def wart(c, k, end, tol=45):
    g = FD.get((c, k)); 
    if g is None: return np.nan
    s = g[(g.end - end).abs() <= pd.Timedelta(days=tol)]; return float(s.iloc[0]['val']) if len(s) else np.nan
X['rev0'] = [wart(c, 'rev', e) for c, e in zip(X.cik, X.e_anchor)]; X['rev5'] = [wart(c, 'rev', pd.Timestamp(e) + pd.DateOffset(years=5)) for c, e in zip(X.cik, X.e_anchor)]
X['ni0'] = [wart(c, 'ni', e) for c, e in zip(X.cik, X.e_anchor)]; X['ni5'] = [wart(c, 'ni', pd.Timestamp(e) + pd.DateOffset(years=5)) for c, e in zip(X.cik, X.e_anchor)]
X['f_cagr'] = (X.rev5 / X.rev0) ** 0.2 - 1; X['ni_wyzszy'] = np.where(X.ni0.notna() & X.ni5.notna(), (X.ni5 > X.ni0).astype(float), np.nan)
X['A'] = X.pos5 == 5; X['B'] = X.pos5 >= 4; X['C'] = X.cagr5 >= 0.10; X['D'] = (X.pos5 == 5) & (X.cagr5 >= 0.10)
NAZ = {'A': 'przychody rosły w 5 z 5 lat', 'B': 'przychody rosły w ≥ 4 z 5 lat', 'C': 'CAGR przychodów 5 l ≥ 10 %', 'D': '5 z 5 lat i CAGR ≥ 10 %'}
H = {12: (list(range(2012, 2019)), list(range(2019, 2026))), 36: (list(range(2012, 2019)), list(range(2019, 2024))), 60: (list(range(2012, 2017)), list(range(2017, 2022)))}
def ci(w): return np.percentile([np.mean(rng.choice(w, len(w))) for _ in range(3000)], [2.5, 97.5]) if len(w) >= 4 else (np.nan, np.nan)
def roznica(g, h, lata, kol):
    w = []
    for y in lata:
        s = X[(X.rok == y) & X[kol].notna()]
        a, b = s[s[g]], s[~s[g]]
        if len(a) >= 5 and len(b) >= 10: w.append(100 * (a[kol].median() - b[kol].median()))
    return w
rows = []
for g, n in NAZ.items():
    r = {'grupa': n, 'śr. liczba': f"{X[X[g]].groupby('rok').size().mean():.0f}", 'udział': f"{100 * X[g].mean():.0f} %"}
    for h in (12, 36, 60):
        la = H[h][0] + H[h][1]; w = roznica(g, h, la, f'x{h}'); lo, hi = ci(w); w1, w2 = roznica(g, h, H[h][0], f'x{h}'), roznica(g, h, H[h][1], f'x{h}')
        r[f'{h} m (pp)'] = f'{np.mean(w):+.1f} [{lo:+.1f}; {hi:+.1f}]'; r[f'połowy {h} m'] = f'{np.mean(w1):+.1f} / {np.mean(w2):+.1f}'
    r['wynik 60 m'] = 'działa' if (lambda w, w1, w2: ci(w)[0] > 0 and np.mean(w1) > 0 and np.mean(w2) > 0)(roznica(g, 60, H[60][0] + H[60][1], 'x60'), roznica(g, 60, H[60][0], 'x60'), roznica(g, 60, H[60][1], 'x60')) else 'nie potwierdzone'
    rows.append(r); print(r, flush=True)
# IC
rowsI = []
for h in (12, 36, 60):
    w = []
    for y in H[h][0] + H[h][1]:
        q = X[(X.rok == y) & X[f'r{h}'].notna()]
        if len(q) >= 40: w.append(q['cagr5'].corr(q[f'r{h}'], method='spearman'))
    lo, hi = ci(w); rowsI.append({'horyzont': f'{h} mies.', 'IC CAGR przychodów 5 l': f'{np.mean(w):+.3f} [{lo:+.3f}; {hi:+.3f}]'}); print(rowsI[-1], flush=True)
# trwałość
rowsT = []
for g, n in NAZ.items():
    a, b = X[X[g] & X.f_cagr.notna()], X[~X[g] & X.f_cagr.notna()]
    rowsT.append({'grupa': n, 'mediana CAGR przychodów kolejnych 5 l: grupa / reszta': f'{100 * a.f_cagr.median():.1f} % / {100 * b.f_cagr.median():.1f} %', 'zysk netto po 5 l wyższy: grupa / reszta': f"{100 * X[X[g]].ni_wyzszy.mean():.0f} % / {100 * X[~X[g]].ni_wyzszy.mean():.0f} %", 'obs.': f'{len(a)} / {len(b)}'}); print(rowsT[-1], flush=True)
# portfele
SPYj = json.loads(urllib.request.urlopen(f"https://eodhd.com/api/eod/SPY.US?period=m&from=2011-12-01&api_token={os.environ['EODHD_API_KEY']}&fmt=json", timeout=60).read())
SPY = pd.Series({pd.Period(r['date'][:7], 'M'): r['adjusted_close'] for r in SPYj}); LATA = list(range(2012, 2027))
def portfel(kol):
    wart_ = [1.0]; pop = set(); lc = []
    for y in LATA:
        m0 = pd.Period(f'{y}-01', 'M'); s = X[(X.rok == y) & X.t.isin(AP.columns)]; s = s[s[kol]] if kol != 'wszystkie' else s
        tk = [t for t in s.t if pd.notna(AP.loc[m0, t])]; lc.append(len(tk)); konc = min(pd.Period(f'{y + 1}-01', 'M'), DO)
        nowe = set(tk); obrot = 1.0 if not pop else (len(nowe - pop) / max(1, len(nowe)) if nowe else 1.0); pop = nowe; v = wart_[-1] * (1 - 0.001 * 2 * obrot)
        if tk: seg = AP.loc[m0:konc, tk].ffill(); ser = (seg / seg.iloc[0]).mean(axis=1) * v
        else: ser = SPY.loc[m0:konc] / SPY[m0] * v
        wart_ += list(ser.iloc[1:].values)
        if konc >= DO: break
    return pd.Series(wart_, index=pd.period_range('2012-01', periods=len(wart_), freq='M')), lc
def cagr(s, a, b=None):
    x = s.loc[a:b] if b else s.loc[a:]; return (x.iloc[-1] / x.iloc[0]) ** (12 / (len(x) - 1)) - 1
P0, P1 = pd.Period('2012-01', 'M'), pd.Period('2019-01', 'M')
def linia(n, s, lc=None): return {'portfel': n, 'rocznie 2012–26': f'{100 * cagr(s, P0):.1f} %', '2012–18': f'{100 * cagr(s, P0, P1):.1f} %', '2019–26': f'{100 * cagr(s, P1):.1f} %', 'obsunięcie': f"{100 * float((s / s.cummax() - 1).min()):.0f} %", 'śr. spółek': '—' if lc is None else f'{np.mean(lc):.0f}'}
S0 = SPY.loc[P0:DO]; S0 = S0 / S0.iloc[0]; rowsP = [linia('SPY (S&P 500)', S0)]
for k, n in (('wszystkie', 'wszystkie z danymi, równe wagi'), ('A', NAZ['A']), ('D', NAZ['D']), ('C', NAZ['C'])):
    s, lc = portfel(k); rowsP.append(linia(n, s, lc)); print(rowsP[-1], flush=True)
out = ['# Etap 135: czy rosnąca sprzedaż przez 5 lat daje dobre wyniki w kolejnych 5 latach', '', 'Top 500 spółek 10-K bez wykluczonych sektorów; przychody roczne PIT z SEC; starty w styczniu 2012–2021 (60 m), 2012–2023 (36 m), 2012–2025 (12 m); nadwyżka mediany zwrotu grupy nad resztą (pp), bootstrap po latach startu.', '',
       '## Grupy vs reszta (nadwyżka mediany zwrotu)', '', pd.DataFrame(rows).to_markdown(index=False), '', '## IC CAGR przychodów 5 l', '', pd.DataFrame(rowsI).to_markdown(index=False), '', '## Trwałość (przyszłe przychody i zysk)', '', pd.DataFrame(rowsT).to_markdown(index=False), '',
       '## Portfele równych wag (przegląd w styczniu, koszt 0,1 %)', '', pd.DataFrame(rowsP).to_markdown(index=False)]
open('../wyniki/r160_etap135.md', 'w').write('\n'.join(out) + '\n'); print('KONIEC')
