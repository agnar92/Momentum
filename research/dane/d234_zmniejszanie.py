"""Etap 231: zmniejszanie zbyt dużej pozycji (USA i GPW) oraz lista z całego WIG."""
from d226_cem10_linia import *   # noqa: F403
def symul(rk, R, Z_, okr, o, koszt, bez=(), pod=0, N=10):   # rk[d] = kolejność; R[m] = stopy; Z_[d] = kurs wobec końca linii
    bz = set(bez); w, bs, ozn, cash, out, mxu, nz, brut, strata = {}, {}, set(), 1., [], [], 0, 0., 0.; ms = pd.period_range(*okr, freq='M'); cz = 0
    for q, m in enumerate(ms):
        d = m - 1; r = [t for t in rk[d] if t not in bz][:30]; r30 = set(r); tot = cash + sum(w.values()); ob = 0.
        def utnij(t, x):
            nonlocal cash, ob, brut, cz
            brut += x * (1 - bs[t] / w[t]); bs[t] *= 1 - x / w[t]; w[t] -= x; cash += x; ob += x; cz += 1
        for t in list(w):
            if t not in r30: utnij(t, w[t]); cz -= 1; w.pop(t); bs.pop(t); ozn.discard(t)
        for t in w:
            u = w[t] / tot
            if 'cap' in o and u > o['cap']: utnij(t, w[t] - o.get('do', 1 / N) * tot)
            elif 'nad' in o:
                z = Z_[d].get(t, 0)
                if z >= o['nad'] and t not in ozn: utnij(t, w[t] / 2); ozn.add(t)
                elif z < o['nad'] / 2: ozn.discard(t)
            elif 'zysk' in o and t not in ozn and w[t] > (1 + o['zysk']) * bs[t]: utnij(t, w[t] / 2); ozn.add(t)
        for t in [t for t in r if t not in w][:N - len(w)]:
            x = min(tot / N, cash)
            if x > 1e-9: cash -= x; w[t] = bs[t] = x; ob += x; nz += 1
        if o.get('rowno'):
            for t in w: b_ = min(tot / N, tot / len(w)); (utnij(t, w[t] - b_) if w[t] > b_ * 1.0001 else None)
        if o and cash > .001 * tot and w:   # reszta do pozycji poniżej 1/N
            br = {t: max(tot / N - w[t], 0) for t in w}; s_ = sum(br.values())
            if s_ > 1e-9: f = min(1, cash / s_); [w.__setitem__(t, w[t] + f * b_) or bs.__setitem__(t, bs[t] + f * b_) for t, b_ in br.items()]; ob += f * s_; cash -= f * s_
        mxu.append(max(w.values(), default=0) / tot); x_ = R[m]; w = {t: v * (1 + x_[t]) for t, v in w.items()}; cash -= koszt * ob; kon = q == len(ms) - 1; t2 = cash + sum(w.values())
        if pod and (m.month == 12 or kon):
            if kon: brut += sum(w.values()) - sum(bs.values())
            z = brut + strata; strata = min(z, 0); brut = 0.; f = 1 - .19 * max(z, 0) / t2; w, bs = {t: v * f for t, v in w.items()}, {t: v * f for t, v in bs.items()}; cash *= f; strata *= f; t2 *= f
        out.append(t2 / tot - 1)
    return np.array(out), max(mxu), cz / len(out) * 12, nz / len(out) * 12
def linie(L, km, ms):   # {m: (nachylenie, kurs / koniec linii − 1)} z 30 tygodni
    o = {}; x = np.arange(30) - 14.5
    for m in ms:
        Y = L[km[m] - 29:km[m] + 1]; ok = np.isfinite(Y).sum(0) >= 27; ok &= np.isfinite(Y[-1]); my = np.nanmean(Y, 0); b = np.nansum(x[:, None] * (Y - my), 0) / (x @ x); o[m] = (np.where(ok, b, np.nan), np.where(ok, np.exp(Y[-1] - my - 14.5 * b) - 1, np.nan))
    return o
