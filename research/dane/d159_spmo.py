"""Etap 183: dlaczego SPMO bije SPY - prawdziwe ETF-y, dane Frencha 1927-2026, replika SPMO i rozkład różnicy po jednej cesze."""
import os, io
from d150_od_zera import *   # noqa: F403
S = os.path.dirname(os.environ['OCENY']); pd.set_option('display.width', 220); pd.set_option('display.max_columns', 40)
def nw(x, L=6): x = np.asarray(x, float); e = x - x.mean(); n = len(x); s = e @ e / n + 2 * sum((1 - k / (L + 1)) * (e[k:] @ e[:-k]) / n for k in range(1, L + 1)); return x.mean() / np.sqrt(s / n)
def cagr(x): return (np.prod(1 + np.asarray(x)) ** (12 / len(x)) - 1) * 100
def dd(x): v = np.cumprod(np.r_[1, 1 + np.asarray(x)]); return (v / np.maximum.accumulate(v) - 1).min() * 100
def op(n, r, s): d = np.log1p(r) - np.log1p(s); o = np.argsort(-d.values); b = np.delete(np.arange(len(r)), o[:3]); return dict(co=n, od=str(r.index[0]), do=str(r.index[-1]), CAGR=cagr(r), rynek=cagr(s), roznica=cagr(r) - cagr(s), DD=dd(r), DDr=dd(s), Sh=r.mean() / r.std() * 12 ** .5, Shr=s.mean() / s.std() * 12 ** .5, t=nw(r.values - s.values), bez3=cagr(r.values[b]) - cagr(s.values[b]))
def blok(p, naglowek):
    L = open(p, encoding='latin1').read().splitlines(); i = next(k for k, x in enumerate(L) if naglowek in x); j = i + 1; w = [L[j]]
    for x in L[j + 1:]:
        if not x[:6].strip().isdigit() or len(x.split(',')[0].strip()) != 6: break
        w.append(x)
    d = pd.read_csv(io.StringIO('\n'.join(w)), index_col=0); d.index = pd.PeriodIndex(d.index.astype(str).str.strip(), freq='M'); d.columns = d.columns.str.strip(); return d.where(d > -99) / 100
RW = Rx.copy()   # zwroty do rozliczenia portfela (d160 podmienia w nich pojedyncze spółki; wybór bez zmian)
def wynik(i, L, typ):
    """typ 'spmo': zwrot 12-1 / zmienność miesięczna -> z -> score; 'surowy': śr. ranga 3/6/9/12 -> z -> score."""
    if typ == 'spmo': x = np.expm1(Lx[i - 1, L] - Lx[i - 13, L]) / np.nanstd(Rx[i - 12:i, L], axis=0)
    else: x = pd.DataFrame({j: zwrot(i, L, j) for j in (3, 6, 9, 12)}).rank(pct=True).mean(axis=1).values
    x = np.where(np.isfinite(x), x, np.nan); z = np.clip((x - np.nanmean(x)) / np.nanstd(x), -3, 3); return np.where(np.isnan(z), np.nan, np.where(z > 0, 1 + z, 1 / (1 - np.minimum(z, 0))))
def replika(U=500, N=100, waga='kap', typ='spmo', mies=(2, 8), lag=1, od='2012-03', koszt=.001, kapmax=.09):
    MR = pd.period_range(od, '2026-11', freq='M'); w = np.zeros(len(TK)); r = []; ob = 0; ile = []
    zm = [m for m in pd.period_range(pd.Period(od, 'M') - 8, '2026-10', freq='M') if m.month in mies and m >= pd.Period('2012-01', 'M')]
    zm = {m + lag: m for m in zm}; start = False; trzyma = set()
    for m in MR:
        k = m - 1; g = zm.get(k) or (None if start else max([z for z in zm.values() if z + lag <= k], default=None)); kosz = 0.
        if g is not None:
            i = IDX.get_loc(g); j0 = IDX.get_loc(pd.Period(f'{g.year - 1}-12', 'M')); L = MAJ[g.year]; kap = np.array([KAP.get((g.year, TK[t]), np.nan) for t in L]) * np.exp(CUM[i, L] - CUM[j0, L]); ok = np.isfinite(kap) & np.isfinite(Gx[i, L]); L, kap = L[ok], kap[ok]; o = np.argsort(-kap)[:U]; L, kap = L[o], kap[o]; s = wynik(i, L, typ); q = np.argsort(-np.nan_to_num(s, nan=-1), kind='stable')
            wyb = list(q[:int(.8 * N)]); wyb += [a for a in q[int(.8 * N):int(1.2 * N)] if L[a] in trzyma][:N - len(wyb)]; wyb += [a for a in q if a not in set(wyb)][:N - len(wyb)]; wyb = np.array(wyb); v = kap[wyb] * s[wyb] if waga == 'kap' else np.ones(len(wyb)); v = v / v.sum()
            if waga == 'kap':
                lim = np.minimum(kapmax, 3 * kap[wyb] / kap.sum()); lim = lim / min(1, lim.sum())
                for _ in range(100):
                    n = v > lim
                    if not n.any() or (~n).sum() == 0: break
                    nad = (v[n] - lim[n]).sum(); v[n] = lim[n]; f = v < lim - 1e-12
                    if nad < 1e-9 or not f.any(): break
                    v[f] += nad * v[f] / v[f].sum()
            nw_ = np.zeros(len(TK)); nw_[L[wyb]] = v / v.sum(); ob_ = np.abs(nw_ - w).sum(); kosz = koszt * ob_; ob += ob_; w = nw_; trzyma = set(L[wyb]); start = True; ile.append(np.sort(v)[::-1][:10].sum())
        x = np.nan_to_num(RW[IDX.get_loc(m)]); p = w @ x; r.append(p - kosz); w = w * (1 + x) / (1 + p)
    return pd.Series(r, MR), ob / len(MR) * 6, np.mean(ile)
