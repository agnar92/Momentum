"""Etap 141: compounder wg Terry'ego Smitha (ROCE >= 25 % przez 5 lat, przychody rosły 5/5, OCF >= zysk operacyjny). Protokół: etap 141."""
import os, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
rng = np.random.default_rng(141)
X = pd.read_parquet('cechy.parquet')[['rok', 't', 'cik', 'kap', 'e_anchor']].dropna(subset=['e_anchor']).copy()
F = pd.concat([pd.read_parquet('fundamenty.parquet'), pd.read_parquet('fundamenty_roce.parquet')]); F = F[F.k.isin(['rev', 'ocf', 'oper', 'akt', 'zkr'])].copy()
F['end'] = pd.to_datetime(F.end); F['filed'] = pd.to_datetime(F.filed)
PR = ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'SalesRevenueNet', 'SalesRevenueGoodsNet']
F['p'] = [PR.index(t) if k == 'rev' and t in PR else 0 for k, t in zip(F.k, F.tag)]
FD = {c: g.sort_values(['p', 'filed']) for c, g in F.groupby('cik')}
def wart(g, k, end, t, tol=20):
    s = g[(g.k == k) & (g.filed <= t) & ((g.end - end).abs() <= pd.Timedelta(days=tol))]
    return np.nan if s.empty else float(s.iloc[0]['val'])
rows = []
for r in X.itertuples():
    g = FD.get(r.cik)
    if g is None: continue
    t = pd.Timestamp(f'{r.rok}-01-31'); e = pd.Timestamp(r.e_anchor)
    ends = [e - pd.DateOffset(years=n) for n in range(6)]
    rev = [wart(g, 'rev', x, t) for x in ends]; op = [wart(g, 'oper', x, t) for x in ends[:5]]; ak = [wart(g, 'akt', x, t, 12) for x in ends[:5]]
    zk = [wart(g, 'zkr', x, t, 12) for x in ends[:5]]; oc = [wart(g, 'ocf', x, t) for x in ends[:5]]
    roce = [o / (a - z) if all(np.isfinite([o, a, z])) and a - z > 0 else np.nan for o, a, z in zip(op, ak, zk)]
    d = dict(rok=r.rok, t=r.t, cik=r.cik, kap=r.kap, roce_min=np.nanmin(roce) if np.isfinite(roce).all() else np.nan,
             rost5=float(all(np.isfinite(rev)) and all(rev[i] > rev[i + 1] for i in range(5))) if all(np.isfinite(rev)) else np.nan,
             ocf_ok=float(np.nansum(oc) >= np.nansum(op)) if np.isfinite(oc).all() and np.isfinite(op).all() else np.nan, roce_ost=roce[0],
             ocf_kazdy=float(all(c >= o for c, o in zip(oc, op))) if np.isfinite(oc).all() and np.isfinite(op).all() else np.nan,
             ocf_ost=float(oc[0] >= op[0]) if np.isfinite([oc[0], op[0]]).all() else np.nan,
             ocf_08=float(np.nansum(oc) >= 0.8 * np.nansum(op)) if np.isfinite(oc).all() and np.isfinite(op).all() else np.nan)
    rows.append(d)
X = pd.DataFrame(rows); print('pokrycie ROCE 5 l:', X.roce_min.notna().groupby(X.rok).mean().round(2).to_dict(), flush=True)
P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.to_datetime(P['data']).dt.to_period('M')
AP = P[P.t.isin(set(X.t))].drop_duplicates(['t', 'ym']).pivot(index='ym', columns='t', values='adj').sort_index(); DO = AP.index.max()
_c = pd.read_csv('spy_miesieczne.csv', index_col=0); SPY = pd.Series(_c.iloc[:, 0].values, index=[pd.Period(x, 'M') for x in _c.index])
def zw(t, y, h):
    m0 = pd.Period(f'{y}-01', 'M'); m1 = m0 + h
    if m1 > DO or t not in AP.columns or m0 not in AP.index: return np.nan
    a, b = AP.loc[m0, t], AP.loc[:m1, t].dropna(); return b.iloc[-1] / a - 1 if pd.notna(a) and len(b) else np.nan
for h in (12, 36, 60): X[f'r{h}'] = [zw(t, y, h) for t, y in zip(X.t, X.rok)]; X[f'x{h}'] = X[f'r{h}'] - X.groupby('rok')[f'r{h}'].transform('median')
X['W'] = X.roce_min.notna()
for th in (0.20, 0.25, 0.30):
    s = f'{int(th * 100)}'; X['G1_' + s] = X.roce_min >= th; X['G2_' + s] = X['G1_' + s] & (X.rost5 == 1); X['G3_' + s] = X['G2_' + s] & (X.ocf_ok == 1)
X['P23'] = (X.rost5 == 1) & (X.ocf_ok == 1)
X['K25_kazdy'] = (X.roce_min >= 0.25) & (X.rost5 == 1) & (X.ocf_kazdy == 1); X['K25_ost'] = (X.roce_min >= 0.25) & (X.rost5 == 1) & (X.ocf_ost == 1); X['K25_08'] = (X.roce_min >= 0.25) & (X.rost5 == 1) & (X.ocf_08 == 1)
X['O_kazdy'] = (X.ocf_kazdy == 1); X['O_ost'] = (X.ocf_ost == 1)
NAZ = {'G1_25': 'ROCE ≥ 25 % w każdym z 5 lat', 'G2_25': '+ przychody rosły 5/5', 'G3_25': '+ OCF ≥ zysk operacyjny (komplet, ROCE 25 %)', 'G1_20': 'ROCE ≥ 20 %', 'G2_20': 'ROCE 20 % + przychody 5/5', 'G3_20': 'komplet, ROCE 20 %',
       'G1_30': 'ROCE ≥ 30 %', 'G2_30': 'ROCE 30 % + przychody 5/5', 'G3_30': 'komplet, ROCE 30 %', 'K25_kazdy': 'komplet: OCF ≥ zysk op. w KAŻDYM z 5 lat', 'K25_ost': 'komplet: OCF ≥ zysk op. tylko w ostatnim roku', 'K25_08': 'komplet: suma OCF ≥ 0,8 × suma zysku op.', 'O_kazdy': 'sama cecha 3 (każdy rok)', 'O_ost': 'sama cecha 3 (ostatni rok)', 'P23': 'bez ROCE: przychody 5/5 + OCF ≥ zysk op.'}
