"""Etap 219: skaner spółek + tygodniowe Ichimoku (wejście / wyjście). Przegląd na koniec miesiąca, tylko zakończone tygodnie."""
import itertools
from d213_ichimoku_dobor import *   # noqa: F403
def hlc(Lw, km):   # tygodniowe maks./min. Yahoo (etykieta = poniedziałek -> niedziela po tygodniu); braki = zamknięcie
    ix = pd.date_range('2006-01-01', '2026-12-27', freq='W'); C = np.exp(Lw); H, L = C.copy(), C.copy(); x = pd.read_parquet('tygodniowe_hlc.parquet'); d = pd.to_datetime(x.data).dt.normalize(); x['w'] = d + pd.to_timedelta(6 - d.dt.dayofweek, unit='D'); n = 0
    for t, g in x.groupby('t', observed=True):
        if t not in TI: continue
        j = TI[t]; g = g.drop_duplicates('w', keep='last').set_index('w').reindex(ix); a, b = (g.h / g.c).clip(1, 3).values, (g.l / g.c).clip(.2, 1).values; r1, r2 = np.diff(Lw[:, j]), np.diff(np.log(g.c.values)); u = np.isfinite(r1) & np.isfinite(r2)
        if u.sum() > 60 and np.corrcoef(r1[u], r2[u])[0, 1] > .9: k = np.isfinite(a) & np.isfinite(b); H[k, j] = C[k, j] * a[k]; L[k, j] = C[k, j] * b[k]; n += 1
    return C, H, L, n
TI = {t: j for j, t in enumerate(TK)}
def stany(Lw, km):   # stan Ichimoku na koniec każdego miesiąca
    C, H, L, n = hlc(Lw, km); f = lambda k: ((pd.DataFrame(H).rolling(k).max() + pd.DataFrame(L).rolling(k).min()) / 2).values; t, k, s = f(9), f(26), f(52); a = (t + k) / 2; p = lambda v, o: np.vstack([np.full((o, v.shape[1]), np.nan), v[:-o]]); A, B = p(a, 26), p(s, 26); go, do = np.fmax(A, B), np.fmin(A, B); ok_ = np.isfinite(A) & np.isfinite(B)
    with np.errstate(all='ignore'): W1 = ok_ & (C > go) & (t > k); W2 = W1 & (C > k) & (C > p(C, 26)) & (a > s); W3 = W1 & (C <= 1.05 * k); X = {'TK': t < k, 'chmura': C < do, 'kijun': C < k}
    return {'brak': ok_[km], 'W1': W1[km], 'W2': W2[km], 'W3': W3[km]}, {q: v[km] for q, v in X.items()}, n
WEJ, WYJ, NNN = ('brak', 'W1', 'W2', 'W3'), ('skaner', 'TK', 'chmura', 'kijun', 'skaner|TK'), (10, 20, 0)
SKA = ('kąt 20', 'kąt 30', 'kąt 50', 'kąt 100', 'ROIC 50', 'bez skanera')
def ini9(*a): global RK, EN, EX, Z0; RK, EN, EX, Z0 = a
def bieg9(a):
    ska, we, wy, N, okr, bez, vt = a; ile = int(ska.split()[1]) if ska != 'bez skanera' else 10 ** 6; typ = 'ROIC' if ska.startswith('ROIC') else 'kąt'; prog = max(3 * (N or ile), 30) if typ == 'kąt' and ile < 10 ** 6 else ile if ile < 10 ** 6 else 10 ** 6; w, out, wk, zak, stan_ = {}, [], {}, 0, 0
    for m in pd.period_range(*okr, freq='M'):
        d = m - 1; i = IDX.get_loc(d); r = RK[typ][d]
        if len(bez): r = r[~np.isin(r, bez)]
        st = dict(w); dalej = set(r[:prog])
        for t in list(w):
            zle = not FIN[i, t] or ('skaner' in wy and t not in dalej) or (wy in ('TK', 'skaner|TK') and EX['TK'][i, t]) or (wy in ('chmura', 'kijun') and EX[wy][i, t])
            if zle: w.pop(t)
        k = r[:ile]; k = [t for t in k[EN[we][i, k]] if t not in w]; k = k[:N - len(w)] if N else k; zak += len(k); w = {t: 1 / max(len(w) + len(k), N or 10) for t in [*w, *k]}; stan_ += len(w); ob = sum(abs(w.get(t, 0) - st.get(t, 0)) for t in {*w, *st}); e = 1.
        if vt and w: e = min(1, .25 / max(RW[i - 5:i + 1][:, list(w)].mean(1).std() * 12 ** .5, .01))
        x = RW[i + 1]; g = sum(q * x[t] for t, q in w.items()); out.append(e * g - .001 * ob)
        for t, q in w.items(): wk[t] = wk.get(t, 0) + q * x[t]
        w = {t: q * (1 + x[t]) / (1 + g) for t, q in w.items()}
    return np.array(out), sorted(wk, key=wk.get)[::-1], zak / len(out) * 12, stan_ / len(out)
