"""Etap 237: połączenie okresów, siły, nerwowości, zmienności i wyników firmy – co da się przewidzieć na 12 miesięcy."""
from d239_szansa import *   # noqa: F403
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler
def dane():
    Lw_, km, _ = tygodnie(); km = np.asarray(km); ls = np.interp(np.arange(len(Lw_)), km, np.log(np.cumprod(1 + SR.reindex(IDX).fillna(0).values))); dL = np.vstack([np.full((1, Lw_.shape[1]), np.nan), np.diff(Lw_, axis=0)]); W = []; f = pd.read_parquet('warunki222.parquet'); f['m'] = pd.PeriodIndex(f.D, freq='M'); f['gz'] = np.where(f.ni1 > 0, f.ni0 / f.ni1 - 1, np.where((f.ni1 <= 0) & (f.ni0 > 0), 1., np.where(f.ni0.isna() | f.ni1.isna(), np.nan, -1.))); F = {m: g.drop_duplicates('t').set_index('t') for m, g in f.groupby('m')}
    for m in pd.period_range('2008-01', '2025-11', freq='M'):
        i = IDX.get_loc(m); k = km[i]; t = pula('10mld', m); L = Lw_[:, t]; b = nach(L, k); x = np.arange(30) - 14.5
        def kurs(n): y = np.arange(n) - (n - 1) / 2; Y = L[max(0, k - n + 1):k + 1]; return Y[-1] - np.nanmean(Y, 0) - np.nan_to_num(b[OKN.index(n)]) * y[-1]
        Y = L[k - 29:k + 1]; s = np.nanstd(Y - np.nanmean(Y, 0) - x[:, None] * b[0], 0); v = np.nanstd(dL[max(0, k - 51):k + 1][:, t], 0); p = np.nanstd(dL[max(0, k - 103):k - 29][:, t], 0); r = np.where(FIN[i + 1:i + 13][:, t], RW[i + 1:i + 13][:, t], 0); c = np.cumprod(1 + r, 0); g = F.get(max([q for q in F if q <= m], default=None)); g = g.reindex([TK[a] for a in t]) if g is not None else None
        W.append(pd.DataFrame(dict(m=m, t=t, b30=b[0] / v, b52=b[1] / v, b104=b[2] / v, b260=b[3] / v, u=uklad(b), z30=kurs(30) / v, z260=np.where(np.isfinite(b[3]), kurs(260), 0) if k >= 260 else 0., sila=L[k] - L[k - 26] - (ls[k] - ls[k - 26]), nerw=s / np.maximum(p, .004), vol=v, g1=(g.g1.values - 1) if g is not None else np.nan, gz=g.gz.values if g is not None else np.nan, r12=c[-1] - 1, wyzej=c[-1] > 1, lepiej=c[-1] > np.prod(1 + SR.values[SR.index.get_loc(m) + 1:SR.index.get_loc(m) + 13]), spadek=c.min(0) <= .8)))
    D = pd.concat(W); D['m'] = pd.PeriodIndex(D.m, freq='M'); return D[np.isfinite(D.b30) & np.isfinite(D.vol) & (D.vol > 0) & np.isfinite(D.sila) & (D.u >= 0)].reset_index(drop=True)
