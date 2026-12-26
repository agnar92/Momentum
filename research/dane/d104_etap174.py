"""Etap 174: pojedyncze wskaźniki, pary i trójki vs SPY. Protokół: etap 174."""
import numpy as np, pandas as pd, itertools, warnings, sys; warnings.filterwarnings('ignore')
F = pd.read_parquet('cechy174.parquet'); P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.to_datetime(P.data).dt.to_period('M'); P = P[P.t.isin(set(F.t))].drop_duplicates(['t', 'ym'], keep='last')
A = P.pivot(index='ym', columns='t', values='adj'); A = A.where(A > 0); A = A.where(~(A.pct_change(fill_method=None) > 4)); R = A.pct_change(fill_method=None)
sp = pd.read_csv('spy_miesieczne_2004.csv'); SPY = sp.set_index(pd.to_datetime(sp.Date).dt.to_period('M')).SPY.pct_change()
M = pd.period_range('2012-02', '2026-11', freq='M'); spy = SPY.reindex(M).values; H1 = M <= pd.Period('2019-01', 'M'); H2 = ~H1; Y = list(range(2012, 2027)); allt = sorted(set(F.t)); ti = {t: i for i, t in enumerate(allt)}
MINUS = {'zmiennosc', 'accruals', 'sga_gp', 'capex_przych', 'capex_ocf', 'sbc_przych', 'wartosc_firmy_akt', 'wzrost_aktywow', 'wzrost_kapitalu3', 'zm_roa', 'zm_przych', 'dlug_kapital', 'dlug_aktywa', 'zob_aktywa', 'dlug_ebit', 'zm_akcji1', 'zm_akcji3', 'peg'}
CECHY = [c for c in F.columns if c not in ('rok', 't', 'kap')]; FUND = [c for c in CECHY if c not in ('mom12_1', 'zmiennosc')]
def przygotuj(offset=0):   # offset miesięcy od stycznia (przegląd później, te same dane)
    out = {}
    for y in Y:
        g = F[F.rok == y].reset_index(drop=True); s = pd.Period(f'{y}-01', 'M') + offset; ms = [m for m in M if s < m <= s + 12]
        if not ms: continue
        r = R.reindex(index=ms, columns=g.t).values; r = np.nan_to_num(r); G = np.vstack([np.ones(len(g)), np.cumprod(1 + r, 0)]); sg = pd.DataFrame({c: g[c] * (-1 if c in MINUS else 1) for c in CECHY})
        out[y] = dict(g=g, ms=[M.get_loc(m) for m in ms], G=G, X=sg.rank(pct=True), idx=np.array([ti[t] for t in g.t]), big=(g.kap.rank(ascending=False) <= 100).values, kap=g.kap.values)
    return out
DANE = przygotuj()
def bieg(wagi, dane=DANE, koszt=.001):   # wagi(y) -> (B, n); zwraca (B, miesiące)
    out = None; prev = None
    for y, D in dane.items():
        W = wagi(y, D); B = len(W)
        if out is None: out = np.zeros((B, len(M)), np.float32); prev = np.zeros((B, len(allt)), np.float32)
        full = np.zeros((B, len(allt)), np.float32); full[:, D['idx']] = W; c = koszt * np.abs(full - prev).sum(1); path = W @ D['G'].T; path[path == 0] = 1; r = path[:, 1:] / path[:, :-1] - 1; r[:, 0] -= c; out[:, D['ms']] = r
        e = W * D['G'][-1]; prev = np.zeros_like(full); prev[:, D['idx']] = e / np.maximum(e.sum(1, keepdims=True), 1e-9)
    return out
def topn(S, N, mask=None):   # S (B, n) wyższy = lepszy, NaN = brak; zbyt mało danych -> całe uniwersum równo
    S = S.astype(np.float32).copy()
    if mask is not None: S[:, ~mask] = np.nan
    S += np.arange(S.shape[1], dtype=np.float32)[None] * -1e-7; ok = np.isfinite(S); S[~ok] = -9; ix = np.argpartition(-S, N, axis=1)[:, :N]; W = np.zeros(S.shape, np.float32); np.put_along_axis(W, ix, 1 / N, 1); bad = ok.sum(1) < 2.5 * N; u = np.ones(S.shape[1]) if mask is None else mask.astype(float); W[bad] = u / u.sum(); return W
