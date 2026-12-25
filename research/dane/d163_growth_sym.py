"""Etap 185: symulacja ETF-u growth (zasady S&P 500 Growth / Pure Growth / Value) i skupionych wariantów, II 2012 - XI 2026."""
import os
from d150_od_zera import *   # noqa: F403
from d161_etf_style import nw, cagr, dd, bez, okna
S = os.path.dirname(os.environ['OCENY']); pd.set_option('display.width', 230); pd.set_option('display.max_columns', 40); pd.set_option('display.max_rows', 200)
B = pd.read_parquet('styl185.parquet'); U5 = U[U.r2 <= 500]; DB = {D: g.set_index('t') for D, g in B.groupby('D')}; KON = pd.Period('2026-11', 'M'); MR = pd.period_range('2012-02', KON, freq='M'); RW = np.nan_to_num(Rx); C12 = R12.values
def z5(x): x = np.where(np.isfinite(x), x, np.nan); a, b = np.nanquantile(x, [.05, .95]); x = np.clip(x, a, b); return np.nan_to_num((x - np.nanmean(x)) / np.nanstd(x))
def wsk(D):
    """Wskaźniki stylu na koniec miesiąca D; wszystko w stosunku do kapitalizacji, więc skala liczby akcji się skraca."""
    m = pd.Period(D, 'M'); i = IDX.get_loc(m); j0 = IDX.get_loc(pd.Period(f'{D.year}-01', 'M')); u = U5[U5.rok == D.year]; u = u[u.t.isin(KO)]; L = np.array([KO[t] for t in u.t]); kap = u.kap.values * np.exp(CUM[i, L] - CUM[j0, L]); d = DB[D].reindex(u.t); g = lambda k: d[k].values.astype(float)
    de, ds, nl = (np.full(len(L), np.nan) for _ in range(3))
    for n in (3, 2, 1):   # 3 lata, a gdy ich brak: 2 lub 1 (jak w indeksie); różnica zysku przeliczona na 3 lata, przychody na rok
        q = g('wad0') / g(f'wad{n}'); q = np.where((q > .2) & (q < 5), q, np.nan); a = (g('ni0') - g(f'ni{n}') * q) / kap * 3 / n; r = g(f'rev{n}'); b = np.where((r > 0) & (g('rev0') > 0), (g('rev0') / np.where(r > 0, r, np.nan) / q) ** (1 / n) - 1, np.nan)
        nl = np.where(np.isnan(ds) & np.isfinite(b), n, nl); de = np.where(np.isnan(de), a, de); ds = np.where(np.isnan(ds), b, ds)
    ok = np.isfinite(Gx[i, L]); X = pd.DataFrame(dict(L=L, t=u.t.values, kap=kap, zysk=de, sprz=ds, kurs=C12[i, L], bp=g('eq0') / kap, ep=g('ni0') / kap, sp=g('rev0') / kap))[ok].reset_index(drop=True)
    for k in ('zysk', 'sprz', 'kurs', 'bp', 'ep', 'sp'): X['z_' + k] = z5(X[k].values)
    X['G'] = X[['z_zysk', 'z_sprz', 'z_kurs']].mean(axis=1); X['V'] = X[['z_bp', 'z_ep', 'z_sp']].mean(axis=1); X['Gf'] = X[['z_zysk', 'z_sprz']].mean(axis=1)
    X = X.assign(s=X.G.rank(ascending=False) / X.V.rank(ascending=False)).sort_values('s', kind='stable').reset_index(drop=True); c = X.kap.cumsum() / X.kap.sum(); X['kosz'] = np.where(c <= .33, 'G', np.where(c > .67, 'V', 'B')); g_, v_ = X[X.kosz == 'G'][['G', 'V']].mean(), X[X.kosz == 'V'][['G', 'V']].mean()
    dg, dv = np.hypot(X.G - g_.G, X.V - g_.V), np.hypot(X.G - v_.G, X.V - v_.V); X['udz'] = np.where(X.kosz == 'G', 1., np.where(X.kosz == 'V', 0., dv / (dg + dv))); return X
