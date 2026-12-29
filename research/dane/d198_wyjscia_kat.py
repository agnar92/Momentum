"""Etap 205: wyjścia i zarządzanie dla rankingu po kącie linii (8/9/10 mies.), ≥ 10 mld, beta < 2."""
import multiprocessing as mp
from d194_ranking_kata import *   # noqa: F403
SM10 = SMA.values; GW = np.nan_to_num(G.values, nan=0.); KATY = (8, 9, 10); NN = (5, 10, 20)
def s6(*a): global LN, PU, BT; LN, PU, BT = a
def bw(a):
    od, do, W, N, o, zap = a; MM_ = pd.period_range(od, do, freq='M'); w = {}; po = {}; r = np.empty(len(MM_)); got = 1.; tr = []; prz = o.get('fr', 1)
    for q, m in enumerate(MM_):
        d = m - 1; i = IDX.get_loc(d); k, z, _ = LN[d, W, 6]; L = PU[d]; L = L[np.isfinite(k[L])]; L = L[np.argsort(-k[L], kind='stable')]; bt = np.nan_to_num(BT[d], nan=9); Lb = L[bt[L] < 2]; ran = {t: j for j, t in enumerate(Lb)}; ob = 0.; spy = lsp[i] > np.log(np.exp(lsp[i - 9:i + 1]).mean())
        for t in w: po[t]['mx'] = max(po[t]['mx'], GW[i, t])
        if q % prz == 0:
            for t in list(w):
                p = po[t]; c = GW[i, t]; s_ = c <= 0 or not FIN[i, t]
                if o.get('beta', 1) and bt[t] >= 2: s_ = True
                if 'K' in o and ran.get(t, 9999 if o.get('beta', 1) else 0) >= o['K'] * N: s_ = True
                if 'kat' in o and not k[t] > o['kat']: s_ = True
                if 'pol' in o and not k[t] > o['pol'] * p['k']: s_ = True
                if 'z' in o and z[t] < o['z']: s_ = True
                if o.get('sma') and c < SM10[i, t]: s_ = True
                if 'ts' in o and c < p['mx'] * (1 - o['ts']): s_ = True
                if 'sl' in o and c < p['c'] * (1 - o['sl']): s_ = True
                if 'mies' in o and Rx[i, t] <= o['mies']: s_ = True
                if 'czas' in o and i - p['i'] >= o['czas']: s_ = True
                if o.get('rynek') == 'gotówka' and not spy: s_ = True
                if s_: x = w.pop(t); got += x; ob += x; tr.append((c / p['c'] - 1, i - p['i'])); po.pop(t)
            wol = [] if o.get('rynek') and not spy else [t for t in Lb[:3 * N] if t not in w][:N - len(w)]
            if wol and o.get('rowno', 1) == 0: x = got / (N - len(w)); wej = {t: x for t in wol}
            else: wej = {t: 0. for t in wol}
            for t in wol: po[t] = dict(c=GW[i, t], mx=GW[i, t], k=k[t], i=i)
            if o.get('rowno', 1): sta = dict(w); w = {t: 1 / N for t in list(w) + wol}; ob += sum(abs(w[t] - sta.get(t, 0)) for t in w); got = 1 - sum(w.values())
            else: w |= wej; ob += sum(wej.values()); got -= sum(wej.values())
        e = 1.
        if 'vt' in o and w: e = min(1., o['vt'] / max(np.mean([RW[i - 5:i + 1, t] for t in w], 0).std() * 12 ** .5, .01))
        x = RW[i + 1]; g = e * sum(a_ * x[t] for t, a_ in w.items()); r[q] = g - .001 * ob; g0 = sum(a_ * x[t] for t, a_ in w.items()); w = {t: a_ * (1 + x[t]) / (1 + g0) for t, a_ in w.items()}; got = got / (1 + g0)
    return r, (np.array(tr) if zap else len(tr) / len(MM_) * 12)
