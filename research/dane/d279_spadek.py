"""Etap 263: sposoby na mniejszy spadek listy USA z 10 lat."""
import inspect
import json
import d257_tempo as DT
from d257_tempo import *   # noqa: F403
from d276_kazdy_zakres import mies_
SRC = inspect.getsource(DT.bieg48).replace('def bieg48', 'def biegF').replace('[t for t in r if t not in w][:N - len(w)]', '([] if d in SLABY else [t for t in r if t not in w][:N - len(w)])')
def okno(h, o):   # prosta z o miesięcy, reszta jak zasada
    return mies_(h, 1)
def praca(a): return bieg48(a)
def pracaF(a): return biegF(a)
def start_(a, w, s): global RN, WN, SLABY; ini48(a, w); DT.RN, DT.WN = a, w; RN, WN, SLABY = a, w, s; exec(SRC, globals())
if __name__ == '__main__':
    H, d0 = historia(); u = pd.read_parquet('uniwersum178.parquet'); j_ = {t: j for j, t in enumerate(TK)}; KA = {}; T0 = ('2012-02', '2026-11'); OK = pd.period_range(*T0, freq='M')
    for y, g in u.groupby('rok'): v = np.zeros(len(TK)); g = g[g.t.isin(j_)]; v[[j_[t] for t in g.t]] = g.kap.values; KA[y] = v
    se = pd.read_parquet('sektory230.parquet'); SE = {w['t']: w.get('s') for w in json.load(open('../../docs/data/lista.json'))['rows']}; kt = [c for c in se.columns if se[c].dtype == object or str(se[c].dtype).startswith('str')]
    if len(kt) >= 2: SE = {**dict(zip(se[kt[0]], se[kt[1]])), **SE}
    S = [SE.get(t) or f'?{t}' for t in TK]; RA, WA, brak = {}, {}, set(); spy = SR.reindex(pd.period_range('2010-01', IDX[-1], freq='M')).fillna(0); CS = (1 + spy).cumprod(); SLABY = {m for m in CS.index if CS[m] < CS.rolling(10).mean()[m]}
    with np.errstate(all='ignore'):
        for m in pd.period_range('2012-01', IDX[-1], freq='M'):
            i = IDX.get_loc(m); k = d0 + i; y = m.year; i0 = max(IDX.get_loc(pd.Period(f'{y}-01', 'M')) - 1, 0); kap = np.nan_to_num(np.where(FIN[i] & FIN[i0], KA[y] * np.exp(CUM[i] - CUM[i0]), np.where(FIN[i], KA[y], 0))); P = np.argsort(-kap, kind='stable')[:100]; P = P[kap[P] > 0]
            for o in (120, 144, 180): r, uu, dz = mies_(H[k - o:k + 1][:, P], 1); q = np.nonzero(np.isfinite(r) & (r > 0) & (uu > .8) & dz)[0]; RA.setdefault(f'okno{o // 12}', {})[m] = P[q[np.argsort(-(r * uu)[q], kind='stable')]].tolist()
            b = RA['okno10'][m]; brak |= {TK[t] for t in b[:10] if S[t].startswith('?')}
            for c in (2, 3, 4):
                il, L = {}, []
                for t in b:
                    if il.get(S[t], 0) < c: il[S[t]] = il.get(S[t], 0) + 1; L.append(t)
                RA.setdefault(f'sektor{c}', {})[m] = L
            D = np.diff(H[k - 12:k + 1], axis=0); sd = np.nanstd(D, 0); WA[m] = {t: 1 / max(sd[t], .02) for t in b}
    print('bez sektora w dziesiątce:', sorted(brak)); V = {'obecna 10 / 10': ('okno10', 10, 10, False, 0), '15 spółek': ('okno10', 15, 15, False, 0), '20 spółek': ('okno10', 20, 20, False, 0), 'sprzedaż poza 20': ('okno10', 10, 20, False, 0), 'sprzedaż poza 30': ('okno10', 10, 30, False, 0), '20 spółek, poza 30': ('okno10', 20, 30, False, 0), 'prosta z 12 lat': ('okno12', 10, 10, False, 0), 'prosta z 15 lat': ('okno15', 10, 10, False, 0), 'najwyżej 2 z sektora': ('sektor2', 10, 10, False, 0), 'najwyżej 3 z sektora': ('sektor3', 10, 10, False, 0), 'najwyżej 4 z sektora': ('sektor4', 10, 10, False, 0), 'wagi 1/zmienność': ('okno10', 10, 10, True, 0), 'filtr: bez zakupów': ('okno10', 10, 10, False, 1)}
    ST = pd.period_range(T0[0], '2021-12', freq='M')[::3]; zad = {(n, pod, p): (v[0], v[1], v[2], 3, p, pod, T0, v[3], ()) for n, v in V.items() for pod in (0, 1) for p in (1, 2, 3)}; zs = {(n, m): (v[0], v[1], v[2], 3, (m - 1).month, 0, (str(m), T0[1]), v[3], ()) for n, v in V.items() for m in ST}
    with mp.Pool(initializer=start_, initargs=(RA, WA, SLABY)) as p:
        kl = [*zad.items(), *zs.items()]; A = p.map_async(praca, [z for k, z in kl if not V[k[0]][4]], 8); F = p.map_async(pracaF, [z for k, z in kl if V[k[0]][4]], 8); R = dict(zip([k for k, _ in kl if not V[k[0]][4]], [x[0] for x in A.get()])); R |= dict(zip([k for k, _ in kl if V[k[0]][4]], [x[0] for x in F.get()]))
    sl = np.array([(m - 1) in SLABY for m in OK]); s = SR.loc[T0[0]:T0[1]].values; B = {p: R[('obecna 10 / 10', 0, p)] for p in (1, 2, 3)}
    def nakl(x, f):   # część w akcjach f(m) ustalana z danych do końca poprzedniego miesiąca
        z = np.diff(f, prepend=f[0]); return f * x - .001 * np.abs(z)
    def vol(x, cel): return np.array([min(1, cel / max(np.std(x[max(i - 6, 0):i]) * 12 ** .5, 1e-9)) if i >= 6 else 1. for i in range(len(x))])
    def mix(x, c, r):   # stała część, wyrównanie w styczniu
        a, b, o = c, 1 - c, []
        for i, m in enumerate(OK):
            if m.month == 1: t = a + b; a, b = t * c, t * (1 - c)
            t = a + b; a *= 1 + x[i]; b *= 1 + r[i]; o.append((a + b) / t - 1)
        return np.array(o)
    N = {'filtr: wszystko w gotówce': lambda x: nakl(x, 1. - sl), 'część w akcjach 20 % ÷ zmienność': lambda x: nakl(x, vol(x, .2)), 'część w akcjach 25 % ÷ zmienność': lambda x: nakl(x, vol(x, .25)), '70 % listy + 30 % S&P 500': lambda x: mix(x, .7, s), '50 % listy + 50 % S&P 500': lambda x: mix(x, .5, s), '70 % listy + 30 % gotówki': lambda x: mix(x, .7, s * 0), '50 % listy + 50 % gotówki': lambda x: mix(x, .5, s * 0)}
    W = {n: ([R[(n, 0, p)] for p in (1, 2, 3)], [R[(n, 1, p)] for p in (1, 2, 3)]) for n in V} | {n: ([f(B[p]) for p in (1, 2, 3)], None) for n, f in N.items()} | {'S&P 500': ([s] * 3, None)}
    Y = np.array([m.year for m in OK]); T = []
    for n, (X, P_) in W.items():
        md = lambda f, Q=X: np.median([f(x) for x in Q]); st = [cagr(R[(n, m)]) > cagr(SR.loc[str(m):T0[1]].values) for m in ST] if n in V else []
        T.append(dict(wersja=n, CAGR=md(cagr), DD=md(dd), DD_min=min(dd(x) for x in X), DD_max=max(dd(x) for x in X), Sh=md(sh), po_pod=md(cagr, P_) if P_ else np.nan, I=md(lambda x: cagr(x[:89])), II=md(lambda x: cagr(x[89:])), r2022=md(lambda x: 100 * (np.prod(1 + x[Y == 2022]) - 1)), najg12=md(lambda x: 100 * min(np.prod(1 + x[i:i + 12]) - 1 for i in range(len(x) - 11))), starty=100 * np.mean(st) if st else np.nan))
    T = pd.DataFrame(T); T['zysk_na_spadek'] = T.CAGR / -T.DD; print(T.round(1).assign(Sh=T.Sh.round(2), zysk_na_spadek=T.zysk_na_spadek.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r313_spadek.csv', index=False)
    x = B[1]; c = np.cumprod(1 + x); mx = np.maximum.accumulate(c); i = (c / mx).argmin(); print('dołek', OK[i], 'szczyt', OK[c[:i + 1].argmax()], 'S&P 500 wtedy', round(100 * (np.prod(1 + s[c[:i + 1].argmax() + 1:i + 1]) - 1)), '| dziesiątka w szczycie', [(TK[t], S[t]) for t in RA['okno10'][OK[c[:i + 1].argmax()]][:10]])
