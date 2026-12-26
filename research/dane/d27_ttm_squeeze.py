"""Etap 139: TTM Squeeze i ułożenie średnich jako sygnał wejścia (akcje + modelowane opcje call)."""
import numpy as np, pandas as pd
from scipy.stats import norm
rng = np.random.default_rng(139)
D = pd.read_parquet('dzienne_ohlc.parquet').sort_values(['t', 'data'])
H = [5, 10, 21]

def bs_call(S, K, sig, T, r=0.02):
    d1 = (np.log(S / K) + (r + sig**2 / 2) * T) / (sig * np.sqrt(T)); d2 = d1 - sig * np.sqrt(T)
    return S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)

def licz(g):
    g = g.reset_index(drop=True); c = g.close
    sma20 = c.rolling(20).mean(); sd = c.rolling(20).std(ddof=0)
    tr = pd.concat([g.high - g.low, (g.high - c.shift()).abs(), (g.low - c.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(20).mean()
    sq = (2 * sd < 1.5 * atr)
    run = sq.groupby((~sq).cumsum()).cumsum()           # długość serii ściśnięcia
    fire = (~sq) & sq.shift(1, fill_value=False) & (run.shift(1) >= 6)
    mid = ((g.high.rolling(20).max() + g.low.rolling(20).min()) / 2 + sma20) / 2
    dlt = c - mid; w = np.arange(20) - 9.5
    sl = dlt.rolling(20).apply(lambda a: np.dot(a, w) / 665.0, raw=True)
    mom = dlt.rolling(20).mean() + sl * 9.5
    s1 = fire & (mom > 0) & (mom > mom.shift())
    sma50 = c.rolling(50).mean(); sma200 = c.rolling(200).mean()
    al = (c > sma20) & (sma20 > sma50) & (sma50 > sma200)
    s2 = al & ~al.shift(1, fill_value=False) & (al.shift(1).rolling(5).sum().shift(0) == 0)
    s3 = s1 & (c > sma50) & (sma50 > sma200)
    rv = np.log(c / c.shift()).rolling(60).std() * np.sqrt(252)
    o = pd.DataFrame({'t': g.t, 'data': g.data, 'c': c, 'rv': rv, 'S1': s1, 'S2': s2, 'S3': s3,
                      'ok': sma200.notna() & rv.notna()})
    for h in H: o[f'r{h}'] = c.shift(-h) / c - 1
    o['c21'] = c.shift(-21)
    return o
X = pd.concat([licz(g) for _, g in D.groupby('t')], ignore_index=True)
X = X[(X.data >= '2012-01-01') & X.ok & X.r21.notna() & (X.rv >= 0.10)].copy()  # rv<10 % = błąd danych / zerowa zmienność
X['S4'] = True
X['mies'] = X.data.dt.to_period('M')

def kuldaun(mask):  # przerwa >= 10 sesji na spółkę
    keep = np.zeros(len(X), bool); idx = np.where(mask.values)[0]; last = {}
    t = X.t.values; pos = X.groupby('t').cumcount().values
    for i in idx:
        l = last.get(t[i], -99)
        if pos[i] - l >= 10: keep[i] = True; last[t[i]] = pos[i]
    return keep
for s in ['S1', 'S2', 'S3']: X[s] = kuldaun(X[s])
n1 = int(X.S1.sum())
X['S5'] = False; X.loc[rng.choice(X.index.values, n1, replace=False), 'S5'] = True

def opcje(df, otm, m):
    S = df.c.values; K = S * (1 + otm); sig = df.rv.values * m; T = 21 / 252
    prem = bs_call(S, K, sig, T) * 1.05
    pay = np.maximum(df.c21.values - K, 0)
    return pay / prem - 1, pay == 0

def boot(df, ctrl, col, nb=2000):
    mm = sorted(set(df.mies) | set(ctrl.mies)); gs = df.groupby('mies')[col].agg(['sum', 'count']).reindex(mm).fillna(0)
    gc = ctrl.groupby('mies')[col].agg(['sum', 'count']).reindex(mm).fillna(0)
    a = gs.values; b = gc.values; out = []
    for _ in range(nb):
        i = rng.integers(0, len(mm), len(mm))
        if a[i, 1].sum() == 0: continue
        out.append(a[i, 0].sum() / a[i, 1].sum() - b[i, 0].sum() / b[i, 1].sum())
    return np.percentile(out, [2.5, 97.5])

L = ['# Etap 139 — TTM Squeeze i ułożenie średnich (akcje i modelowane opcje call)\n',
     f'Dane: dzienne OHLC {X.t.nunique()} największych obecnych spółek (obciążenie przeżywalności), sygnały 2012–2026-10.\n']
nazwy = {'S1': 'S1 wystrzał squeeze (long)', 'S2': 'S2 świeże ułożenie średnich', 'S3': 'S3 wystrzał + trend',
         'S4': 'S4 wszystkie dni', 'S5': 'S5 losowe dni'}
ctrl = X[X.S4]
L.append('## Zwroty akcji po h sesjach (średnia % / mediana % / % dodatnich / różnica vs wszystkie dni [95 % CI])\n')
L.append('| sygnał | n | h | średnia | mediana | dodatnie | różnica pp [CI] |\n|---|---|---|---|---|---|---|')
for s in ['S1', 'S2', 'S3', 'S5', 'S4']:
    d = X[X[s]]
    for h in H:
        col = f'r{h}'; diff = (d[col].mean() - ctrl[col].mean()) * 100
        ci = boot(d, ctrl, col) * 100 if s != 'S4' else (np.nan, np.nan)
        L.append(f'| {nazwy[s]} | {len(d)} | {h} | {d[col].mean()*100:.2f} | {d[col].median()*100:.2f} | {(d[col]>0).mean()*100:.0f} | {diff:+.2f} [{ci[0]:+.2f}; {ci[1]:+.2f}] |')
L.append('\n## Modelowane calle (21 sesji, BS, zmienność 60 d × m, koszt 5 %): średni wynik na 1 zł premii / % wygasa bez wartości / różnica vs wszystkie dni [CI]\n')
L.append('| sygnał | wariant | m | n | średnia | bez wartości | różnica vs S4 [CI] | 2012–19 | 2020–26 |\n|---|---|---|---|---|---|---|---|---|')
for otm, on in [(0.0, 'ATM'), (0.05, 'OTM+5 %')]:
    for m in [1.0, 1.15, 1.3]:
        X['_w'], X['_z'] = opcje(X, otm, m)
        for s in ['S1', 'S2', 'S3', 'S5', 'S4']:
            d = X[X[s]]; cc = X[X.S4]
            diff = (d._w.mean() - cc._w.mean()) * 100
            ci = boot(d.assign(v=d._w), cc.assign(v=cc._w), 'v', 600) * 100 if s != 'S4' else (np.nan, np.nan)
            p1 = d[d.data < '2020-01-01']._w.mean() * 100; p2 = d[d.data >= '2020-01-01']._w.mean() * 100
            L.append(f'| {nazwy[s]} | {on} | {m} | {len(d)} | {d._w.mean()*100:+.1f} % | {d._z.mean()*100:.0f} % | {diff:+.1f} pp [{ci[0]:+.1f}; {ci[1]:+.1f}] | {p1:+.1f} % | {p2:+.1f} % |')
open('../wyniki/r175_etap139.md', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
