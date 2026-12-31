"""Etap 268: kontrola puli od 10 mld USD: długość historii, transakcje, niezależny rachunek."""
from d257_tempo import *   # noqa: F403
from d276_kazdy_zakres import mies_
if __name__ == '__main__':
    H, d0 = historia(); u = pd.read_parquet('uniwersum178.parquet'); j_ = {t: j for j, t in enumerate(TK)}; KA, RA, ST_, PU = {}, {}, {}, {}; T0 = ('2012-02', '2026-11'); OK = pd.period_range(*T0, freq='M')
    for y, g in u.groupby('rok'): v = np.zeros(len(TK)); g = g[g.t.isin(j_)]; v[[j_[t] for t in g.t]] = g.kap.values; KA[y] = v
    EV = []; zg = []; rng = np.random.default_rng(3)
    with np.errstate(all='ignore'):
        for m in pd.period_range('2012-01', '2026-11', freq='M'):
            i = IDX.get_loc(m); k = d0 + i; y = m.year; i0 = max(IDX.get_loc(pd.Period(f'{y}-01', 'M')) - 1, 0); kap = np.nan_to_num(np.where(FIN[i] & FIN[i0], KA[y] * np.exp(CUM[i] - CUM[i0]), np.where(FIN[i], KA[y], 0))); ko = np.argsort(-kap, kind='stable'); ko = ko[kap[ko] > 0]; h = H[k - 120:k + 1][:, ko]; r, c, dz = mies_(h, 1); la = (120 - np.isfinite(h).argmax(0)) / 12; q = np.nonzero(np.isfinite(r) & (r > 0) & (c > .8) & dz)[0]; q = q[np.argsort(-(r * c)[q], kind='stable')]; ST_[m] = {int(ko[a]): la[a] for a in q}
            for pn, w in (('100', np.arange(len(ko)) < 100), ('200', np.arange(len(ko)) < 200), ('od 10 mld', kap[ko] >= 1e10)):
                PU[pn, m] = [int(t) for t in ko[w]]
                for ml in (3, 5, 7, 9.9): RA.setdefault(f'{pn}|{ml}', {})[m] = L = [int(ko[a]) for a in q if w[a] and la[a] >= ml]
                for ml in (3, 9.9):
                    L = RA[f'{pn}|{ml}'][m][:10]
                    if i + 12 < len(RW) and L: z = np.prod(1 + RW[i + 1:i + 13], 0) - 1; EV.append((pn, ml, m.year, z[L].mean(), z[PU[pn, m]].mean(), np.mean([la_ for t in L for la_ in [ST_[m][t]]])))
            a = rng.choice(q); yy = h[:, a]; g = np.isfinite(yy); x = np.arange(121)[g]; b, s0 = np.polyfit(x, yy[g], 1); kan = 2 * np.std([b * n_ for n_ in range(36)]); zg.append((abs(np.exp(12 * b) - 1 - r[a]), abs((np.abs(yy[g] - s0 - b * x) <= kan).mean() - c[a])))
    print('regresja: największa różnica wobec polyfit (wzrost, czas)', np.max(zg, 0)); ini48(RA, {}); DR = {}
    import d257_tempo as DT; DT.RN, DT.WN = RA, {}; T = []; Y = np.array([m.year for m in OK])
    for n in RA:
        X = [DT.bieg48((n, 10, 10, 3, p, pod, T0, False, ())) for pod in (0, 1) for p in (1, 2, 3)]; md = lambda f, a=0: np.median([f(x[0]) for x in X[a:a + 3]]); T.append(dict(pula=n.split('|')[0], min_lat=n.split('|')[1], CAGR=md(cagr), mn=min(cagr(x[0]) for x in X[:3]), mx=max(cagr(x[0]) for x in X[:3]), DD=md(dd), Sh=md(sh), po_pod=md(cagr, 3), I=md(lambda x: cagr(x[:89])), II=md(lambda x: cagr(x[89:])), r2022=md(lambda x: 100 * (np.prod(1 + x[Y == 2022]) - 1)), spelnia=np.mean([len(v) for v in RA[n].values()]), staz10=np.mean([ST_[m][t] for m, L in RA[n].items() for t in L[:10]])))
    T = pd.DataFrame(T); print(T.round(1).assign(Sh=T.Sh.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r319_kontrola.csv', index=False)
    E = pd.DataFrame(EV, columns=['pula', 'min', 'rok', 'top', 'pula_r', 'staz']); E['r'] = E.top - E.pula_r; g = E.groupby(['pula', 'min', 'rok'])[['top', 'pula_r', 'r']].mean().groupby(['pula', 'min']); print('12 miesięcy po wyborze: dziesiątka, cała pula, różnica (pp), lat na plus'); print((100 * g.mean()).round(1).assign(plus=(100 * g.r.apply(lambda x: (x > 0).mean())).round(0)))
    # niezależny rachunek: słownik pozycji, bez bieg48
    def prosty(n, prz):
        ak, got, out, tr = {}, 1., [], []
        for a, m in enumerate(OK):
            i = IDX.get_loc(m - 1); W0 = got + sum(p[0] for p in ak.values())
            if a == 0 or ((m - 1).month - prz) % 3 == 0:
                top = RA[n][m - 1][:10]
                for t in [t for t in ak if t not in top or not FIN[i, t]]: v, s_, d_ = ak.pop(t); got += v * .999; tr.append((TK[t], str(d_), str(m - 1), v / s_ - 1, s_))
            else:
                for t in [t for t in ak if not FIN[i, t]]: v, s_, d_ = ak.pop(t); got += v * .999; tr.append((TK[t], str(d_), str(m - 1) + ' znika', v / s_ - 1, s_))
            for t in RA[n][m - 1][:10]:
                if len(ak) < 10 and t not in ak and got > 1e-6: s_ = min(W0 / 10, got); got -= s_; ak[t] = [s_ * .999, s_, m - 1]
            for t in ak: ak[t][0] *= 1 + RW[i + 1, t]
            out.append((got + sum(p[0] for p in ak.values())) / W0 - 1)
        return np.array(out), tr
    for n in ('100|3', 'od 10 mld|3', 'od 10 mld|9.9'):
        w = [prosty(n, p) for p in (1, 2, 3)]; print(n, 'niezależnie:', [(round(cagr(x), 1), round(dd(x))) for x, _ in w])
        if n == 'od 10 mld|3': tr = pd.DataFrame(w[0][1], columns=['t', 'kupno', 'sprzedaz', 'wynik', 'wklad']); print('transakcji', len(tr), 'na plus %', round(100 * (tr.wynik > 0).mean()), 'średnio %', round(100 * tr.wynik.mean(), 1), 'mediana', round(100 * tr.wynik.median(), 1), 'znika', tr.sprzedaz.str.contains('znika').sum()); print(tr.sort_values('wynik').head(14).round(2).to_string(index=False)); print(tr.sort_values('wynik').tail(6).round(2).to_string(index=False))
    n = 'od 10 mld|3'; sk = [(TK[t], str(m), round(100 * RW[IDX.get_loc(m) + 1, t])) for m in RA[n] if IDX.get_loc(m) + 1 < len(RW) for t in RA[n][m][:10] if not -.6 < RW[IDX.get_loc(m) + 1, t] < 1]; print('miesiące poza −60…+100 % w dziesiątkach:', sk[:20], len(sk)); print('pula po równo', {pn: (round(cagr(z), 1), round(dd(z))) for pn in ('100', '200', 'od 10 mld') for z in [np.array([RW[IDX.get_loc(m)][PU[pn, m - 1]].mean() for m in OK])]})