if __name__ == '__main__':
    e = pd.read_pickle(f'{S}/etf.pkl'); e.index = e.index.to_period('M'); e = e[e.index <= pd.Period('2026-11', 'M')].pct_change(fill_method=None); W = []; a = pd.Period('2015-11', 'M'); s = e.SPY
    for n, x, b, c in (('SPMO', 'SPMO', a, '2026-11'), ('SPMO do 2023', 'SPMO', a, '2023-12'), ('SPMO 2024-26', 'SPMO', '2024-01', '2026-11'), ('MTUM', 'MTUM', '2013-05', '2026-11'), ('MTUM od XI 2015', 'MTUM', a, '2026-11'), ('PDP', 'PDP', '2008-01', '2026-11'), ('XMMO', 'XMMO', a, '2026-11')): W.append(op(n, e[x].loc[b:c].dropna(), s.loc[b:c]))
    print('1. ETF-y'); print(pd.DataFrame(W).round(2).to_string(index=False)); y = e.loc[a:]; print((pd.DataFrame({k: (1 + y[k]).groupby(y.index.year).prod() - 1 for k in ('SPMO', 'SPY')}) * 100).round(1).T.to_string())
    f = blok(f'{S}/kf/25_Portfolios_ME_Prior_12_2.csv', 'Average Value Weighted Returns -- Monthly')
    L = open(f'{S}/kf/F-F_Research_Data_Factors.csv', encoding='latin1').read().splitlines(); L = [x.split(',') for x in L if len(x.split(',')[0].strip()) == 6 and x.split(',')[0].strip().isdigit()]; rf = pd.Series({pd.Period(x[0].strip(), 'M'): (float(x[1]) + float(x[4])) / 100 for x in L}); g = f['BIG HiPRIOR'].dropna(); rf = rf.reindex(g.index); F_ = []
    for b, c in (('1927-01', '2026-12'), ('1927-01', '1962-12'), ('1963-01', '2026-12'), *((f'{d}-01', f'{d + 9}-12') for d in range(1930, 2030, 10)), ('2008-01', '2016-12'), ('2008-02', '2023-12'), ('2015-11', '2026-12'), ('2017-01', '2026-12')): F_.append(op(f'{b[:4]}-{c[:4]}', g.loc[b:c], rf.loc[b:c]))
    F_ = pd.DataFrame(F_); print('2. French: największe × najsilniejsze (12-2), ważone kapitalizacją, vs rynek'); print(F_.round(2).to_string(index=False)); k = np.log1p(g) - np.log1p(rf); z = k.rolling(120).sum().dropna(); print('odsetek okien 10-letnich lepszych od rynku', round(100 * (z > 0).mean()), '; 3-letnich', round(100 * (k.rolling(36).sum().dropna() > 0).mean()), '; korelacja z SPMO (różnice)', round((g - rf).corr((e.SPMO - e.SPY).loc[a:]), 2))
    R1 = {}; D = dict(U=500, N=100, waga='kap', typ='spmo', mies=(2, 8), lag=1); CO = tuple(range(1, 13)); V = {'replika SPMO': {}, '20 spółek': dict(N=20), 'wagi równe': dict(waga='rowno'), '1000 spółek': dict(U=1000), 'co miesiąc': dict(mies=CO, lag=0), 'surowe momentum 3/6/9/12': dict(typ='surowy'), '20 + wagi równe': dict(N=20, waga='rowno'), '20 + równe + 1000': dict(N=20, waga='rowno', U=1000), '20 + równe + 1000 + co miesiąc': dict(N=20, waga='rowno', U=1000, mies=CO, lag=0), 'wszystko (≈ mój portfel)': dict(N=20, waga='rowno', U=1000, mies=CO, lag=0, typ='surowy')}; T_ = []; sp = SR
    for n, v in V.items():
        r, o, c = replika(**{**D, **v}); R1[n] = r; row = dict(wariant=n, obrot=o, top10=c)
        for t, b, d in (('all', '2012-03', '2026-11'), ('do15', '2012-03', '2015-10'), ('SPMO', '2015-11', '2026-11'), ('do23', '2015-11', '2023-12'), ('24', '2024-01', '2026-11')): row[t] = cagr(r.loc[b:d]) - cagr(sp.loc[b:d])
        row |= dict(CAGR=cagr(r), DD=dd(r), Sh=r.mean() / r.std() * 12 ** .5, t=nw(r.values - sp.reindex(r.index).values), kor=r.loc[a:].corr(e.SPMO.loc[a:])); T_.append(row)
    T_ = pd.DataFrame(T_); print('3-4. Replika; kolumny okresów = pp rocznie ponad SPY; SPY', round(cagr(sp.loc['2012-03':'2026-11']), 1), dd(sp.loc['2012-03':'2026-11'])); print(T_.round(2).to_string(index=False))
    pd.DataFrame(W).round(3).to_csv('../wyniki/r233_etf.csv', index=False); F_.round(3).to_csv('../wyniki/r233_french.csv', index=False); T_.round(3).to_csv('../wyniki/r233_replika.csv', index=False); pd.to_pickle((e, g, rf, R1), f'{E}/spmo183.pkl')
