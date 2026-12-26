"""Etap 141: compounder wg Terry'ego Smitha (ROCE >= 25 % przez 5 lat, przychody rosły 5/5, OCF >= zysk operacyjny). Protokół: etap 141."""
import os, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
rng = np.random.default_rng(143)
X = pd.read_parquet('cechy.parquet')[['rok', 't', 'cik', 'kap', 'e_anchor']].dropna(subset=['e_anchor']).copy()
F = pd.concat([pd.read_parquet('fundamenty.parquet'), pd.read_parquet('fundamenty_roce.parquet')]); F = F[F.k.isin(['rev', 'ocf', 'oper', 'akt', 'zkr'])].copy()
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
    rows.append(dict(rok=r.rok, t=r.t, cik=r.cik, kap=r.kap, cr=cr, co=co, cr_ps=cr_ps, co_ps=co_ps, reg=reg, dyw=dyw, roce_min=roce_min, rost5=rost5, ocf_pt=ocf_pt))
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
LATA = list(range(2017, 2027))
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
    return pd.Series(wart_, index=pd.period_range('2017-01', periods=len(wart_), freq='M')), lc
def cagr(s, a, b=None):
    x = s.loc[a:b] if b else s.loc[a:]; return (x.iloc[-1] / x.iloc[0]) ** (12 / (len(x) - 1)) - 1
P0, P1 = pd.Period('2017-01', 'M'), pd.Period('2022-01', 'M')
def linia(n, s, lc=None): return {'portfel': n, 'rocznie 2017–26': f'{100 * cagr(s, P0):.1f} %', '2017–21': f'{100 * cagr(s, P0, P1):.1f} %', '2022–26': f'{100 * cagr(s, P1):.1f} %', 'obsunięcie': f"{100 * float((s / s.cummax() - 1).min()):.0f} %", 'śr. spółek': '—' if lc is None else f'{np.mean(lc):.0f}'}
S0 = SPY.loc[P0:DO]; S0 = S0 / S0.iloc[0]; rowsP = [linia('SPY (S&P 500)', S0)]
for k, n in (('wszystkie', 'wszystkie z danymi'), ('K', NAZ['K']), ('KS1', NAZ['KS1']), ('KS12', NAZ['KS12']), ('PELNA', NAZ['PELNA']), ('KZ', NAZ['KZ']), ('S123', NAZ['S123'])):
    s, lc = portfel(k); rowsP.append(linia(n, s, lc)); print(rowsP[-1], flush=True)
akt = X[(X.rok == 2026) & X.PELNA].sort_values('kap', ascending=False)
out = ['# Etap 143: strategia łączona (skaner z książki + ROCE / przychody 5/5 / OCF po podatku + 🏰)', '', 'Top 500 spółek 10-K bez wykluczonych sektorów; fundamenty roczne PIT z SEC (złożono ≤ 31 stycznia), starty I 2012–2021 (60 m), 2012–2023 (36 m), 2012–2025 (12 m); wymagane 5 lat historii EBIT i liczby akcji — dane dostępne dopiero od startu I 2017 (starty 2012–2016 bez grup, więc 60 m = tylko starty 2017–2021, „połowa 1” puste; portfele liczone od I 2017). Nadwyżka mediany zwrotu grupy nad resztą (pp), bootstrap po latach startu; mediana 60 m jak w filmie.', '',
       f'Pokrycie (EBIT i akcje 5 l): {X.co_ps.notna().groupby(X.rok).mean().round(2).to_dict()}', '', '## Grupy vs reszta', '', pd.DataFrame(rows).to_markdown(index=False), '', '## Portfele równych wag (przegląd w styczniu, koszt 0,1 %)', '', pd.DataFrame(rowsP).to_markdown(index=False), '',
       f'## Spełniające pełną strategię na styczeń 2026 ({len(akt)}), wg kapitalizacji', '', ', '.join(akt.t.head(60)), '']
open('../wyniki/r181_etap143.md', 'w').write('\n'.join(out) + '\n'); print('KONIEC')
