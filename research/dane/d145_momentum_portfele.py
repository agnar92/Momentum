"""Etap 181 B i C: portfele wg zasad CEM z różnym rankingiem, fałszywe sygnały, losowe rankingi, wcześniejsze wejścia."""
from d144_momentum_cechy import *   # noqa: F403
import multiprocessing as mp
Rv, Gv, Sv = R.fillna(0).values, G.values, SMA.values; KOL = {t: i for i, t in enumerate(TK)}; ok_ = OKS.values; NT = len(TK); LI = {'1000': {y: np.array([KOL[t] for t in l if t in KOL]) for y, l in LIS.items()}, '100': {y: np.array([KOL[t] for t in l if t in KOL]) for y, l in L100.items()}}
wyb = pd.read_pickle(f'{E}/wybrane.pkl'); GL = {'gladkosc_r2': 1, 'zaba': 1, 'r6_do_zm': 1, 'najw_miesiac': -1}; Z = pd.read_pickle(f'{E}/pula.pkl')[['m', 't', *dict.fromkeys([*wyb, *GL])]]
def macierz(cechy):   # wartości cech w puli jako macierze miesiąc × spółka
    return {c: Z.pivot(index='m', columns='t', values=c).reindex(index=IDX, columns=TK).values * s for c, s in cechy.items()}
def rank(v): o = np.full(len(v), .5); k = np.isfinite(v); o[k] = (np.argsort(np.argsort(v[k])) + 1) / (k.sum() + 1); return o
MK, MG = macierz(wyb), macierz(GL); R6v = R6.values; S1v = s1.values
def kand_pula(i, L, tryb, rng=None):
    c = L[S1v[i, L]]
    if not len(c): return c
    if tryb == 'R6': return c[np.argsort(-R6v[i, c])]
    if tryb == 'losowo': return rng.permutation(c)
    M = MK if 'wybrany' in tryb else MG; w = np.mean([rank(m[i, c]) for m in M.values()], 0)
    if 'połowa' in tryb: c = c[w >= np.median(w)]; return c[np.argsort(-R6v[i, c])]
    return c[np.argsort(-w)]
def sym(kand, N, a, b, koszt=.001):
    """Zasady CEM: wyjście pod SMA10, zakupy tylko przy SPY > SMA12, 1/N wartości, bez wyrównywania wag."""
    i0, i1 = IDX.get_loc(pd.Period(a, 'M')), IDX.get_loc(pd.Period(b, 'M')); got = 1.; poz = {}; r = []; tr = []; inw = []
    for i in range(i0, i1):
        for t in list(poz):
            if not Gv[i, t] >= Sv[i, t]: v, w0, j = poz.pop(t); got += v * (1 - koszt); tr.append((v * (1 - koszt) / w0 - 1, i - j))
        W0 = got + sum(p[0] for p in poz.values())
        if ok_[i] and len(poz) < N:
            for t in kand(i):
                if len(poz) >= N: break
                if t in poz: continue
                q = min(W0 / N, got)
                if q <= 1e-9: break
                got -= q; poz[t] = [q * (1 - koszt), q, i]
        W1 = got + sum(p[0] for p in poz.values()); inw.append(1 - got / W1)
        for t, p in poz.items(): p[0] *= 1 + Rv[i + 1, t]
        r.append((got + sum(p[0] for p in poz.values())) / W0 - 1)
    tr += [(p[0] / p[1] - 1, i1 - p[2]) for p in poz.values()]; return np.array(r), np.array(tr) if tr else np.zeros((0, 2)), np.mean(inw)
def st(r):
    e = np.cumprod(1 + r); return 100 * (e[-1] ** (12 / len(r)) - 1), 100 * (e / np.maximum(np.maximum.accumulate(e), 1) - 1).min(), r.mean() / r.std() * 12 ** .5 if r.std() else 0
OKR = {'12–18': ('2012-01', '2018-12'), '19–26': ('2018-12', '2026-11'), '08–11': ('2007-12', '2011-12')}
def wiersz(n, f, N, okr=OKR):
    w = dict(wariant=n, N=N); c = sym(f, N, '2012-01', '2026-11'); w.update(zip(('CAGR', 'DD', 'Sharpe'), st(c[0]))); t = c[1]; w.update(transakcji=len(t), zyskowne=100 * (t[:, 0] > 0).mean(), falszywe=100 * ((t[:, 0] < 0) & (t[:, 1] <= 4)).mean(), sr_trans=100 * t[:, 0].mean(), trans50=100 * (t[:, 0] >= .5).mean(), inwest=100 * c[2])
    for o, (a, b) in okr.items(): s = st(sym(f, N, a, b)[0]); w[o], w['Sh ' + o] = s[0], s[2]
    return w
def zad(z):
    k, l, tr, N, s = z; rng = np.random.default_rng(s) if s is not None else None; f = lambda i: kand_pula(i, LI[l].get(IDX[i].year, np.array([], int)), tr, rng); ok = OKR if l == '1000' else {o: v for o, v in OKR.items() if o != '08–11'}
    return dict(lista=l, los=s, **wiersz(tr, f, N, ok))
