"""Etap 181 A: cechy w puli momentum (ceny_m ze spółkami wycofanymi) -> pula181.pkl; IC w odkrywaniu / sprawdzianie / 2008–2011. Protokół: etap 181."""
import os, sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
os.chdir(os.path.dirname(os.path.abspath(__file__))); import d123_ceny as CE
E = os.environ.get('E181', '/tmp/e181'); os.makedirs(E, exist_ok=True)
U = pd.read_parquet('uniwersum178.parquet').drop_duplicates(['rok', 't']); U1 = pd.read_parquet('uniwersum177.parquet').drop_duplicates(['rok', 't']); U1 = U1[U1.r2 <= 100]
P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.PeriodIndex(pd.to_datetime(P.data), freq='M'); P = P.sort_values(['t', 'ym']).drop_duplicates(['t', 'ym'], keep='last')
def _wczesne():   # 2008–2011: 1000 największych wg obrotu z poprzednich 12 mies. (kurs ≥ 5, bez podejrzanych skoków obrotu)
    q = P[(P.ym >= '2006-06') & (P.ym <= '2010-12')]; dv = (q.adj * q.vol).values; q = q.assign(dv=dv); out = {}
    for y in range(2008, 2012):
        z = q[(q.ym >= f'{y - 1}-01') & (q.ym <= f'{y - 1}-12')]; g = z.groupby('t').agg(m=('dv', 'median'), x=('dv', 'max'), n=('dv', 'size'), c=('close', 'last'), cn=('close', 'min')); g = g[(g.n >= 11) & (g.c >= 5) & (g.c < 2000) & (g.x < 15 * g.m)]; out[y] = list(g.nlargest(1000, 'm').index)
    return out
W = _wczesne(); LIS = {y: list(g.t) for y, g in U.groupby('rok')}; LIS.update(W); L100 = {y: list(g.t) for y, g in U1.groupby('rok')}
TK = sorted({t for l in list(LIS.values()) + list(L100.values()) for t in l}); R, A = CE.zwroty(TK); IDX = pd.period_range('2006-01', '2026-11', freq='M'); R = R.reindex(IDX).where(A.reindex(IDX).notna()); TK = list(R.columns); G = np.exp(np.log1p(R.fillna(0)).cumsum()).where(A.reindex(IDX).notna())
DV = (P[P.t.isin(set(TK))].assign(d=lambda x: x.adj * x.vol).pivot(index='ym', columns='t', values='d')).reindex(index=IDX, columns=TK); sp = pd.read_csv('spy_miesieczne_2004.csv'); SPY = sp.set_index(pd.to_datetime(sp.Date).dt.to_period('M')).SPY; SR = SPY.pct_change().reindex(IDX); OKS = (SPY > SPY.rolling(12).mean()).reindex(IDX)
rn = lambda n, s=0: G.shift(s) / G.shift(n + s) - 1
R6, R3, R1, R12 = rn(6), rn(3), rn(1), rn(12); SMA = G.rolling(10, min_periods=10).mean(); LG = np.log(G); X_ = np.arange(12) - 5.5
def r2():
    v = LG.values; o = np.full(v.shape, np.nan)
    for i in range(11, len(v)):
        w = v[i - 11:i + 1]; c = X_ @ (w - w.mean(0)); o[i] = np.sign(c) * c ** 2 / ((X_ @ X_) * ((w - w.mean(0)) ** 2).sum(0) + 1e-12)
    return pd.DataFrame(o, index=IDX, columns=TK)
