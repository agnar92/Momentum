"""Etap 228: szybsza reakcja listy z linią 30 tyg. (symulacja tygodniowa)."""
from d226_cem10_linia import *   # noqa: F403
def bez_przyszlosci(L, km, zr):   # spółki bez prawdziwych tygodni: między końcami miesięcy ostatnia znana cena
    L = L.copy(); LM = np.where(FIN, CUM, np.nan)
    for t in np.nonzero(zr == 1)[0]:
        y = np.full(len(L), np.nan); f = np.nonzero(FIN[:, t])[0]; y[km[f]] = LM[f, t]; L[:, t] = pd.Series(y).ffill(limit=6).values
    return L
def nachyl(L, W):   # nachylenie, zmienność tygodniowa i R2 dla każdego tygodnia
    K, V, R = (np.full(L.shape, np.nan, np.float32) for _ in range(3)); q0 = np.arange(W)[:, None]
    for i in range(W - 1, len(L)):
        Y = L[i - W + 1:i + 1]; g = np.isfinite(Y); n = g.sum(0); u = (n >= .86 * W) & g[-1]; Y, g = Y[:, u], g[:, u]
        if not u.any(): continue
        n = n[u]; x = q0 * g; Y0 = np.where(g, Y, 0); mx, my = x.sum(0) / n, Y0.sum(0) / n; dx, dy = np.where(g, q0 - mx, 0), np.where(g, Y - my, 0); b = (dx * dy).sum(0) / (dx * dx).sum(0); K[i, u] = b; R[i, u] = (dx * dy).sum(0) ** 2 / ((dx * dx).sum(0) * np.maximum((dy * dy).sum(0), 1e-12)); V[i, u] = np.nanstd(np.diff(Y, axis=0), axis=0)
    return K, V, R
def ini14(*a): global LZ, SC, PM, MC, BR, SM, KMS, OST; LZ, SC, PM, MC, BR, SM, KMS, OST = a
def tyg(a):   # -> stopy miesięczne
    o, (od, do), bez = a; N = 10; i0, i1 = KMS[IDX.get_loc(pd.Period(od, 'M') - 1)], KMS[IDX.get_loc(pd.Period(do, 'M'))]; bz = set(bez); S_ = SC[o.get('sc', 'k30')]; co = o.get('co', 'm'); w, sz, cash, eq, zak = {}, {}, 1., [], 0; cien = []; lp = {}; me = set(KMS)
    for i in range(i0, i1 + 1):
        if i > i0:
            for t in w: p = LZ[i, t]; w[t] *= np.exp(p - lp[t]) if np.isfinite(p) else 1; lp[t] = p if np.isfinite(p) else lp[t]; sz[t] = max(sz[t], lp[t])
        tot = cash + sum(w.values()); eq.append(tot); ob = 0.
        if i == i1: break
        gl = co == 't' or i in me or (co == '2t' and (i - i0) % 2 == 0); wt = []
        for t in w:
            if not np.isfinite(LZ[i, t]): wt.append(t)
            elif 'stop' in o and lp[t] - sz[t] < np.log(1 - o['stop']): wt.append(t)
            elif 'sma' in o and LZ[i, t] < SM[i, t]: wt.append(t)
        if gl:
            P = PM[MC[i]]; v = S_[i, P]; g = np.isfinite(v); r = P[g][np.argsort(-v[g], kind='stable')]; r = r[~np.isin(r, bez)] if bz else r; r = r.tolist(); dal = set(r[:o.get('prog', 30)]); wt += [t for t in w if t not in dal and t not in wt]
        for t in wt: x = w.pop(t); cash += x; ob += x
        slab = 'wlasna' in o and len(eq) >= 26 and tot < np.mean(eq[-26:])
        if gl and not (slab and o['wlasna'] == 'stop'):
            il = pd.Series([BR[t] for t in w]).value_counts().to_dict() if 'branza' in o else {}
            for t in r[:30]:
                if len(w) >= N: break
                if t in w or t in wt or ('sma' in o and LZ[i, t] < SM[i, t]) or il.get(BR[t], 0) >= o.get('branza', 99): continue
                x = min(tot / N, cash)
                if x <= 1e-9: break
                cash -= x; w[t] = x; lp[t] = sz[t] = LZ[i, t]; ob += x; zak += 1; il[BR[t]] = il.get(BR[t], 0) + 1
        cash -= .001 * ob
    e = pd.Series(eq, index=range(i0, i1 + 1)); k = [q for q in KMS if i0 <= q <= i1]; m = e.loc[k].values; r = m[1:] / m[:-1] - 1
    if 'vt' in o: s = np.r_[0, 0, 0, 0, 0, 0, r]; f = np.array([min(1, o['vt'] / max(s[j:j + 6].std() * 12 ** .5, .01)) if j >= 6 else 1 for j in range(len(r))]); r = f * r
    if o.get('wlasna') == 'pol': f = np.array([.5 if j >= 6 and m[j] < e.loc[k[j] - 25:k[j]].mean() else 1 for j in range(len(r))]); r = f * r - .001 * np.abs(np.diff(np.r_[1, f]))
    if 'spy' in o: r = .5 * r + .5 * SR.loc[od:do].values
    return r, zak / len(r) * 12