H = {12: (list(range(2012, 2019)), list(range(2019, 2026))), 36: (list(range(2012, 2019)), list(range(2019, 2024))), 60: (list(range(2012, 2017)), list(range(2017, 2022)))}
def ci(w): return np.percentile([np.mean(rng.choice(w, len(w))) for _ in range(3000)], [2.5, 97.5]) if len(w) >= 4 else (np.nan, np.nan)
def roznica(g, lata, kol):
    w = []
    for y in lata:
        s = X[(X.rok == y) & X[kol].notna() & X.W]; a, b = s[s[g]], s[~s[g]]
        if len(a) >= 5 and len(b) >= 10: w.append(100 * (a[kol].median() - b[kol].median()))
    return w
rows = []
for g, n in NAZ.items():
    r = {'grupa': n, 'śr. liczba / rok': f"{X[X[g] & X.W].groupby('rok').size().reindex(range(2012, 2022)).fillna(0).mean():.0f}"}
    for h in (12, 36, 60):
        la = H[h][0] + H[h][1]; w = roznica(g, la, f'x{h}')
        if len(w) < 4: r[f'{h} m (pp)'] = 'za mało'; r[f'połowy {h} m'] = '—'; continue
        lo, hi = ci(w); r[f'{h} m (pp)'] = f'{np.mean(w):+.1f} [{lo:+.1f}; {hi:+.1f}]'; r[f'połowy {h} m'] = f'{np.mean(roznica(g, H[h][0], f"x{h}")):+.1f} / {np.mean(roznica(g, H[h][1], f"x{h}")):+.1f}'
    # mediany jak w filmie (60 m, starty 2012-2021)
    a = X[X[g] & X.W & X.r60.notna()]; b = X[X.W & X.r60.notna() & (X.rok <= 2021)]
    r['mediana 60 m: grupa / wszystkie'] = f"{100 * a.r60.median():.0f} % / {100 * b.r60.median():.0f} %" if len(a) else '—'
    try:
        w, w1, w2 = roznica(g, H[60][0] + H[60][1], 'x60'), roznica(g, H[60][0], 'x60'), roznica(g, H[60][1], 'x60'); r['wynik 60 m'] = 'działa' if ci(w)[0] > 0 and np.mean(w1) > 0 and np.mean(w2) > 0 else 'nie potwierdzone'
    except Exception: r['wynik 60 m'] = '—'
    rows.append(r); print(r, flush=True)
# portfele
LATA = list(range(2012, 2027))
def portfel(kol):
    wart_ = [1.0]; pop = set(); lc = []
    for y in LATA:
        m0 = pd.Period(f'{y}-01', 'M'); s = X[(X.rok == y) & X.t.isin(AP.columns) & X.W]; s = s[s[kol]] if kol != 'wszystkie' else s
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
for k, n in (('K25_kazdy', NAZ['K25_kazdy']), ('K25_ost', NAZ['K25_ost']), ('K25_08', NAZ['K25_08']), ('wszystkie', 'wszystkie z danymi ROCE'), ('G1_25', NAZ['G1_25']), ('G2_25', NAZ['G2_25']), ('G3_25', NAZ['G3_25']), ('G3_20', NAZ['G3_20']), ('G1_30', NAZ['G1_30'])):
    s, lc = portfel(k); rowsP.append(linia(n, s, lc)); print(rowsP[-1], flush=True)
akt = X[(X.rok == 2026) & X.K25_ost].sort_values('kap', ascending=False)
out = ['# Etap 141: compounder wg Terry\'ego Smitha (ROCE ≥ 25 % × 5 lat, przychody rosły 5/5, OCF ≥ zysk operacyjny)', '', 'Top 500 spółek 10-K bez wykluczonych sektorów; fundamenty roczne PIT z SEC (złożono ≤ 31 stycznia), starty I 2012–2021 (60 m), 2012–2023 (36 m), 2012–2025 (12 m); wymagane pełne 5 lat ROCE (zysk operacyjny ÷ (aktywa − zobowiązania krótkoterminowe)). Nadwyżka mediany zwrotu grupy nad resztą (pp), bootstrap po latach startu; mediana 60 m jak w filmie.', '',
       f'Pokrycie ROCE 5 l (udział spółek): {X.roce_min.notna().groupby(X.rok).mean().round(2).to_dict()}', '', '## Grupy vs reszta', '', pd.DataFrame(rows).to_markdown(index=False), '', '## Portfele równych wag (przegląd w styczniu, koszt 0,1 %)', '', pd.DataFrame(rowsP).to_markdown(index=False), '',
       f'## Spełniające komplet (ROCE 25 %) na styczeń 2026 ({len(akt)}), wg kapitalizacji', '', ', '.join(akt.t.head(60)), '']
open('../wyniki/r178_etap141b.md', 'w').write('\n'.join(out) + '\n'); print('KONIEC')