up = (R > 0).astype(float).where(R.notna()); s1 = (R6 > .3) & (G > SMA); wiek = s1.astype(int); z = np.zeros(len(TK)); w_ = []
for i in range(len(IDX)): z = np.where(s1.values[i], z + 1, 0); w_.append(z.copy())
wiek = pd.DataFrame(w_, index=IDX, columns=TK); szczyt = G >= G.rolling(12, min_periods=12).max(); DVU = (DV * up).rolling(6).sum(); DVD = (DV * (1 - up)).rolling(6).sum()
KAP = {(r.rok, r.t): r.kap for r in U.itertuples()}
CECHY = dict(gladkosc_r2=r2(), zaba=(2 * up - 1).rolling(12).mean(), najw_miesiac=R.rolling(6).max() / R6, wiek=wiek, przysp=R3 - rn(3, 3), r12_7=rn(6, 6), r12_1=rn(11, 1), r6=R6, r3=R3, r1=R1, nad_sma10=G / SMA - 1, od_szczytu=G / G.rolling(12).max() - 1, od_dolka=G / G.rolling(12).min() - 1,
    obrot_3_12=DV.rolling(3).mean() / DV.rolling(12).mean(), obrot_1_6=DV / DV.rolling(6).mean(), obrot_wzrost_spadek=np.log((DVU + 1) / (DVD + 1)).clip(-3, 3), zmiennosc=R.rolling(12).std(), r6_do_zm=R6 / R.rolling(12).std())
RODZ = {}
def rodzina(y):
    if y not in RODZ:
        e = pd.Period(f'{y - 1}-12', 'M'); X = R.loc[e - 35:e, [t for t in LIS[y] if t in R.columns]].sub(SR.loc[e - 35:e], axis=0); n = 18 if y < 2010 else 30; X = X.loc[:, X.notna().sum() >= min(n, len(X) - 2)].fillna(0).clip(-.4, .4); K = np.corrcoef(X.values.T); np.fill_diagonal(K, -1); j = np.argsort(-K, 1)[:, :10]; k = np.array(X.columns); RODZ[y] = {t: k[j[i]] for i, t in enumerate(k)}
    return RODZ[y]
PR = pd.read_parquet('przychody179.parquet'); PR['end'] = pd.to_datetime(PR.end); PR['filed'] = pd.to_datetime(PR.filed); FU = {}
for t, g in PR.sort_values(['t', 'end']).groupby('t'):
    e = g.end.values.astype('datetime64[D]').astype(int); v = g.rev.values; yy = np.full(len(g), np.nan)
    for i in range(len(g)):
        j = np.where(np.abs(e[i] - e[:i] - 365) <= 20)[0]
        if len(j) and v[j[-1]] > 0: yy[i] = v[i] / v[j[-1]] - 1
    FU[t] = (g.filed.values, g.end.values, yy, np.r_[np.nan, np.diff(yy)])
RA = pd.read_parquet('raporty180.parquet', columns=['t', 'k', 'sue', 'reakcja', 'm']); RA['m'] = pd.PeriodIndex(RA.m, freq='M'); RAT = {t: g.sort_values('k') for t, g in RA.groupby('t')}
def dzienne():
    c = pd.read_pickle(os.environ['E180'] + '/c.pkl'); v = pd.read_pickle(os.environ['E180'] + '/v.pkl'); c = c.loc[:, ~c.columns.duplicated()]; v = v.loc[:, ~v.columns.duplicated()].reindex(columns=c.columns); d = c * v; u = c.diff() > 0; a = d.where(u, 0).rolling(50).sum(); b = d.where(~u, 0).rolling(50).sum(); x = np.log((a + 1) / (b + 1)); x.index = x.index.to_period('M'); return x.groupby(level=0).last().reindex(IDX).rename(columns=lambda t: t.replace('-', '.'))
def fund(t, m):
    f = FU.get(t); kon = m.to_timestamp(how='end').to_datetime64()
    if f is None: return np.nan, np.nan
    q = np.where((f[0] <= kon) & ((kon - f[1]) / np.timedelta64(1, 'D') <= 200))[0]; return (f[2][q[-1]], f[3][q[-1]]) if len(q) else (np.nan, np.nan)
def przyszly(n):
    x = np.log1p(R.fillna(0)); return np.expm1(x.shift(-1).rolling(n).sum().shift(-(n - 1)))