CW = {}
def W_(D):
    if D not in CW: CW[D] = wsk(D)
    return CW[D]
WAR = {
    'S&P Growth (jak IVW)': lambda X: X.kap * X.udz, 'koszyk wzrostowy, wg wielkości': lambda X: X.kap * (X.kosz == 'G'), 'Pure Growth (jak RPG)': lambda X: X.G.clip(0, 2) * (X.kosz == 'G'), 'S&P Value (jak IVE)': lambda X: X.kap * (1 - X.udz), 'całe 500 wg wielkości': lambda X: X.kap, 'całe 500 po równo': lambda X: X.kap * 0 + 1}
def top(k, n, kap): return lambda X: (X[k].rank(ascending=False, method='first') <= n) * (X.kap if kap else 1.)
for n in (50, 20, 10):
    for k in (True, False): WAR[f'{n} najbardziej wzrostowych, {"wg wielkości" if k else "po równo"}'] = top('G', n, k)
for k, o in (('z_sprz', 'tylko przychody'), ('z_zysk', 'tylko zysk'), ('z_kurs', 'tylko kurs 12 mies.'), ('Gf', 'przychody + zysk, bez kursu')):
    for w in (True, False): WAR[f'20: {o}, {"wg wielkości" if w else "po równo"}'] = top(k, 20, w)
def sym(f, mies=1, zw=None, koszt=.001):
    zw = RW if zw is None else zw; w = np.zeros(len(TK)); r = []; ob = 0; n = []; D_ = {pd.Period(D, 'M') + 1: D for D in DB if D.month == mies}; 
    for m in MR[MR >= min(D_)]:
        k = 0
        if m in D_: X = W_(D_[m]); v = np.asarray(f(X), float); v = v / v.sum(); nw_ = np.zeros(len(TK)); nw_[X.L.values] = v; o = np.abs(nw_ - w).sum(); ob += o; k = koszt * o; w = nw_; n.append((v > 0).sum())
        x = zw[IDX.get_loc(m)]; p = w @ x; r.append(p - k); w = w * (1 + x) / (1 + p)
    return pd.Series(r, MR[MR >= min(D_)]), ob / len(r) * 6, np.mean(n)