def przygotuj():
    AM = pd.period_range('2008-01', '2026-10', freq='M'); Lw_, km, zr = tygodnie(); en, ex, n = stany(Lw_, km); print('prawdziwe tygodniowe maks./min.:', n, 'spółek')
    with mp.Pool(initializer=stw, initargs=(Lw_,)) as p, np.errstate(all='ignore'): LN = {k: v for d in p.map(katy, [(m, km[IDX.get_loc(m)]) for m in AM], 8) for k, v in d.items() if k[1] == 30}
    with mp.Pool() as p: BT = dict(zip(AM, p.starmap(beta, [(IDX.get_loc(m), np.arange(len(TK)), 60) for m in AM])))
    FU = fund(); rk = {'kąt': {}, 'ROIC': {}}
    for m in AM:
        P = pula('10mld', m); P = P[np.nan_to_num(BT[m][P], nan=9) < 2]; v = LN[m, 30, 6][0][P]; g = np.isfinite(v); rk['kąt'][m] = P[g][np.argsort(-v[g], kind='stable')]
        f = FU.get(m); v = f['ROIC'].reindex([TK[t] for t in P]).values.astype(float) if f is not None else np.full(len(P), np.nan); g = np.isfinite(v); rk['ROIC'][m] = P[g][np.argsort(-v[g], kind='stable')]
    return rk, en, ex
if __name__ == '__main__':
    rk, en, ex = przygotuj(); AM = [m for m in rk['kąt'] if m.year >= 2012]; print('udział spełniających: cała pula', {k: round(100 * np.mean([en[k][IDX.get_loc(m), rk['kąt'][m]].mean() for m in AM])) for k in WEJ}, 'pierwsze 30', {k: round(100 * np.mean([en[k][IDX.get_loc(m), rk['kąt'][m][:30]].mean() for m in AM])) for k in WEJ})
    KL = [(s, a, b, N) for s, a, b, N in itertools.product(SKA, WEJ, WYJ, NNN) if not (s == 'bez skanera' and (b == 'skaner' or (N == 0 and a == 'brak')))]; s = SR.loc[T1[0]:T1[1]].values
    with mp.Pool(initializer=ini9, initargs=(rk, en, ex, 0)) as p: R = p.map(bieg9, [(*k, T1, (), 0) for k in KL], 3); B = p.map(bieg9, [(*k, T1, tuple(r[1][:10]), 0) for k, r in zip(KL, R)], 3); R8 = p.map(bieg9, [(*k, T8, (), 0) if not k[0].startswith('ROIC') else (*k, T1, (), 0) for k in KL], 3)
    T = pd.DataFrame([dict(skaner=k[0], wejscie=k[1], wyjscie=k[2], N=k[3], CAGR=cagr(r[0]), DD=dd(r[0]), Sh=sh(r[0]), I=cagr(r[0][:89]), II=cagr(r[0][89:]), ShI=sh(r[0][:89]), ShII=sh(r[0][89:]), bez10=cagr(b[0]), dd08=dd(r8[0]) if not k[0].startswith('ROIC') else np.nan, c08=cagr(r8[0]) if not k[0].startswith('ROIC') else np.nan, zakupy=r[2], spolek=r[3]) for k, r, b, r8 in zip(KL, R, B, R8)]); T.round(3).to_csv('../wyniki/r269_siatka.csv', index=False); print('SPY', round(cagr(s), 1), round(dd(s)), round(sh(s), 2)); c = ['CAGR', 'DD', 'Sh', 'I', 'II', 'bez10', 'c08', 'dd08', 'zakupy', 'spolek']; K = T[T.skaner.str.startswith('kąt')]
    print('ŚREDNIO skanery kąta × 10/20/wszystkie: wejście × wyjście'); print(K.groupby(['wejscie', 'wyjscie'])[c].mean().round(1).assign(Sh=K.groupby(['wejscie', 'wyjscie']).Sh.mean().round(2)).to_string())
    for g in ('skaner', 'wejscie', 'wyjscie', 'N'): print(T.groupby(g)[c].mean().round(2).to_string())
    j = T.sort_values('ShI', ascending=False).head(12); print('najlepsze na I połowie:'); print(j[['skaner', 'wejscie', 'wyjscie', 'N', *c, 'ShI', 'ShII']].round(2).to_string(index=False)); print('mediana ShII wszystkich', round(T.ShII.median(), 2), 'zgodność połów', round(T.ShI.corr(T.ShII, method='spearman'), 2))
