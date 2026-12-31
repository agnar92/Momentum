"""Etap 235: czy linia z 30 tygodni podpowiada, kiedy trzymać dowolną własną spółkę."""
import d234_zmniejszanie as Z4
from d234_zmniejszanie import *   # noqa: F403
STN = ('rośnie, nad kanałem', 'rośnie, w kanale', 'rośnie, pod kanałem', 'opada')
def stany_(L, k, idx):   # stan i nachylenie wobec indeksu
    x = np.arange(30) - 14.5; Y = L[k - 29:k + 1]; ok = (np.isfinite(Y).sum(0) >= 27) & np.isfinite(Y[-1]); my = np.nanmean(Y, 0); b = np.nansum(x[:, None] * (Y - my), 0) / (x @ x); s = np.nanstd(Y - my - x[:, None] * b, 0); z = (Y[-1] - my - 14.5 * b) / np.maximum(s, 1e-6); i = idx[k - 29:k + 1]; bi = x @ (i - i.mean()) / (x @ x); return np.where(~ok, -1, np.where(b <= 0, 3, np.where(z > 2, 0, np.where(z < -2, 2, 1)))), b > bi
if __name__ == '__main__':
    zl = {}; stara = Z4.linie; Z4.linie = lambda L, km, ms: (zl.update(L=L, km=km, ms=ms), stara(L, km, ms))[1]; GP_, _, wi, KO, _ = Z4.gpw(); Lw_, km, _ = tygodnie(); km = np.asarray(km); gk = GP_['WIG20+40+80']; sk = json_sklad(); T = []; J = []
    ls = np.interp(np.arange(len(Lw_)), km, np.log(np.cumprod(1 + SR.reindex(IDX).fillna(0).values))); wl = np.log(np.cumprod(1 + np.nan_to_num(wi.values))); kg = [zl['km'][m] for m in wi.index if m in zl['km']]; lw = np.interp(np.arange(len(zl['L'])), kg, wl[[i for i, m in enumerate(wi.index) if m in zl['km']]])
    for kr, L, K, idx, Rf, If, ms, pu, koszt in (('USA', Lw_, {m: km[IDX.get_loc(m)] for m in IDX}, ls, lambda m: np.where(FIN[IDX.get_loc(m)], RW[IDX.get_loc(m)], np.nan), lambda m: SR[m], pd.period_range('2012-01', '2026-10', freq='M'), lambda m: pula('10mld', m), .001), ('GPW', zl['L'], zl['km'], lw, lambda m: gk[1][m], lambda m: wi[m], pd.period_range('2010-01', '2026-10', freq='M'), lambda m: np.array([j for j, t in enumerate(KO) if t[:-3] in sk]), .003)):
        with np.errstate(all='ignore'): SX = {m: stany_(L, K[m], idx) for m in ms}
        RR = np.array([Rf(m + 1) for m in ms]); W = {(s, h): [] for s in (*range(4), 'szybciej', 'wolniej') for h in (1, 3, 6)}; sp = {s: [] for s in (*range(4), 'szybciej', 'wolniej')}
        for q, m in enumerate(ms):
            t = pu(m); st, sz = SX[m][0][t], SX[m][1][t]; t, sz = t[st >= 0], sz[st >= 0]; st = st[st >= 0]
            for h in (1, 3, 6):
                if q + h > len(ms): continue
                r = np.nanprod(1 + RR[q:q + h][:, t], axis=0) - 1; r0 = r.mean()
                for s in W: u = (st == s[0]) if isinstance(s[0], int) else (sz if s[0] == 'szybciej' else ~sz); (W[s].append(r[u].mean() - r0) if s[1] == h and u.sum() else None); (sp[s[0]].extend(r[u]) if s[1] == h == 1 else None)
        for s in sp: a = [np.array(W[s, h]) for h in (1, 3, 6)]; T.append(dict(kraj=kr, stan=STN[s] if isinstance(s, int) else f'linia {s} niż indeks', udzial=100 * len(sp[s]) / sum(len(sp[i]) for i in range(4)), m1=100 * a[0].mean(), m3=100 * a[1].mean(), m6=100 * a[2].mean(), t1=nw(a[0]), t3=nw(a[1]), t6=nw(a[2]), spad15=100 * np.mean(np.array(sp[s]) < -.15)))
        pier = {}
        for q, m in enumerate(ms):
            for t in pu(m): pier.setdefault(int(t), q)
        ZA = {'trzymaj zawsze': None, 'sprzedaj, gdy opada → indeks': (lambda s, z: s == 3, 1), 'sprzedaj, gdy opada → gotówka': (lambda s, z: s == 3, 0), 'sprzedaj, gdy opada lub pod kanałem → indeks': (lambda s, z: s >= 2, 1), 'sprzedaj, gdy wolniej niż indeks → indeks': (lambda s, z: not z, 1)}; O = {n: [] for n in ZA}; II_ = np.array([If(m + 1) for m in ms])
        for t, q0 in pier.items():
            r = RR[q0:q0 + 120, t]; g = np.nonzero(np.isfinite(r) & (r != 0))[0]
            if len(g) < 36: continue
            r = np.nan_to_num(r[:g[-1] + 1]); s = np.array([SX[m][0][t] for m in ms[q0:q0 + len(r)]]); z = np.array([SX[m][1][t] for m in ms[q0:q0 + len(r)]])
            for n, f in ZA.items():
                if f is None: O[n].append((cagr(r), dd(r))); continue
                p = np.array([bool(f[0](a, b)) if a >= 0 else False for a, b in zip(s, z)]); x = np.where(p, II_[q0:q0 + len(r)] * f[1], r) - koszt * 2 * np.abs(np.diff(np.r_[False, p].astype(int))); O[n].append((cagr(x), dd(x)))
        B = np.array(O['trzymaj zawsze'])
        for n, a in O.items(): a = np.array(a); J.append(dict(kraj=kr, zasada=n, spolek=len(a), CAGR=np.median(a[:, 0]), sr=a[:, 0].mean(), DD=np.median(a[:, 1]), zysk_lepszy=100 * np.mean(a[:, 0] > B[:, 0]), spadek_plytszy=100 * np.mean(a[:, 1] > B[:, 1])))
    T, J = pd.DataFrame(T), pd.DataFrame(J); print(T.round(2).to_string(index=False)); print(J.round(1).to_string(index=False)); T.round(3).to_csv('../wyniki/r285_stany.csv', index=False); J.round(3).to_csv('../wyniki/r285_jedna.csv', index=False)
