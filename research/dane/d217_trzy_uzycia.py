"""Etap 219b: Ichimoku do wyboru 10 z 30, jako hamulec rynku (SPY) i w mieszance z ROIC."""
from d216_skaner_ichimoku import *   # noqa: F403
def cechy_i(Lw, km):
    C, H, L, n = hlc(Lw, km); f = lambda k: ((pd.DataFrame(H).rolling(k).max() + pd.DataFrame(L).rolling(k).min()) / 2).values; t, k, s = f(9), f(26), f(52); p = lambda v: np.vstack([np.full((26, v.shape[1]), np.nan), v[:-26]]); A, B = p((t + k) / 2), p(s); g, d = np.fmax(A, B), np.fmin(A, B)
    with np.errstate(all='ignore'): W = (C > g) & (t > k); w = np.zeros(C.shape); [w.__setitem__(i, np.where(W[i], w[i - 1] + 1, 0)) for i in range(1, len(C))]; return {q: v[km] for q, v in {'od Kijun': C / k, 'Tenkan − Kijun': t / k, 'od chmury': C / g, 'grubość chmury': g / d, 'trwanie sygnału': w}.items()}
def spy_ich():
    x = pd.read_parquet('spy_hlc.parquet'); x.index = pd.to_datetime(x.index); o = {}   # tydzień SPY liczony od piątku (data = początek), więc kończy się po 6 dniach
    for nz, g in (('tydz.', x), ('mies.', x.groupby((x.index + pd.Timedelta(days=6)).to_period('M')).agg(dict(h='max', l='min', c='last')))):
        f = lambda k: (g.h.rolling(k).max() + g.l.rolling(k).min()) / 2; t, k = f(9), f(26); A, B = ((t + k) / 2).shift(26), f(52).shift(26); st = pd.DataFrame({'pod chmurą': g.c < pd.concat([A, B], axis=1).min(axis=1), 'Tenkan < Kijun': t < k})
        if nz == 'tydz.': st.index = (st.index + pd.Timedelta(days=6)).to_period('M'); st = st.groupby(level=0).last()
        for q in st: o[f'{nz}, {q}'] = st[q].to_dict()
    m = x.c.groupby((x.index + pd.Timedelta(days=6)).to_period('M')).last(); o['średnia 10 mies.'] = (m < m.rolling(10).mean()).to_dict(); return o
def ini10(*a): global RK, EN, EX, CI, MA; RK, EN, EX, CI, MA = a
def bieg10(a):
    o, okr, bez, z = a; N = o.get('N', 10); rng = np.random.default_rng(z or 0); w, out, wk, zak, ek = {}, [], {}, 0, []; czesci = o.get('mix') or [('kąt', N, 'brak')]
    ww = [dict() for _ in czesci]
    for m in pd.period_range(*okr, freq='M'):
        d = m - 1; i = IDX.get_loc(d); st = dict(w); zly = bool(MA[o['rynek']].get(d, False)) if 'rynek' in o else False
        for c, (typ, n, we) in enumerate(czesci):
            r = RK[typ][d]; r = r[~np.isin(r, bez)] if len(bez) else r; h = ww[c]; dal = set(r[:max(3 * n, 30)])
            for t in list(h):
                if not FIN[i, t] or t not in dal or ('wyj' in o and EX[o['wyj']][i, t]): h.pop(t)
            if zly and o.get('tryb') == 'gotówka': h.clear()
            if not zly:
                k = r[:max(30, n)]; k = k[EN[we][i, k]]
                if 'cecha' in o: v = rng.random(len(k)) if o['cecha'] == 'los' else np.nan_to_num(CI[o['cecha']][i, k] * o['kier'], nan=9e9); k = k[np.argsort(v, kind='stable')]
                for t in [t for t in k if t not in h][:n - len(h)]: h[t] = 1; zak += 1
        w = {}; ile = sum(n for _, n, _ in czesci)
        for h in ww:
            for t in h: w[t] = w.get(t, 0) + 1 / ile
        ob = sum(abs(w.get(t, 0) - st.get(t, 0)) for t in {*w, *st}); e = 1.
        if o.get('vt') and w: e = min(1, .25 / max(RW[i - 5:i + 1][:, list(w)].mean(1).std() * 12 ** .5, .01))
        x = RW[i + 1]; g = sum(q * x[t] for t, q in w.items()); out.append(e * g - .001 * ob); ek.append(sum(w.values()))
        for t, q in w.items(): wk[t] = wk.get(t, 0) + q * x[t]
        w = {t: q * (1 + x[t]) / (1 + g) for t, q in w.items()}
    return np.array(out), sorted(wk, key=wk.get)[::-1], zak / len(out) * 12, np.mean(ek)