if __name__ == '__main__':
    e = pd.read_parquet('etf_m184.parquet'); e.index = e.index.to_period('M'); e = e.pct_change(fill_method=None).loc[MR]; s = e.SPY; O = (('2012–16', '2012-02', '2016-12'), ('2017–23', '2017-01', '2023-12'), ('2024–26', '2024-01', '2026-11')); RS = {}
    bn = RW.copy(); bn[:, KO['NVDA']] = SR.reindex(IDX).fillna(0).values; T_ = []
    def wiersz(n, r, **k): return dict(co=n, **k, CAGR=cagr(r), ponad=cagr(r) - cagr(s), DD=dd(r), Sharpe=r.mean() / r.std() * 12 ** .5, t=nw((r - s).values) if n != 'SPY' else np.nan, bez3=bez(r, s), **{a: cagr(r.loc[b:c]) - cagr(s.loc[b:c]) for a, b, c in O})
    for n, f in WAR.items(): r, o, c = sym(f); RS[n] = r; T_.append(wiersz(n, r, sztuk=c, obrot=o, bez_NVDA=cagr(sym(f, zw=bn)[0]) - cagr(s)))
    for t in ('SPY', 'QQQ', 'IVW', 'RPG', 'IVE', 'IWF', 'VUG', 'SCHG'): T_.append(wiersz(t if t == 'SPY' else f'ETF {t}', e[t]))
    T = pd.DataFrame(T_); print(T.sort_values('CAGR', ascending=False).round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r235_growth.csv', index=False)
    print('\nKONTROLA: korelacja repliki z prawdziwym funduszem (zwrot; zwrot ponad SPY)'); [print(a, b, round(RS[a].corr(e[b]), 3), round((RS[a] - s).corr(e[b] - s), 2)) for a, b in (('S&P Growth (jak IVW)', 'IVW'), ('Pure Growth (jak RPG)', 'RPG'), ('S&P Value (jak IVE)', 'IVE'), ('całe 500 wg wielkości', 'SPY'), ('całe 500 po równo', 'RSP'))]
    rng = np.random.default_rng(185); LO = {True: [], False: []}   # losowo 20 z 500
    for q in range(500):
        for k in LO: LO[k].append(cagr(sym(lambda X: np.isin(np.arange(len(X)), rng.choice(len(X), 20, replace=False)) * (X.kap.values if k else 1.))[0]))
    for k, v in LO.items(): print('losowe 20,', 'wg wielkości' if k else 'po równo', '10/50/90/95/99 centyl:', np.quantile(v, [.1, .5, .9, .95, .99]).round(1)); print({n: round(100 * (np.array(v) < cagr(RS[n])).mean()) for n in RS if n.startswith('20') and ('wielkości' in n) == k})
    y = [m.year for m in MR]; rr = lambda r: ((1 + r).groupby(y).prod() - 1) * 100; Y = pd.DataFrame({n: rr(RS[n]) for n in ('S&P Growth (jak IVW)', 'koszyk wzrostowy, wg wielkości', 'Pure Growth (jak RPG)', '20 najbardziej wzrostowych, wg wielkości', '20 najbardziej wzrostowych, po równo')} | {k: rr(e[k]) for k in ('SPY', 'IVW', 'QQQ')}); print('\nROK PO ROKU'); print(Y.round(1).to_string()); Y.round(2).to_csv('../wyniki/r235_lata.csv')
    print('\nINNY MIESIĄC WYMIANY (pp ponad SPY od pierwszego wspólnego miesiąca X 2012)'); M = pd.DataFrame({n: {k: cagr(x.loc['2012-10':]) - cagr(s.loc['2012-10':]) for k in (1, 3, 6, 9) for x in [sym(f, k)[0]]} for n, f in WAR.items()}).T; print(M.round(1).to_string()); M.round(2).to_csv('../wyniki/r235_miesiace.csv')
    print('\nSKŁADY: 20 najbardziej wzrostowych co rok'); sk = []
    for D in sorted(DB):
        if D.month == 1:
            X = W_(D); g = X.nlargest(20, 'G'); i = IDX.get_loc(pd.Period(D, 'M')); k = min(i + 12, len(IDX) - 1); z = np.expm1(CUM[k, g.L.values] - CUM[i, g.L.values]); sk.append(pd.DataFrame(dict(rok=D.year, t=g.t.values, wynik=g.G.values, przychody_3l=g.sprz.values * 100, kurs12=g.kurs.values * 100, potem12=z * 100))); print(D.year, ' '.join(f'{t}{"" if np.isnan(a) else f"({a * 100:+.0f})"}' for t, a in zip(g.t, z)))
    pd.concat(sk).round(1).to_csv('../wyniki/r235_sklady.csv', index=False); X = W_(max(DB)); print('\nDZIŚ (', max(DB).date(), ') 20 najbardziej wzrostowych'); print(X.nlargest(20, 'G')[['t', 'G', 'zysk', 'sprz', 'kurs', 'kosz']].round(2).to_string(index=False)); q = X.assign(w=X.kap * X.udz); print('udziały S&P Growth:', (q.set_index('t').w / q.w.sum() * 100).nlargest(12).round(1).to_dict()); print(X[X.t.isin(['PANW', 'AVGO', 'NVDA', 'MU'])][['t', 'G', 'V', 'sprz', 'kurs', 'udz']].round(2).to_string(index=False)); pd.to_pickle((RS, e), f'{E}/growth185.pkl')
