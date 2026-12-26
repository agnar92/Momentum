"""Etap 179: które sygnały zwiększają szansę na +30 % w 2 miesiące (i co z −20 %). Protokół: etap 179."""
import os, sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, '../..')
from momentum import metoda
import d123_ceny as CE
from d124_test import t_nw  # noqa: F401
U = pd.read_parquet('uniwersum178.parquet').drop_duplicates(['rok', 't']); R, A = CE.zwroty(U.t); R = R.where(A.notna())
G = (1 + R.fillna(0)).cumprod().where(A.notna())   # ciąg cen z oczyszczonych zwrotów
sp = pd.read_csv('spy_miesieczne_2004.csv'); SPY = sp.set_index(pd.to_datetime(sp.Date).dt.to_period('M')).SPY
R6 = G / G.shift(6) - 1; R1 = G / G.shift(1) - 1; SMA = G.rolling(10, min_periods=10).mean(); SZ = G / G.rolling(12, min_periods=6).max() - 1; VOL = R.rolling(12, min_periods=10).std()
F2 = (1 + R.shift(-1).fillna(0)) * (1 + R.shift(-2).fillna(0)) - 1   # po zniknięciu ceny gotówka
okS = SPY > SPY.rolling(12).mean()
PR = pd.read_parquet('przychody179.parquet'); PR['end'] = pd.to_datetime(PR.end); PR['filed'] = pd.to_datetime(PR.filed); PR = PR.sort_values(['t', 'end']); przy = {}
for t, g in PR.groupby('t'):
    e = g.end.values; v = g.rev.values; f = g.filed.values; yy = np.full(len(g), np.nan)
    for i in range(len(g)):
        j = np.where(np.abs((e[i] - e[:i]) / np.timedelta64(1, 'D') - 365) <= 20)[0]
        if len(j) and v[j[-1]] > 0: yy[i] = v[i] / v[j[-1]] - 1
    przy[t] = [(max(f[i], f[i - 1]), e[i], yy[i], yy[i - 1]) for i in range(1, len(g)) if 60 < (e[i] - e[i - 1]) / np.timedelta64(1, 'D') < 120]
RE = pd.read_parquet('reakcje179.parquet'); reak = {t: g[['data', 'reakcja', 'wolumen']].values for t, g in RE.groupby('t')}
O = pd.read_pickle(os.environ['OCENY']); jak = {}; po = {}
for r in O: po.setdefault(r['D'], []).append(r)
for D, l in po.items():
    s = [r['jakosc'] for r in l if r.get('jakosc')]
    if len(s) < 100: continue
    pg = metoda.progi_jakosci(s)
    for r in l:
        if r.get('jakosc'): jak[pd.Period(D, 'M'), r['t']] = metoda.ocen_jakosc(r['jakosc'], pg)['wynik']
