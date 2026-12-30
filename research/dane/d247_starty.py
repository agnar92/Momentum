"""Etap 241, kontrola: różne daty startu dla okna rosnącego i całej historii."""
import d246_okno_rosnace as D
from d246_okno_rosnace import *   # noqa: F403
def b22(a): v, m = a; D.T1 = (str(m), T1[1]); r = D.bieg21((*v, (m - 1).month, 0))[0]; s = SR.loc[str(m):T1[1]].values; return cagr(r) - cagr(s), dd(r) - dd(s), m.year
if __name__ == '__main__':
    rk = przygotuj()[0]['kąt']; Lw_, km, _ = tygodnie(); km = [int(x) for x in km]; RA = {n: {} for n in ('strome 5 lat', 'równe 5 lat', 'strome cała', 'równe cała')}; FU = {}
    with np.errstate(all='ignore'):
        for m in [m for m in rk if m >= pd.Period('2012-01', 'M')]:
            k = km[IDX.get_loc(m)]; P = np.array(rk[m]); L = Lw_[:, P]; b5, s5 = lin(L, k - 259, k); ok = np.isfinite(L[k - 259:k - 254]).any(0); b5 = np.where(ok, b5, np.nan); bf, sf = lin(L, 0, k); bf = np.where(ok, bf, np.nan); so = lambda v, u: (lambda g: P[g][np.argsort(-v[g], kind='stable')].tolist())(np.isfinite(v) & u); FU[m] = lin(Lw_, 0, k)[0]; RA['strome 5 lat'][m] = so(b5, b5 > 0); RA['równe 5 lat'][m] = so(b5 / np.maximum(s5, .01), b5 > 0); RA['strome cała'][m] = so(bf, bf > 0); RA['równe cała'][m] = so(bf / np.maximum(sf, .01), bf > 0)
    V = [('strome 5 lat', 'przesuwane', 0.), ('strome 5 lat', 'przesuwane', .25), ('strome 5 lat', 'rosnące', .1), ('strome 5 lat', 'rosnące', .25), ('równe 5 lat', 'przesuwane', .25), ('równe 5 lat', 'rosnące', .1), ('strome cała', 'cała', .25), ('równe cała', 'cała', .1)]; ST = pd.period_range('2012-02', '2021-12', freq='M')
    with mp.Pool(initializer=ini21, initargs=(RA, Lw_, km, FU)) as p: R = p.map(b22, [(v, m) for v in V for m in ST], 4)
    T = []
    for j, v in enumerate(V): x = np.array(R[j * len(ST):(j + 1) * len(ST)]); T.append(dict(wybor=v[0], okno=v[1], tol=int(100 * v[2]), nad_SPY=np.median(x[:, 0]), p10=np.quantile(x[:, 0], .1), p90=np.quantile(x[:, 0], .9), wygrywa=100 * np.mean(x[:, 0] > 0), start12_13=np.median(x[x[:, 2] <= 2013, 0]), start14_17=np.median(x[(x[:, 2] >= 2014) & (x[:, 2] <= 2017), 0]), start18_21=np.median(x[x[:, 2] >= 2018, 0]), spadek_gorszy=100 * np.mean(x[:, 1] < 0)))
    T = pd.DataFrame(T); print(T.round(1).to_string(index=False)); T.round(3).to_csv('../wyniki/r291_starty.csv', index=False)