ZE = {'linia 30 tyg.': ['b30'], 'cztery linie': ['b30', 'b52', 'b104', 'b260'], 'wszystko z kursu': ['b30', 'b52', 'b104', 'b260', 'z30', 'z260', 'sila', 'nerw', 'lvol'], 'wszystko + wyniki firmy': ['b30', 'b52', 'b104', 'b260', 'z30', 'z260', 'sila', 'nerw', 'lvol', 'g1', 'gz']}
if __name__ == '__main__':
    with np.errstate(all='ignore'): D = dane()
    D['lvol'] = np.log(D.vol); D['y'] = D.m.dt.year; print(len(D), 'przypadków; częstości', D[['wyzej', 'lepiej', 'spadek']].mean().round(3).to_dict()); X = D.copy(); kol = ZE['wszystko + wyniki firmy']
    for c in kol: q = X[c].replace([np.inf, -np.inf], np.nan); X[c] = q.clip(*q.quantile([.01, .99])).fillna(q.median())
    T = []
    for cel in ('wyzej', 'lepiej', 'spadek'):
        P = {n: np.full(len(X), np.nan) for n in ('średnia', *ZE)}
        for y in range(2014, 2026):
            a, b = ((X.y <= y - 2) | ((X.y == y - 1) & False)).values, (X.y == y).values; P['średnia'][b] = X[cel][a].mean()
            for n, k in ZE.items(): sc = StandardScaler().fit(X[k][a]); P[n][b] = LogisticRegression(C=.1, max_iter=300).fit(sc.transform(X[k][a]), X[cel][a]).predict_proba(sc.transform(X[k][b]))[:, 1]
        o = (X.y >= 2014).values; y_ = X[cel].values.astype(float)
        for n, p in P.items():
            br = lambda u: ((y_[u] - p[u]) ** 2).mean(); bs = lambda u: ((y_[u] - P['średnia'][u]) ** 2).mean(); h1, h2 = o & (X.y <= 2019).values, o & (X.y >= 2020).values; q = pd.Series(p[o]).rank(pct=True, method='first').values; auc = lambda u: roc_auc_score(y_[u], p[u]) if n != 'średnia' else .5; T.append(dict(cel=cel, model=n, AUC=auc(o), AUC1=auc(h1), AUC2=auc(h2), poprawa1=100 * (1 - br(h1) / bs(h1)), poprawa2=100 * (1 - br(h2) / bs(h2)), dol20=100 * y_[o][q <= .2].mean(), gora20=100 * y_[o][q > .8].mean()))
    T = pd.DataFrame(T); print(T.round(3).to_string(index=False)); T.round(4).to_csv('../wyniki/r287_modele.csv', index=False)
    D['vg'] = np.digitize(D.vol, [.025, .035, .045, .06]); q = D.groupby('vg').agg(n=('r12', 'size'), wyzej=('wyzej', 'mean'), lepiej=('lepiej', 'mean'), spadek=('spadek', 'mean'), p10=('r12', lambda x: x.quantile(.1)), p25=('r12', lambda x: x.quantile(.25)), p50=('r12', 'median'), p75=('r12', lambda x: x.quantile(.75)), p90=('r12', lambda x: x.quantile(.9))); print('wg zmienności tygodniowej (<2,5 / 2,5–3,5 / 3,5–4,5 / 4,5–6 / >6 %)'); print((100 * q.drop(columns='n')).round(0).assign(n=q.n).to_string()); (100 * q).round(2).to_csv('../wyniki/r287_zmiennosc.csv')
    for y1, y2 in ((2008, 2016), (2017, 2025)): g = D[D.y.between(y1, y2)]; print(y1, y2, 'spadek ≥ 20 % po drodze wg zmienności', (100 * g.groupby('vg').spadek.mean()).round(0).tolist(), 'wyżej', (100 * g.groupby('vg').wyzej.mean()).round(0).tolist())
    D['uk'] = np.where(D.u == 7, 'góra', np.where(D.u == 0, 'dół', np.where(D.u >= 4, 'krótka góra', 'krótka dół'))); print((100 * D.pivot_table(index='vg', columns='uk', values='spadek')).round(0).to_string())
    G = D[D.g1.notna() & D.gz.notna()]; w, f = G.b30 > 0, (G.g1 > .05) & (G.gz > .05); z = (G.g1 < 0) & (G.gz < 0); K = pd.DataFrame({n: dict(n=int(u.sum()), wyzej=100 * G.wyzej[u].mean(), lepiej=100 * G.lepiej[u].mean(), spadek=100 * G.spadek[u].mean(), mediana=100 * G.r12[u].median()) for n, u in (('wszystkie', w | ~w), ('linia ↑, wyniki rosną', w & f), ('linia ↑, wyniki spadają', w & z), ('linia ↓, wyniki rosną', ~w & f), ('linia ↓, wyniki spadają', ~w & z))}).T; print(K.round(1).to_string()); K.round(2).to_csv('../wyniki/r287_zgodnosc.csv')
    a, b = ((G[w & f].groupby('m').lepiej.mean()), (G[~w & z].groupby('m').lepiej.mean())); d = (a - b).dropna().values * 100; print('zgodnie dobre − zgodnie złe: lepsza od SPY, pp', d.mean().round(1), 't', round(nw(d), 1))