if __name__ == '__main__':
    AM = pd.period_range('2008-01', '2026-10', freq='M')
    with mp.Pool() as p: LN = dict(p.map(lin, [(m, W, 6) for m in AM for W in KATY], 16)); BT = dict(zip(AM, p.starmap(beta, [(IDX.get_loc(m), np.arange(len(TK)), 60) for m in AM])))
    PU = {m: pula('10mld', m) for m in AM}
    O_ = {f'poza pierwszymi {K}×N': dict(K=K) for K in (1, 2, 3, 5, 10)} | {'kąt ≤ 0': dict(kat=0), 'kąt spadł o połowę od zakupu': dict(pol=.5), 'kurs < −1 odch.': dict(z=-1), 'kurs < −2 odch.': dict(z=-2), 'kurs < średnia 10 mies.': dict(sma=1)} | {f'{int(x * 100)} % od szczytu': dict(ts=x) for x in (.15, .2, .25, .3)} | {f'strata {int(x * 100)} % od zakupu (lub kąt ≤ 0)': dict(sl=x, kat=0) for x in (.15, .2)} | {'po 6 mies.': dict(czas=6), 'po 12 mies.': dict(czas=12), '3×N lub miesiąc ≤ −15 %': dict(K=3, mies=-.15), '3×N lub 20 % od szczytu': dict(K=3, ts=.2), '3×N lub 25 % od szczytu': dict(K=3, ts=.25), '3×N lub średnia 10': dict(K=3, sma=1), '3×N lub kąt ≤ 0': dict(K=3, kat=0), '3×N lub < −2 odch.': dict(K=3, z=-2), '3×N, beta tylko przy zakupie': dict(K=3, beta=0), '5×N, beta tylko przy zakupie': dict(K=5, beta=0), '3×N, przegląd co kwartał': dict(K=3, fr=3), '3×N, bez wyrównywania wag': dict(K=3, rowno=0), '5×N, bez wyrównywania wag': dict(K=5, rowno=0), '3×N + cel zmienności 25 %': dict(K=3, vt=.25), '3×N + cel zmienności 30 %': dict(K=3, vt=.3), '3×N, SPY słaby → bez zakupów': dict(K=3, rynek='stop'), '3×N, SPY słaby → gotówka': dict(K=3, rynek='gotówka'), '5×N + cel zmienności 25 %': dict(K=5, vt=.25), '2×N + cel zmienności 25 %': dict(K=2, vt=.25)}
    T1, T8 = ('2012-02', '2026-11'), ('2008-02', '2012-01'); U9 = [(W, N) for W in KATY for N in NN]; A = [(*T, W, N, o, 0) for T in (T1, T8) for o in O_.values() for W, N in U9]
    with mp.Pool(initializer=s6, initargs=(LN, PU, BT)) as p: R = p.map(bw, A, 6)
    s = SR.loc[T1[0]:T1[1]].values; H = 89; n = len(O_); sh = lambda x: x.mean() / x.std() * 12 ** .5; md = lambda f, X: float(np.median([f(x) for x in X])); T = []; KR = {}
    for j, nz in enumerate(O_): X = [r[0] for r in R[j * 9:j * 9 + 9]]; X8 = [r[0] for r in R[(n + j) * 9:(n + j) * 9 + 9]]; KR[nz] = X; T.append(dict(wyjscie=nz, CAGR=md(cagr, X), DD=md(dd, X), Sharpe=md(sh, X), najg=min(cagr(x) for x in X), Sh_I=md(lambda x: sh(x[:H]), X), Sh_II=md(lambda x: sh(x[H:]), X), I=md(lambda x: cagr(x[:H]), X), II=md(lambda x: cagr(x[H:]), X), l17_23=md(lambda x: cagr(x[59:143]), X), sprzedazy_rok=np.median([r[1] for r in R[j * 9:j * 9 + 9]]), c08=md(cagr, X8), dd08=md(dd, X8), **{f'N{N}': np.median([cagr(X[u]) for u in range(9) if U9[u][1] == N]) for N in NN}, **{f'dd{N}': np.median([dd(X[u]) for u in range(9) if U9[u][1] == N]) for N in NN}))
    T = pd.DataFrame(T); T['r'] = (T.Sh_I.rank(ascending=False) + T.Sh_II.rank(ascending=False)) / 2; print(T.sort_values('Sharpe', ascending=False).round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r255_wyjscia.csv', index=False); print('SPY Sharpe', round(sh(s), 2), round(sh(s[:H]), 2), round(sh(s[H:]), 2)); print('korelacja rang połów', round(T.Sh_I.rank().corr(T.Sh_II.rank()), 2)); a, b = T.loc[T.Sh_I.idxmax()], T.loc[T.Sh_II.idxmax()]; print('wybrane na I:', a.wyjscie, 'w II Sharpe', round(a.Sh_II, 2), 'CAGR', round(a.II, 1), 'miejsce', int(T.Sh_II.rank(ascending=False)[a.name]), '| na II:', b.wyjscie, 'w I', round(b.Sh_I, 2), round(b.I, 1), 'miejsce', int(T.Sh_I.rank(ascending=False)[b.name]), '| mediana wszystkich II', round(T.Sh_II.median(), 2), 'I', round(T.Sh_I.median(), 2)); pd.to_pickle((KR, s, U9), f'{E}/wyj205.pkl')
