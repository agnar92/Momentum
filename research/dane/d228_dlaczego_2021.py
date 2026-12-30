"""Etap 227: dlaczego lista z linią 30 tyg. stała w miejscu w latach 2021–2023 (opis, bez wyboru reguł)."""
from d226_cem10_linia import *   # noqa: F403
def slad(rk, okr, N=10):   # jak bieg13('linia'), ale zapisuje transakcje i skład
    w, bs, po, cash, tr, sk = {}, {}, {}, 1., [], []
    for m in pd.period_range(*okr, freq='M'):
        d = m - 1; i = IDX.get_loc(d); r = list(rk[d]); r30 = set(r[:30]); tot = cash + sum(w.values())
        for t in list(w):
            if not (t in r30 and FIN[i, t]): x = w.pop(t); cash += x; tr.append((po.pop(t), d, TK[t], x / bs.pop(t) - 1))
        for t in [t for t in r[:30] if t not in w][:N - len(w)]:
            x = min(tot / N, cash)
            if x > 1e-9: cash -= x; w[t] = bs[t] = x; po[t] = d
        x_ = RW[i + 1]; sk += [(m, TK[t], v / tot, v / tot * x_[t], x_[t]) for t, v in w.items()]; w = {t: v * (1 + x_[t]) for t, v in w.items()}
    return pd.DataFrame(tr, columns=['kupno', 'sprz', 't', 'z']), pd.DataFrame(sk, columns=['m', 't', 'w', 'wkl', 'r'])
if __name__ == '__main__':
    rk = przygotuj()[0]['kąt']; tr, sk = slad(rk, T1); OK3 = {'2012–2020': ('2012-02', '2020-12'), '2021–2023': ('2021-01', '2023-12'), '2024–2026': ('2024-01', '2026-11')}; o = []
    for n, (a, b) in OK3.items():
        M = pd.period_range(a, b, freq='M'); T = tr[(tr.sprz >= a) & (tr.sprz <= b)]; k = [IDX.get_loc(m - 1) for m in M]; v = lambda f: np.array([np.nanmean(RW[i + 1][f(rk[m - 1])]) for i, m in zip(k, M)]); w10, w30, pul, sl = v(lambda r: r[:10]), v(lambda r: r[:30]), v(lambda r: r), v(lambda r: r[-30:]); sp = SR.loc[a:b].values; zost = [len(set(rk[m - 1][:10]) & set(rk[m + 2][:30])) for m in M if m + 2 in rk]
        o.append(dict(okres=n, SPY=cagr(sp), pula=cagr(pul), pierwsze10=cagr(w10), pierwsze30=cagr(w30), najslabsze30=cagr(sl), transakcji=len(T), na_plus=100 * (T.z > 0).mean(), sr_zysk=100 * T.z[T.z > 0].mean(), sr_strata=100 * T.z[T.z <= 0].mean(), max_zysk=100 * T.z.max(), ponad50=100 * (T.z > .5).mean(), mies=np.mean([(q.sprz - q.kupno).n for q in T.itertuples()]), po3mies=np.mean(zost)))
    print(pd.DataFrame(o).round(1).T.to_string()); pd.DataFrame(o).round(2).to_csv('../wyniki/r277_okresy.csv', index=False); g = sk[(sk.m >= '2021-01') & (sk.m <= '2023-12')]; c = (g.groupby('t').wkl.sum() * 100).sort_values(); print('najgorsze', c.head(12).round(1).to_dict()); print('najlepsze', c.tail(8).round(1).to_dict())
    for y in ('2020-12', '2021-05', '2021-11', '2022-06', '2022-12', '2023-06', '2023-12'): h = sk[sk.m == y]; print(y, 'skład', ' '.join(h.t), '| wynik mies.', round(100 * h.wkl.sum(), 1))
    r = sk.groupby('m').wkl.sum(); s = SR.reindex(r.index); q = pd.DataFrame(dict(lista=100 * r, SPY=100 * s)).loc['2021-01':'2023-12'].round(1); print(q.nsmallest(8, 'lista').T.to_string()); T = tr[(tr.sprz >= '2021-01') & (tr.sprz <= '2023-12')]; print(T.assign(z=(100 * T.z).round()).nsmallest(12, 'z').to_string(index=False)); print('następny miesiąc po miesiącu listy > +8 %:', round(100 * r['2021-01':'2023-12'].shift(-1)[r['2021-01':'2023-12'] > .05].mean(), 1))
    print('NVDA miejsca', {str(m): (list(rk[m]).index(TI['NVDA']) + 1 if TI['NVDA'] in rk[m] else None) for m in pd.period_range('2022-10', '2024-03', freq='M')})
