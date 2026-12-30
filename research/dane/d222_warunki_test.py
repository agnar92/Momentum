"""Etap 222: warunki fundamentalne użytkownika (ROE albo ROIC) + wybór linią 30 tyg. albo Ichimoku."""
from d217_trzy_uzycia import *   # noqa: F403
OK_ = ('2014-02', '2026-11'); WA = ('przychody 5 lat > 50 %', 'przychody rok > 5 %', 'zysk rok > 5 %', 'ROE > 15 %', 'dług ÷ kapitał 0–1', 'wolna gotówka > 0')
def warunki():
    a = pd.read_parquet('warunki222.parquet'); a['m'] = pd.PeriodIndex(a.D, freq='M'); po = lambda x: x.where(x > 0); a['roe'] = a.ni0 / po(a['eq']); a['roic'] = a.ebit / po(a['eq'] + a.dlug.fillna(0)); a['de'] = a.dlug / a['eq']; a['fcf'] = a.ocf - a.capex; a['gz'] = np.where(a.ni1 > 0, a.ni0 / a.ni1 - 1, np.where((a.ni1 <= 0) & (a.ni0 > 0), 9., np.where(a.ni1.isna() | a.ni0.isna(), np.nan, -1)))
    W = pd.DataFrame({WA[0]: a.g5 > 1.5, WA[1]: a.g1 > 1.05, WA[2]: a.gz > .05, WA[3]: a.roe > .15, WA[4]: (a.de >= 0) & (a.de < 1), WA[5]: a.fcf > 0, 'ROIC > 15 %': a.roic > .15, 'pełne': a[['g5', 'g1', 'gz', 'roe', 'de', 'fcf']].notna().all(axis=1)}); W['g5r'] = a.g5 > 1.5 ** 5; W['m'], W['t'], W['roe'], W['roic'] = a.m, a.t, a.roe, a.roic; return {m: g.drop_duplicates('t').set_index('t') for m, g in W.groupby('m')}
def ini11(*a): global KAN, CEL, EN; KAN, CEL, EN = a
def bieg11(a):   # KAN[pula][m] = spółki spełniające; CEL[r][m] = wartość dla wszystkich TK (większa = lepsza)
    pul, r_, N, tryb, bez, z = a; rng = np.random.default_rng(z); w, out, wk, zak, il = {}, [], {}, 0, []
    for m in pd.period_range(*OK_, freq='M'):
        d = m - 1; i = IDX.get_loc(d); P = KAN[pul][d]; P = P[~np.isin(P, bez)] if len(bez) else P; st = dict(w); il.append(len(P))
        if r_ in ('wszystkie', 'W1'): L = P if r_ == 'wszystkie' else P[EN['W1'][i, P]]; w = {t: 1 / max(len(L), 10) for t in L}
        else:
            v = CEL[r_][d] if r_ != 'los' else rng.random(len(TK)); baza = np.union1d(P, np.array(list(w), int)) if tryb == 'zakup' else P; u = baza[np.isfinite(v[baza])]; u = u[np.argsort(-v[u], kind='stable')]; dal = set(u[:3 * N]) if r_ != 'los' else set(P); w = {t: 1 for t in w if t in dal and FIN[i, t]}; sp = set(P)
            for t in u:
                if len(w) >= N: break
                if t in sp and t not in w: w[t] = 1; zak += 1
            w = {t: 1 / N for t in w}
        ob = sum(abs(w.get(t, 0) - st.get(t, 0)) for t in {*w, *st}); x = RW[i + 1]; g = sum(q * x[t] for t, q in w.items()); out.append(g - .001 * ob)
        for t, q in w.items(): wk[t] = wk.get(t, 0) + q * x[t]
        w = {t: q * (1 + x[t]) / (1 + g) for t, q in w.items()}
    return np.array(out), sorted(wk, key=wk.get)[::-1], zak / len(out) * 12, np.mean(il)