REG = [('brak (baza)', {}), ('> 15 % → 10 %', dict(cap=.15)), ('> 20 % → 10 %', dict(cap=.2)), ('> 25 % → 10 %', dict(cap=.25)), ('> 30 % → 10 %', dict(cap=.3)), ('> 20 % → 20 %', dict(cap=.2, do=.2)), ('wyrównanie co miesiąc', dict(rowno=1)), ('15 % nad linią → połowa', dict(nad=.15)), ('25 % nad linią → połowa', dict(nad=.25)), ('40 % nad linią → połowa', dict(nad=.4)), ('zysk +100 % → połowa', dict(zysk=1.))]
def ini16(*a): global DANE; DANE = a[0]
def jed(a): n, okr, o, k, bez, pod = a; rk, R, Z_ = DANE[n]; return symul(rk, R, Z_, okr, o, k, bez, pod)
def gpw():
    x = pd.read_parquet('wig231_tyg.parquet'); x['w'] = pd.to_datetime(x.data) + pd.Timedelta(days=6); C = x.pivot_table(index='w', columns='t', values='c', aggfunc='last').sort_index(); O = x.pivot_table(index='w', columns='t', values='obrot', aggfunc='last').reindex(C.index); r_ = C.ffill(limit=4).pct_change(fill_method=None); C = C.where((C > 0) & ~((r_ > 2) | (r_ < -.67))).ffill(limit=4); L = np.log(C.values); mies = (C.index - pd.Timedelta(days=2)).to_period('M'); kon = pd.Series(range(len(C)), index=mies).groupby(level=0).last(); kon = kon[kon.index <= '2026-11']; W_ = pd.DataFrame(C.values[kon.values], index=kon.index, columns=C.columns); R = W_.pct_change(fill_method=None)
    g = pd.read_parquet('wig231.parquet').set_index('data').c; g = g[g.index <= '2026-11-27']; wi = g.groupby(g.index.to_period('M')).last().pct_change().reindex(R.index); OB = O.fillna(0).rolling(26, min_periods=20).median(); ms = [m for m in kon.index if m >= pd.Period('2006-12', 'M')]; ln = linie(L, kon.to_dict(), ms); sk = json_sklad(); idx = np.array([t[:-3] in sk for t in C.columns]); o = {k: {} for k in ('WIG cały', 'WIG obrót ≥ 0,5 mln', 'WIG obrót ≥ 2,5 mln', 'WIG20+40+80')}; Zz = {}; pul = {k: {} for k in o}
    for m in ms:
        j = R.index.get_loc(m); a = R.values[max(0, j - 59):j + 1]; p = wi.values[max(0, j - 59):j + 1]; ok = np.isfinite(a) & np.isfinite(p)[:, None]; n = ok.sum(0); P = np.where(ok, p[:, None], 0); A = np.where(ok, a, 0); mp_, ma_ = P.sum(0) / np.maximum(n, 1), A.sum(0) / np.maximum(n, 1); be = np.where(n >= 24, (np.where(ok, (A - ma_) * (P - mp_), 0)).sum(0) / np.maximum((np.where(ok, (P - mp_) ** 2, 0)).sum(0), 1e-9), 9); b, z = ln[m]; Zz[m] = dict(enumerate(np.nan_to_num(z))); ob = OB.values[kon[m]]
        for k, f in (('WIG cały', True), ('WIG obrót ≥ 0,5 mln', ob >= 5e5), ('WIG obrót ≥ 2,5 mln', ob >= 2.5e6), ('WIG20+40+80', idx)): u = np.nonzero(np.isfinite(b) & (be < 2) & f)[0]; o[k][m] = u[np.argsort(-b[u])].tolist(); pul[k][m] = u
    Rm = {m: np.nan_to_num(R.loc[m].values) for m in R.index}; return {k: (v, Rm, Zz) for k, v in o.items()}, {k: {m: Rm[m][pul[k][m - 1]].mean() for m in ms if m - 1 in pul[k]} for k in o}, wi, list(C.columns), ob