SEK = U.assign(s3=(pd.to_numeric(U.sic, errors='coerce') // 10)); LST = {y: g.set_index('t') for y, g in SEK.groupby('rok')}
def przekroj(m):
    L = LST[m.year]; L = L[L.index.isin(G.columns)]; ix = L.index; x = pd.DataFrame(dict(r6=R6.loc[m, ix], r1=R1.loc[m, ix], nad=G.loc[m, ix] > SMA.loc[m, ix], sma=SMA.loc[m, ix], sz=SZ.loc[m, ix], vol=VOL.loc[m, ix], f2=F2.loc[m, ix] if m in F2.index else np.nan, s3=L.s3)); x = x[G.loc[m, ix].notna()]
    kon = m.to_timestamp(how='end').normalize().to_datetime64(); pg = []; rc = []
    for t in x.index:
        l = [z for z in przy.get(t, []) if z[0] <= kon and (kon - z[1]) / np.timedelta64(1, 'D') <= 200]; pg.append(l[-1][2:] if l else (np.nan, np.nan))
        z = reak.get(t); ok = np.nan
        if z is not None: w = [q for q in z if kon - np.timedelta64(31, 'D') < np.datetime64(q[0]) <= kon]; ok = float(any(q[1] >= .05 and q[2] >= 1.5 for q in w))
        rc.append(ok)
    x['yy'], x['yp'] = np.array(pg, float).T; x['re'] = rc
    d = m - ((m.month - 1) % 3); x['jp'] = [jak.get((d, t), np.nan) for t in x.index]
    b = x.groupby('s3').r6.agg(['median', 'size']); b = b[b['size'] >= 5]['median']; pr = b.quantile(.8) if len(b) else np.inf; x['br'] = x.s3.map(b) >= pr
    x['dec'] = np.ceil(x.vol.rank(pct=True) * 10); s1 = (x.r6 > .3) & x.nad & bool(okS.get(m, False)); s7 = (x.yy >= .2) & (x.yy > x.yp); re = x.re == 1
    S = dict(S1_momentum=s1, S2_momentum_top5=s1 & (x.r6 >= x.r6.quantile(.95)), S3_momentum_cofniecie=s1 & (x.r1 < 0), S4_przy_szczycie=x.sz >= -.05, S5_silna_branza=x.br, S6_momentum_i_branza=s1 & x.br, S7_przychody_przysp=s7, S8_momentum_i_przych=s1 & s7,
             S9_spadek_25=x.sz <= -.25, S10_spadek_i_przych=(x.sz <= -.25) & s7, S11_dobra_reakcja=re, S12_reakcja_i_mom=re & s1, S13_reakcja_i_przych=re & s7, S14_jakosc80=x.jp >= 80, S15_jakosc_i_mom=(x.jp >= 80) & s1, S16_zmiennosc=x.dec == 10)
    return x, S
if __name__ == '__main__':
    MS = pd.period_range('2012-01', '2026-09', freq='M'); w = {}; baza = []
    for m in MS:
        x, S = przekroj(m); x = x[x.dec.notna() & x.f2.notna()]; x['up'] = (x.f2 >= .3).astype(float); x['dn'] = (x.f2 <= -.2).astype(float)
        for k in ('up', 'dn', 'f2'): x['o_' + k] = x.groupby('dec')[k].transform('mean')
        baza.append((len(x), x.up.sum(), x.dn.sum()))
        for n, s in S.items():
            s = s.reindex(x.index); g = x[x.re.notna()] if n[:3] in ('S11', 'S12', 'S13') else x; z = g[s.reindex(g.index)]
            if len(z): w.setdefault(n, []).append((m, len(z), z.up.sum(), z.dn.sum(), z.o_up.sum(), z.o_dn.sum(), z.f2.mean() - g.f2.mean(), (z.f2 - z.o_f2).mean(), g.up.sum()))
    N, up, dn = np.sum(baza, 0); print(f'obserwacji {N:.0f}; każda spółka: +30 % w {100 * up / N:.2f} %, −20 % w {100 * dn / N:.2f} %'); out = []
    for n, l in w.items():
        d = pd.DataFrame(l, columns=['m', 'n', 'up', 'dn', 'ou', 'od', 'ex', 'exv', 'all']); h = d.m <= pd.Period('2019-06', 'M'); sr, t, _ = t_nw(d.ex.values, 2); srv, tv, _ = t_nw(d.exv.values, 2)
        out.append(dict(sygnał=n, na_mies=d.n.mean(), trafienia=100 * d.up.sum() / d.n.sum(), wpadki=100 * d.dn.sum() / d.n.sum(), krot_traf=d.up.sum() / d.ou.sum(), krot_wpad=d.dn.sum() / d.od.sum(), zasięg=100 * d.up.sum() / d['all'].sum(), ponad_rynek=d.ex.mean() * 100, t=t, h1=d.ex[h].mean() * 100, h2=d.ex[~h].mean() * 100, ponad_zmienn=d.exv.mean() * 100, t_zm=tv))
    T = pd.DataFrame(out).round(2); T['pomaga'] = (T.t >= 2) & (T.h1 > 0) & (T.h2 > 0); T.to_csv('../wyniki/r229_sygnaly.csv', index=False); pd.set_option('display.width', 250); print(T.to_string(index=False))
    for m in (pd.Period('2026-10', 'M'),):
        x, S = przekroj(m)
        for t in ('PANW', 'AVGO'): print(m, t, x.loc[t, ['r6', 'r1', 'sz', 'vol', 'dec', 'yy', 'yp', 're', 'jp', 'br']].to_dict(), 'świeci:', [n for n, s in S.items() if s.get(t)])
        print('ile spółek w sygnale na', m, {n: int(s.sum()) for n, s in S.items()})