if __name__ == '__main__':
    rk, en, ex = przygotuj(); Lw_, km, _ = tygodnie(); ci = cechy_i(Lw_, km); ma = spy_ich(); s = SR.loc[T1[0]:T1[1]].values; V = [(f'10 z 30: {q} {"najmniej" if z > 0 else "najwięcej"}', dict(cecha=q, kier=z)) for q in ci for z in (1, -1)]
    V = [('kąt, 10', {}), ('kąt, 20', dict(N=20)), ('kąt, 30', dict(N=30))] + V + [('kąt 10, wyjście też Tenkan < Kijun', dict(wyj='TK')), ('kąt 10, wyjście też pod Kijun', dict(wyj='kijun')), ('kąt 10, wejście W1', dict(mix=[('kąt', 10, 'W1')]))] + [(f'hamulec: {q}, {t}', dict(rynek=q, tryb=t)) for q in ma for t in ('bez zakupów', 'gotówka')] + [('10 kąt + 10 ROIC z W1', dict(mix=[('kąt', 10, 'brak'), ('ROIC', 10, 'W1')])), ('10 kąt + 10 ROIC', dict(mix=[('kąt', 10, 'brak'), ('ROIC', 10, 'brak')])), ('10 ROIC z W1', dict(mix=[('ROIC', 10, 'W1')])), ('10 ROIC', dict(mix=[('ROIC', 10, 'brak')]))]
    rng = np.random.default_rng(219); PL = [np.nonzero(rng.random(len(TK)) < .5)[0] for _ in range(40)]; P2 = [dict(o, vt=1) for _, o in V]
    with mp.Pool(initializer=ini10, initargs=(rk, en, ex, ci, ma)) as p:
        R = p.map(bieg10, [(o, T1, (), 0) for _, o in V], 1); B = p.map(bieg10, [(o, T1, tuple(r[1][:10]), 0) for (_, o), r in zip(V, R)], 1); R8 = p.map(bieg10, [(o, T8, (), 0) for _, o in V], 1); RV = p.map(bieg10, [(o, T1, (), 0) for o in P2], 1); H_ = p.map(bieg10, [(o, T1, tuple(q), 0) for _, o in V for q in PL], 8); LO = p.map(bieg10, [(dict(cecha='los', kier=1), T1, (), z) for z in range(1, 41)], 4)
    T = pd.DataFrame([dict(n=v[0], CAGR=cagr(r[0]), DD=dd(r[0]), Sh=sh(r[0]), I=cagr(r[0][:89]), II=cagr(r[0][89:]), bez10=cagr(b[0]), pol10=np.quantile([cagr(h[0]) for h in H_[40 * j:40 * j + 40]], .1), pol50=np.median([cagr(h[0]) for h in H_[40 * j:40 * j + 40]]), polDD=np.median([dd(h[0]) for h in H_[40 * j:40 * j + 40]]), gorsze_od_SPY=100 * np.mean([cagr(h[0]) < cagr(s) for h in H_[40 * j:40 * j + 40]]), c08=cagr(r8[0]) if 'ROIC' not in v[0] else np.nan, dd08=dd(r8[0]) if 'ROIC' not in v[0] else np.nan, vtC=cagr(x[0]), vtDD=dd(x[0]), vtSh=sh(x[0]), zakupy=r[2], w_akcjach=100 * r[3]) for j, (v, r, b, r8, x) in enumerate(zip(V, R, B, R8, RV))])
    print('SPY', round(cagr(s), 1), round(dd(s))); print(T.round(1).assign(Sh=T.Sh.round(2), vtSh=T.vtSh.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r269_uzycia.csv', index=False); q = [cagr(r[0]) for r in LO]; print('losowa 10 z 30 (10/50/90 %):', np.quantile(q, [.1, .5, .9]).round(1), 'spadek', round(np.median([dd(r[0]) for r in LO])))