def capw(S, D, N=100):
    W = topn(S, N) > 0; K = W * D['kap'][None]; bad = np.isfinite(S).sum(1) < 2.5 * N; K[bad] = D['kap']; return K / K.sum(1, keepdims=True)
K = {'K1': lambda S, D: topn(S, 20), 'K2': lambda S, D: topn(S, 20, D['big']), 'K3': capw}
cagr = lambda r: np.prod(1 + r, 1, dtype=float) ** (12 / r.shape[1]) - 1
def tst(r, m): e = r[:, m] - spy[m][None]; return e.mean(1) / e.std(1, ddof=1) * np.sqrt(m.sum())
def dd(r): e = np.cumprod(1 + r, 1, dtype=float); return (e / np.maximum(np.maximum.accumulate(e, 1), 1) - 1).min(1)
def opis(r):
    r = np.atleast_2d(r); s = lambda m: r[:, m].mean(1) / r[:, m].std(1) * 12 ** .5; al = np.ones(len(M), bool); return pd.DataFrame(dict(CAGR=cagr(r) * 100, h1=cagr(r[:, H1]) * 100, h2=cagr(r[:, H2]) * 100, DD=dd(r) * 100, Sh=s(al), Sh1=s(H1), Sh2=s(H2), t=tst(r, al), t1=tst(r, H1), t2=tst(r, H2))).round(2)
SP = opis(spy).iloc[0]; b1, b2 = SP.h1, SP.h2
if __name__ == '__main__':
    pd.set_option('display.width', 230); pd.set_option('display.max_rows', 400); rng = np.random.default_rng(7); print('SPY', SP.to_dict())
    ew = bieg(lambda y, D: np.full((1, len(D['g'])), 1 / len(D['g']))); cw = bieg(lambda y, D: (D['kap'] / D['kap'].sum())[None]); c100 = bieg(lambda y, D: ((D['kap'] * D['big']) / (D['kap'] * D['big']).sum())[None]); e100 = bieg(lambda y, D: (D['big'] / D['big'].sum())[None])
    print(pd.concat([opis(x) for x in (ew, e100, cw, c100)]).set_axis(['500 równo', '100 równo', '500 wg kapitalizacji', '100 wg kapitalizacji']).to_string())
    RES = {}
    for k, f in K.items():
        n = bieg(lambda y, D: f(rng.random((2000, len(D['g']))), D)); o = opis(n); print(f'LOSOWE {k}: mediana {o.CAGR.median()}, 95. percentyl {o.CAGR.quantile(.95):.1f}, bije SPY w obu okresach {((o.h1 > b1) & (o.h2 > b2)).mean() * 100:.0f} %, w całości {(o.CAGR > SP.CAGR).mean() * 100:.0f} %')
        r = bieg(lambda y, D: f(D['X'][CECHY].values.T, D)); o = opis(r).set_axis(CECHY); o['oba'] = (o.h1 > b1) & (o.h2 > b2); RES[k] = o; RES[k + 'r'] = r
    T = pd.concat({k: RES[k][['CAGR', 'h1', 'h2', 'DD', 'Sh', 't', 'oba']] for k in K}, axis=1); T['ile'] = sum(RES[k].oba.astype(int) for k in K); T['sr_t'] = sum(RES[k].t for k in K) / 3; T = T.sort_values(['ile', 'sr_t'], ascending=False)
    T.columns = ['_'.join(c).strip('_') if isinstance(c, tuple) else c for c in T.columns]; T.round(2).to_csv('../wyniki/r224_pojedyncze.csv'); print(T[[c for c in T.columns if not c.startswith(('K1_DD', 'K2_DD', 'K3_DD')) and 'oba' not in c]].round(1).to_string())