def branza(s): return 'energia' if 1200 <= s < 1400 or 2900 <= s < 3000 else 'technologia' if 3570 <= s < 3580 or 3660 <= s < 3680 or 7370 <= s < 7380 or 3820 <= s < 3830 or s == 3559 else 'zdrowie' if 2830 <= s < 2840 or 3840 <= s < 3852 or 8000 <= s < 8100 else 'finanse' if 6000 <= s < 6800 else str(int(s) // 100) if s == s else 'brak'
if __name__ == '__main__':
    rk = przygotuj()[0]['kąt']; L, km, zr = tygodnie(); km = np.asarray(km); L = bez_przyszlosci(L, km, zr); K30, V30, R30 = nachyl(L, 30); sc = {'k30': K30, 'k30v': K30 / np.maximum(V30, .005), 'k30r': K30 * R30, 'k20': nachyl(L, 20)[0], 'k13': nachyl(L, 13)[0]}; sm = pd.DataFrame(L).rolling(10, min_periods=8).mean().values; ok = [IDX.get_loc(m) for m in rk]; kms = [int(k) for k in km]; mc = {}; ms = sorted(rk)
    for j, m in enumerate(ms):
        a = km[IDX.get_loc(m)]; b = km[IDX.get_loc(ms[j + 1])] if j + 1 < len(ms) else len(L)
        for i in range(a, b): mc[i] = m
    u = pd.read_parquet('uniwersum178.parquet').drop_duplicates('t', keep='last').set_index('t').sic; br = [branza(float(u.get(t, np.nan) or np.nan)) for t in TK]; print('bez prawdziwych tygodni w puli %:', round(100 * np.mean([np.mean(zr[rk[m]] == 1) for m in ms if m.year >= 2012]), 1))
    V = [('baza: 30 tyg., co miesiąc, poza 30', {}), ('przegląd co 2 tyg.', dict(co='2t')), ('przegląd co tydzień', dict(co='t')), ('linia 20 tyg.', dict(sc='k20')), ('linia 20 tyg., co tydzień', dict(sc='k20', co='t')), ('linia 13 tyg.', dict(sc='k13')), ('linia 13 tyg., co tydzień', dict(sc='k13', co='t')), ('sprzedaż poza 15, co tydzień', dict(co='t', prog=15)), ('stop −15 % od szczytu', dict(stop=.15)), ('stop −25 % od szczytu', dict(stop=.25)), ('sprzedaż pod średnią 10 tyg.', dict(sma=1)), ('nachylenie ÷ zmienność', dict(sc='k30v')), ('nachylenie × R²', dict(sc='k30r')), ('najwyżej 3 z branży', dict(branza=3)), ('lista pod własną średnią: bez zakupów', dict(wlasna='stop')), ('lista pod własną średnią: połowa', dict(wlasna='pol')), ('cel zmienności 25 %', dict(vt=.25)), ('cel zmienności 15 %', dict(vt=.15)), ('pół lista, pół S&P 500', dict(spy=1))]
    rng = np.random.default_rng(219); PL = [tuple(np.nonzero(rng.random(len(TK)) < .5)[0]) for _ in range(20)]; s = SR.loc[T1[0]:T1[1]].values
    with mp.Pool(initializer=ini14, initargs=(L, sc, rk, mc, br, sm, kms, 0)) as p: R = p.map(tyg, [(v, T1, ()) for _, v in V], 1); R8 = p.map(tyg, [(v, T8, ()) for _, v in V], 1); H_ = p.map(tyg, [(v, T1, q) for _, v in V for q in PL], 2)
    a, b = 107, 143; W = pd.DataFrame([dict(n=v[0], CAGR=cagr(r[0]), DD=dd(r[0]), Sh=sh(r[0]), I=cagr(r[0][:89]), II=cagr(r[0][89:]), r21_23=cagr(r[0][a:b]), dd21=dd(r[0][a:b]), poza21=cagr(np.r_[r[0][:a], r[0][b:]]), pol50=np.median([cagr(x[0]) for x in H_[20 * j:20 * j + 20]]), polSh=np.median([sh(x[0]) for x in H_[20 * j:20 * j + 20]]), polDD=np.median([dd(x[0]) for x in H_[20 * j:20 * j + 20]]), c08=cagr(r8[0]), dd08=dd(r8[0]), t=nw(r[0] - R[0][0]) if j else np.nan, zakupy=r[1]) for j, (v, r, r8) in enumerate(zip(V, R, R8))]); print('SPY', round(cagr(s), 1), round(sh(s), 2), '2021-23', round(cagr(s[a:b]), 1)); print(W.round(1).assign(Sh=W.Sh.round(2), polSh=W.polSh.round(2)).to_string(index=False)); W.round(3).to_csv('../wyniki/r278_szybciej.csv', index=False)