if __name__ == '__main__':
    rk, en, ex = przygotuj(); Lw_, km, _ = tygodnie(); ci = cechy_i(Lw_, km); WR = warunki(); ks = sorted(WR); AM = pd.period_range('2014-01', '2026-10', freq='M')
    with mp.Pool() as p: BT = dict(zip(AM, p.starmap(beta, [(IDX.get_loc(m), np.arange(len(TK)), 60) for m in AM])))
    F_ = lambda *k: (lambda g: g[list(k)].all(axis=1)); ROE6, ROIC6 = list(WA), [('ROIC > 15 %' if k == WA[3] else k) for k in WA]; PUL = {'cała pula': None, 'pełne dane': F_('pełne'), 'warunki z ROE': F_(*ROE6), 'warunki z ROIC': F_(*ROIC6)} | {f'bez: {k}': F_('pełne', *[q for q in ROE6 if q != k]) for k in WA} | {f'tylko: {k}': F_('pełne', k) for k in (*WA, 'ROIC > 15 %')}
    kan = {n: {} for n in PUL} | {n + ', beta < 2': {} for n in ('cała pula', 'warunki z ROE', 'warunki z ROIC')}; cel = {q: {} for q in ('linia', 'chmura', 'ROE', 'ROIC')}; g5r = []
    for m in AM:
        P = pula('10mld', m); P = P[FIN[IDX.get_loc(m), P]]; G = WR[max(k for k in ks if k <= m)].reindex([TK[t] for t in P]); b = np.nan_to_num(BT[m][P], nan=9) < 2
        for n, f in PUL.items():
            u = np.ones(len(P), bool) if f is None else (lambda s: s.fillna(False).astype(bool).values)(f(G.fillna(False))); kan[n][m] = P[u]
            if n + ', beta < 2' in kan: kan[n + ', beta < 2'][m] = P[u & b]
        z = lambda P_, v: (lambda o: (o.__setitem__(P_, v), o)[1])(np.full(len(TK), np.nan)); i = IDX.get_loc(m); j = km[i]; Y = Lw_[j - 29:j + 1]; q = np.arange(30) - 14.5; ok_ = np.isfinite(Y).sum(0) >= 26; Yc = np.where(np.isfinite(Y), Y, np.nanmean(np.where(np.isfinite(Y), Y, np.nan), 0)); cel['linia'][m] = np.where(ok_, q @ (Yc - Yc.mean(0)) / (q @ q), np.nan); cel['chmura'][m] = ci['od chmury'][i]; cel['ROE'][m] = z(P, G.roe.values.astype(float)); cel['ROIC'][m] = z(P, G.roic.values.astype(float)); g5r.append(F_('pełne', 'g5r', *ROE6[1:])(G.fillna(False)).fillna(False).astype(bool).sum())
    s = SR.loc[OK_[0]:OK_[1]].values; h = len(s) // 2; print('SPY', round(cagr(s), 1), round(dd(s)), round(sh(s), 2), round(cagr(s[:h]), 1), round(cagr(s[h:]), 1)); print('średnio spółek', {n: round(np.mean([len(v) for v in k.values()])) for n, k in kan.items()}, '; przy 50 % ROCZNIE przez 5 lat:', np.mean(g5r).round(1))
    G4 = ('cała pula', 'pełne dane', 'warunki z ROE', 'warunki z ROIC', 'cała pula, beta < 2', 'warunki z ROE, beta < 2', 'warunki z ROIC, beta < 2'); V = [(p_, r_, N, tr) for p_ in G4 for r_, N, tr in [('wszystkie', 0, ''), ('W1', 0, '')] + [(q, N, '') for q in ('linia', 'chmura') for N in (10, 20)] + [('linia', 10, 'zakup'), ('chmura', 10, 'zakup'), ('ROE', 10, ''), ('ROIC', 10, '')]] + [(p_, r_, N, '') for p_ in PUL if ':' in p_ for r_, N in (('wszystkie', 0), ('linia', 10), ('chmura', 10))]
    rng = np.random.default_rng(222); PL = [np.nonzero(rng.random(len(TK)) < .5)[0] for _ in range(40)]; KL = [v for v in V if v[0] in G4 and v[1] in ('wszystkie', 'linia', 'chmura') and v[3] == '' and 'dane' not in v[0]]
    with mp.Pool(initializer=ini11, initargs=(kan, cel, en)) as p: R = p.map(bieg11, [(*v, (), 0) for v in V], 2); B = p.map(bieg11, [(*v, tuple(r[1][:10]), 0) for v, r in zip(V, R)], 2); H_ = p.map(bieg11, [(*v, tuple(z), 0) for v in KL for z in PL], 8); LO = {q: [cagr(r[0]) for r in p.map(bieg11, [(q, 'los', 10, '', (), z) for z in range(30)], 3)] for q in ('cała pula', 'warunki z ROE', 'warunki z ROIC')}
    po = {v: H_[40 * j:40 * j + 40] for j, v in enumerate(KL)}; T = pd.DataFrame([dict(pula=v[0], wybor=v[1], N=v[2] or 'wsz.', sprzedaz=v[3], CAGR=cagr(r[0]), DD=dd(r[0]), Sh=sh(r[0]), I=cagr(r[0][:h]), II=cagr(r[0][h:]), bez10=cagr(b[0]), pol50=np.median([cagr(x[0]) for x in po[v]]) if v in po else np.nan, pol10=np.quantile([cagr(x[0]) for x in po[v]], .1) if v in po else np.nan, polDD=np.median([dd(x[0]) for x in po[v]]) if v in po else np.nan, t_SPY=nw(r[0] - s), zakupy=r[2], spolek=r[3], top=' '.join(TK[t] for t in r[1][:4])) for v, r, b in zip(V, R, B)]); T.round(3).to_csv('../wyniki/r272_warunki.csv', index=False); print(T.round(1).assign(Sh=T.Sh.round(2)).to_string(index=False)); print('losowe 10:', {k: np.quantile(q, [.1, .5, .9]).round(1).tolist() for k, q in LO.items()})
    m = AM[-1]; print('dziś', m, {n: (len(kan[n][m]), [TK[t] for t in kan[n][m][np.argsort(-np.nan_to_num(cel['linia'][m][kan[n][m]], nan=-9))][:12]]) for n in ('warunki z ROE', 'warunki z ROIC')})
