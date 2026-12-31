"""Etap 223: miesięczny Kijun (26 mies.) jako sprzedaż spółki i jako hamulec na S&P 500."""
from d218_hamulec import *   # noqa: F403
def kijun_m(Lw, km):   # stan na koniec miesiąca: pod Kijunem / Tenkan < Kijun, miesięcznie i tygodniowo; NaN = brak historii
    C, H, L, _ = hlc(Lw, km); a = np.r_[km[0] - 4, km[:-1]] + 1; f0 = lambda F, X: np.array([F(X[max(p, 0):q + 1], axis=0) if q >= p and q >= 0 else np.full(X.shape[1], np.nan) for p, q in zip(a, km)])
    with np.errstate(all='ignore'): hm, lm = f0(np.nanmax, H), f0(np.nanmin, L)
    f = lambda n, h, l: ((pd.DataFrame(h).rolling(n).max() + pd.DataFrame(l).rolling(n).min()) / 2).values; k, t, kt, c = f(26, hm, lm), f(9, hm, lm), f(26, H, L)[km], C[km]
    return {'KM': (c < k, np.isfinite(k)), 'TKM': (t < k, np.isfinite(k)), 'KT': (c < kt, np.isfinite(kt))}
def ini12(*a): global RK, KI, MA; RK, KI, MA = a
def bieg12(a):
    o, okr, bez = a; N = 10; w, out, wk, zak = {}, [], {}, 0; tryb, zn = o.get('tryb', 'rank'), o.get('zn')
    for m in pd.period_range(*okr, freq='M'):
        d = m - 1; i = IDX.get_loc(d); r = RK[d]; r = r[~np.isin(r, bez)] if len(bez) else r; wsz, d30, d10 = set(r), set(r[:30]), set(r[:10]); st = dict(w); zly = bool(MA[o['rynek']].get(d, False)) if 'rynek' in o else False; h = []
        pod = lambda t: bool(KI[zn][0][i, t]); ma = lambda t: bool(KI[zn][1][i, t])
        for t in w:
            if not FIN[i, t] or t not in wsz: continue
            if tryb == 'rank' or not ma(t): u = t in d30
            else: u = {'lub': t in d30 and not pod(t), 'tylko': not pod(t), 'i30': t in d30 or not pod(t), 'i10': t in d10 or not pod(t)}[tryb]
            if u: h.append(t)
        if zly and o['co'] == 'gotówka': h = []
        if not zly:
            for t in r[:30]:
                if len(h) >= N: break
                if t in h or (tryb in ('lub', 'tylko') and ma(t) and pod(t)): continue
                h.append(t); zak += 1
        w = {t: 1 / N for t in h}; ob = sum(abs(w.get(t, 0) - st.get(t, 0)) for t in {*w, *st}); e = min(1, .25 / max(RW[i - 5:i + 1][:, list(w)].mean(1).std() * 12 ** .5, .01)) if o.get('vt') and w else 1.
        x = RW[i + 1]; g = sum(q * x[t] for t, q in w.items()); out.append(e * g - .001 * ob)
        for t, q in w.items(): wk[t] = wk.get(t, 0) + q * x[t]
        w = {t: q * (1 + x[t]) / (1 + g) for t, q in w.items()}
    return np.array(out), sorted(wk, key=wk.get)[::-1], zak / len(out) * 12