def json_sklad(): import json; d = json.load(open('../../docs/data/gpw_sklad.json')); return set(d['WIG20'] + d['mWIG40'] + d['sWIG80'])
if __name__ == '__main__':
    GP_, PUL, wi, KO, ob = gpw(); rk = przygotuj()[0]['kąt']; Lw_, km, _ = tygodnie(); ln = linie(Lw_, {m: km[IDX.get_loc(m)] for m in rk}, rk); D_ = {'USA': ({m: v[:200].tolist() for m, v in rk.items()}, {m: np.nan_to_num(RW[IDX.get_loc(m)]) for m in IDX}, {m: dict(zip(v[:200].tolist(), np.nan_to_num(ln[m][1][v[:200]]).tolist())) for m, v in rk.items()}), **GP_}; D_['USA'] = ({m: v.tolist() for m, v in rk.items()}, *D_['USA'][1:]); OG, O8 = ('2010-02', '2026-11'), ('2007-02', '2009-12'); rng = np.random.default_rng(219); HP = {'USA': [tuple(np.nonzero(rng.random(len(TK)) < .5)[0].tolist()) for _ in range(20)], 'WIG obrót ≥ 0,5 mln': [tuple(np.nonzero(rng.random(len(KO)) < .5)[0].tolist()) for _ in range(20)]}
    with mp.Pool(initializer=ini16, initargs=(D_,)) as p:
        for kr, okr, o8, k in (('USA', T1, T8, .001), ('WIG obrót ≥ 0,5 mln', OG, O8, .003)):
            R = p.map(jed, [(kr, okr, o, k, (), 0) for _, o in REG], 1); P_ = p.map(jed, [(kr, okr, o, k, (), 1) for _, o in REG], 1); R8 = p.map(jed, [(kr, o8, o, k, (), 0) for _, o in REG], 1); H_ = p.map(jed, [(kr, okr, o, k, q, 0) for _, o in REG for q in HP[kr]], 4); h = len(R[0][0]) // 2
            T = pd.DataFrame([dict(n=n, CAGR=cagr(r[0]), DD=dd(r[0]), Sh=sh(r[0]), I=cagr(r[0][:h]), II=cagr(r[0][h:]), po_pod=cagr(q[0]), maks_udz=100 * r[1], ciec=r[2], zak=r[3], c08=cagr(z[0]), dd08=dd(z[0]), pol50=np.median([cagr(x[0]) for x in H_[20 * j:20 * j + 20]]), polSh=np.median([sh(x[0]) for x in H_[20 * j:20 * j + 20]]), polDD=np.median([dd(x[0]) for x in H_[20 * j:20 * j + 20]]), t=nw(r[0] - R[0][0]) if j else np.nan) for j, ((n, _), r, q, z) in enumerate(zip(REG, R, P_, R8))]); print(kr); print(T.round(1).assign(Sh=T.Sh.round(2), polSh=T.polSh.round(2)).to_string(index=False)); T.round(3).to_csv(f"../wyniki/r281_zmniejszanie_{'usa' if kr == 'USA' else 'gpw'}.csv", index=False)
        G = list(GP_); R = p.map(jed, [(g, OG, {}, .003, (), 0) for g in G], 1); R8 = p.map(jed, [(g, O8, {}, .003, (), 0) for g in G], 1)
    s = wi.loc[OG[0]:OG[1]].values; print('WIG', round(cagr(s), 1), round(dd(s)), round(sh(s), 2)); T = pd.DataFrame([dict(n=g, CAGR=cagr(r[0]), DD=dd(r[0]), Sh=sh(r[0]), I=cagr(r[0][:101]), II=cagr(r[0][101:]), dd08=dd(z[0]), pula=cagr(np.array([PUL[g][m] for m in pd.period_range(*OG, freq='M')])), pulaDD=dd(np.array([PUL[g][m] for m in pd.period_range(*OG, freq='M')])), zak=r[3], spolek_dzis=len(GP_[g][0][pd.Period('2026-11', 'M')])) for g, r, z in zip(G, R, R8)]); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r281_wig.csv', index=False); print('dziś', {g: [KO[t] for t in GP_[g][0][pd.Period('2026-11', 'M')][:10]] for g in G})