# --- C: wcześniejsze wejścia
RO_R6 = np.full(Gv.shape, np.nan)
def przygotuj_rodziny():
    for y in range(2008, 2027):
        ro = rodzina(y); ix = [i for i, m in enumerate(IDX) if m.year == y]
        for t, l in ro.items(): RO_R6[ix, KOL[t]] = np.nanmean(R6v[np.ix_(ix, [KOL[z] for z in l if z in KOL])], 1)
def sygnaly():
    n12 = szczyt.values; o12 = (DV / DV.rolling(12).mean()).values; o6 = (DV.rolling(3).mean() / DV.rolling(12).mean()).values; dawno = ~(szczyt.astype(float).shift(1).rolling(6).max() > 0).values; nad = Gv > Sv; pop = np.vstack([np.zeros((1, NT), bool), ~nad[:-1] & np.isfinite(Sv[:-1])]); fam = np.zeros(Gv.shape, bool)
    for i, m in enumerate(IDX):
        if m.year >= 2008: v = RO_R6[i]; fam[i] = v >= np.nanquantile(v, .7) if np.isfinite(v).sum() > 50 else False
    w2 = n12 & dawno; return {'W0 R6 > 30 % (dziś w CEM)': S1v, 'W1 R3 > 15 % i szczyt 12 mies.': (R3.values > .15) & n12, 'W2 pierwszy szczyt po ≥ 6 mies.': w2, 'W3 W2 + obrót ≥ 1,5×': w2 & (o12 >= 1.5), 'W4 W2 + silna rodzina': w2 & fam, 'W5 przecięcie SMA10 + obrót ≥ 1,5×': nad & pop & (o12 >= 1.5), 'W6 R6 10–30 %, rosnący obrót, silna rodzina': (R6v > .1) & (R6v <= .3) & nad & (o6 > 1.1) & fam}
if __name__ == '__main__':
    pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40); Q = [(0, l, t, N, None) for l in ('100', '1000') for N in (10, 5) for t in ('R6', 'wynik wybrany', 'R6, górna połowa wybrany', 'gładkość', 'R6, górna połowa gładkość')] + [(0, l, 'losowo', 10, s) for l in ('100', '1000') for s in range(200)]
    with mp.Pool() as p: X = pd.DataFrame(p.map(zad, Q, 8))
    B = X[X.los.isna()].drop(columns='los'); LO = X[X.los.notna()]; print(B.round(2).to_string(index=False)); B.round(3).to_csv('../wyniki/r231_portfele.csv', index=False)
    for l, g in LO.groupby('lista'): print('losowy wybór z puli, lista', l, {c: [round(g[c].quantile(q), 2) for q in (.05, .5, .95)] for c in ('CAGR', 'DD', 'Sharpe', '12–18', '19–26', 'falszywe', 'zyskowne')})
    przygotuj_rodziny(); SY = sygnaly(); F6 = przyszly(6).values; F3 = przyszly(3).values; od = (G / G.rolling(12, min_periods=8).min() - 1).values; w = []
    for n, M in SY.items():
        pier = M & ~(pd.DataFrame(M).astype(float).shift(1).rolling(6).max() > 0).values; e = []
        for i, m in enumerate(IDX[:-6]):
            if m.year < 2012 or not ok_[i]: continue
            L = LI['1000'][m.year]; L = L[np.isfinite(Gv[i, L])]; q = L[pier[i, L]]
            if len(q): e.append((m.year, len(q), F6[i, q].mean() - F6[i, L].mean(), F3[i, q].mean() - F3[i, L].mean(), (F6[i, q] >= .3).sum(), (F6[i, q] <= -.2).sum(), np.median(od[i, q])))
        e = np.array(e); d = dict(wejscie=n, na_mies=e[:, 1].mean(), juz_od_dolka=100 * np.average(e[:, 6], weights=e[:, 1]), ponad3=100 * e[:, 3].mean(), ponad6=100 * e[:, 2].mean(), t6=e[:, 2].mean() / e[:, 2].std() * (len(e) / 6 ** .7) ** .5, p6_12_18=100 * e[e[:, 0] <= 2018, 2].mean(), p6_19_26=100 * e[e[:, 0] > 2018, 2].mean(), plus30=100 * e[:, 4].sum() / e[:, 1].sum(), minus20=100 * e[:, 5].sum() / e[:, 1].sum())
        for l in ('100', '1000'):
            f = lambda i, M=M if n.startswith('W0') else pier, l=l: (lambda c: c[np.argsort(-R3.values[i, c] if not n.startswith('W0') else -R6v[i, c])])((lambda L: L[M[i, L]])(LI[l].get(IDX[i].year, np.array([], int)))); q = wiersz(n, f, 10, {k: v for k, v in OKR.items() if k != '08–11'}); d.update({f'{l} {k}': q[k] for k in ('CAGR', 'DD', 'Sharpe', '12–18', '19–26', 'zyskowne', 'falszywe', 'inwest')})
        w.append(d)
    C = pd.DataFrame(w); print(C.iloc[:, :10].round(2).to_string(index=False)); print(C.iloc[:, [0, *range(10, C.shape[1])]].round(2).to_string(index=False)); C.round(3).to_csv('../wyniki/r231_wejscia.csv', index=False); s = SR.loc['2012-02':'2026-11'].values; print('SPY', [round(v, 2) for v in st(s)], [round(st(SR.loc[a:b].values)[0], 1) for a, b in (('2012-02', '2018-12'), ('2019-01', '2026-11'))])