if __name__ == '__main__':
    x = pd.read_parquet('gspc_hlc.parquet'); x.index = pd.to_datetime(x.index)
    def kij(x, dn, naz):   # C < Kijun 26 mies. i 26 tyg.
        mc = (x.index + pd.Timedelta(days=dn)).to_period('M'); g = x.groupby(mc).agg(dict(h='max', l='min', c='last')); K = lambda q: (q.h.rolling(26).max() + q.l.rolling(26).min()) / 2; a = (g.c < K(g)).where(K(g).notna()); b = (x.c < K(x)).where(K(x).notna()); b.index = mc; return {'mies., pod Kijunem': a, 'tydz., pod Kijunem': b.groupby(level=0).last()}
    o, m = sygn(x); o = {**kij(x, 5, ''), **{k: o[k] for k in ('tydz., pod chmurą', 'średnia 10 mies.')}}; r = m.pct_change(); T = []
    for od, do in (('1957-01', '2026-11'), ('1957-01', '1989-12'), ('1990-01', '2026-11')):
        b = r.loc[od:do]; T.append(dict(okres=od[:4] + '–' + do[:4], sygnal='cały czas', CAGR=cagr(b.values), DD=dd(b.values), Sh=sh(b.values)))
        for k, v in o.items(): z = v.shift(1).reindex(b.index).astype(float).fillna(0) > 0; q = np.where(z, 0, b); T.append(dict(okres=od[:4] + '–' + do[:4], sygnal=k, CAGR=cagr(q), DD=dd(q), Sh=sh(q), poza=100 * z.mean(), wyjsc=z.astype(int).diff().clip(lower=0).sum(), po_zlym=1200 * b[z].mean(), po_dobrym=1200 * b[~z].mean()))
    T = pd.DataFrame(T); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r273_indeks.csv', index=False); print(pd.DataFrame({a[:4]: {'S&P': round(dd(r.loc[a:b].values)), **{k: round(dd(np.where(v.shift(1).reindex(r.loc[a:b].index).astype(float).fillna(0) > 0, 0, r.loc[a:b]))) for k, v in o.items()}} for a, b in (('1973-01', '1974-12'), ('1987-08', '1988-12'), ('2000-03', '2003-03'), ('2007-10', '2009-06'), ('2020-01', '2020-12'), ('2022-01', '2023-06'))}).to_string()); print('dziś', {k: (str(v.index[-1]), bool(v.iloc[-1])) for k, v in o.items()})
    rk, _, _ = przygotuj(); rk = rk['kąt']; Lw_, km, _ = tygodnie(); ki = kijun_m(Lw_, np.asarray(km)); y = pd.read_parquet('spy_hlc.parquet'); y.index = pd.to_datetime(y.index); ma = {**spy_ich(), **{k: v.dropna().astype(bool).to_dict() for k, v in kij(y, 6, '').items()}}; s = SR.loc[T1[0]:T1[1]].values; AM = pd.period_range('2012-01', '2026-10', freq='M')
    print('pod mies. Kijunem / bez historii, % : pierwsze 10', [round(100 * np.mean([X[IDX.get_loc(q), rk[q][:10]].mean() for q in AM])) for X in (ki['KM'][0], ~ki['KM'][1])], 'miejsca 31+', [round(100 * np.mean([X[IDX.get_loc(q), rk[q][30:]].mean() for q in AM])) for X in (ki['KM'][0], ~ki['KM'][1])])
    V = [('poza 30 (baza)', {})] + [(f'{n}, {q}', dict(tryb=t, zn=z)) for z, q in (('KM', 'Kijun mies.'), ('KT', 'Kijun tyg.'), ('TKM', 'mies. Tenkan < Kijun')) for t, n in (('lub', 'poza 30 LUB pod'), ('tylko', 'tylko pod'), ('i30', 'poza 30 I pod'), ('i10', 'poza 10 I pod'))] + [(f'hamulec {q}, {c}', dict(rynek=q, co=c)) for q in ('mies., pod Kijunem', 'tydz., pod Kijunem', 'tydz., pod chmurą', 'średnia 10 mies.') for c in ('bez zakupów', 'gotówka')]
    rng = np.random.default_rng(219); PL = [np.nonzero(rng.random(len(TK)) < .5)[0] for _ in range(40)]
    with mp.Pool(initializer=ini12, initargs=(rk, ki, ma)) as p: R = p.map(bieg12, [(v, T1, ()) for _, v in V], 1); B = p.map(bieg12, [(v, T1, tuple(q[1][:10])) for (_, v), q in zip(V, R)], 1); R8 = p.map(bieg12, [(v, T8, ()) for _, v in V], 1); RV = p.map(bieg12, [(dict(v, vt=1), T1, ()) for _, v in V], 1); V8 = p.map(bieg12, [(dict(v, vt=1), T8, ()) for _, v in V], 1); H_ = p.map(bieg12, [(v, T1, tuple(q)) for _, v in V for q in PL], 8)
    W = pd.DataFrame([dict(n=v[0], CAGR=cagr(q[0]), DD=dd(q[0]), Sh=sh(q[0]), I=cagr(q[0][:89]), II=cagr(q[0][89:]), bez10=cagr(b[0]), pol10=np.quantile([cagr(h[0]) for h in H_[40 * j:40 * j + 40]], .1), pol50=np.median([cagr(h[0]) for h in H_[40 * j:40 * j + 40]]), polDD=np.median([dd(h[0]) for h in H_[40 * j:40 * j + 40]]), c08=cagr(a8[0]), dd08=dd(a8[0]), vtC=cagr(x_[0]), vtDD=dd(x_[0]), vt08=cagr(z[0]), vtDD08=dd(z[0]), t_baza=nw(q[0] - R[0][0]) if j else np.nan, zakupy=q[2]) for j, (v, q, b, a8, x_, z) in enumerate(zip(V, R, B, R8, RV, V8))]); print('SPY', round(cagr(s), 1), round(dd(s))); print(W.round(1).assign(Sh=W.Sh.round(2)).to_string(index=False)); W.round(3).to_csv('../wyniki/r273_kijun.csv', index=False)