if __name__ == '__main__':
    F1, F3, F6 = przyszly(1), przyszly(3), przyszly(6); OD = dzienne(); w = []
    for m in pd.period_range('2008-01', '2026-10', freq='M'):
        if not OKS.get(m, False): continue
        L = [t for t in LIS[m.year] if t in R.columns]; q = s1.loc[m, L]; T = list(q.index[q])
        if len(T) < 10: continue
        x = pd.DataFrame({k: v.loc[m, T] for k, v in CECHY.items()}); ro = rodzina(m.year); r6 = R6.loc[m]; x['rodzina_r6'] = [np.nanmean(r6[ro[t]]) if t in ro else np.nan for t in T]; x['r6_ponad_rodz'] = x.r6 - x.rodzina_r6; x['obrot_do_kap'] = [DV.at[m, t] / KAP[m.year, t] if (m.year, t) in KAP else np.nan for t in T]
        if m.year >= 2012:
            f = [fund(t, m) for t in T]; x['przych_rr'] = [a for a, _ in f]; x['przych_przysp'] = [b for _, b in f]; s = [RAT[t][(RAT[t].m <= m) & (RAT[t].m > m - 4)].tail(1) if t in RAT else None for t in T]; x['sue'] = [a.sue.iloc[0] if a is not None and len(a) else np.nan for a in s]; x['reakcja'] = [a.reakcja.iloc[0] if a is not None and len(a) else np.nan for a in s]; x['dni_wzrost_spadek'] = [OD.at[m, t] if t in OD.columns else np.nan for t in T]
        sred = {n: f.loc[m, L].mean() for n, f in (('f1', F1), ('f3', F3), ('f6', F6))}
        for n, f in (('f1', F1), ('f3', F3), ('f6', F6)): x[n] = f.loc[m, T] if m + int(n[1]) <= IDX[-1] else np.nan; x[n + 'x'] = x[n] - sred[n]
        w.append(x.assign(m=m, t=T))
    Z = pd.concat(w, ignore_index=True); Z.to_pickle(f'{E}/pula.pkl'); print('pula', len(Z), 'miesięcy', Z.m.nunique()); F = [c for c in Z.columns if c not in ('m', 't') and not c.startswith('f') ]; O = {'odkrywanie 12–18': (2012, 2018), 'sprawdzian 19–26': (2019, 2026), 'kontrola 08–11': (2008, 2011)}; T_ = {}
    for n in ('f1', 'f3', 'f6'):
        rk = Z.groupby('m')[F + [n]].rank(pct=True); rk['m'] = Z.m; ic = pd.DataFrame({f: rk[[f, n, 'm']].dropna().groupby('m').apply(lambda g, f=f: g[f].corr(g[n]) if len(g) >= 10 else np.nan) for f in F})
        for o, (a, b) in O.items():
            i = ic[[a <= q.year <= b for q in ic.index]]; L_ = int(n[1]); se = i.std() / np.sqrt(i.notna().sum() / L_ ** .7); T_[o, n + ' IC'] = i.mean(); T_[o, n + ' t'] = i.mean() / se   # nakładanie okien: efektywnie mniej miesięcy
    T = pd.DataFrame(T_); d = T['odkrywanie 12–18']; wyb = d.index[(d['f3 t'].abs() >= 1.5) & (np.sign(d['f1 IC']) == np.sign(d['f3 IC'])) & (np.sign(d['f6 IC']) == np.sign(d['f3 IC']))]; pd.set_option('display.width', 250); T.columns = [a.split()[0][:4] + ' ' + b for a, b in T.columns]; print(T.sort_values('odkr f3 t', ascending=False).round(3).to_string()); T.round(4).to_csv('../wyniki/r231_cechy_momentum.csv'); W_ = {f: float(np.sign(d['f3 IC'][f])) for f in wyb}; print('WYBRANE:', W_); pd.to_pickle(W_, f'{E}/wybrane.pkl')
    for o, (a, b) in O.items(): q = Z[[a <= m.year <= b for m in Z.m]]; print(o, 'pula ponad całość: 1m %.2f 3m %.2f 6m %.2f pp; +30%% w 6m %.1f %%, ≤−20 %% %.1f %%' % (*(100 * q.groupby('m')[c].mean().mean() for c in ('f1x', 'f3x', 'f6x')), 100 * (q.f6 >= .3).mean(), 100 * (q.f6 <= -.2).mean()))
