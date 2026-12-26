"""Etap 151b: momentum + Ichimoku na wykresie tygodniowym / miesięcznym (argument W lub M). Protokół: research/protokol.md, etap 151.
Uruchom: python3 d46_ichimoku.py"""
import os, sys, numpy as np, pandas as pd
from numba import njit, prange
os.chdir(os.path.dirname(os.path.abspath(__file__)))
KOSZT = 0.001
FREQ = sys.argv[1]; ANN = {'W': 52.0, 'M': 12.0}[FREQ]
D0 = pd.read_parquet('dzienne_ohlc.parquet').sort_values(['t', 'data'])
LAST_D = D0.data.max()
D0 = D0.set_index('data').groupby('t').resample('W-FRI' if FREQ == 'W' else 'ME').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'}).dropna().reset_index().rename(columns={'data': 'data'})
D0 = D0[D0.data <= (LAST_D if FREQ == 'W' else LAST_D)]
lim = LAST_D if FREQ == 'M' else LAST_D
if FREQ == 'M': D0 = D0[D0.data + pd.offsets.Day(0) <= pd.Timestamp('2026-11-30')]
else: D0 = D0[D0.data <= pd.Timestamp('2026-12-04')]
D0 = D0.sort_values(['t', 'data'])
dates = np.array(sorted(D0.data.unique())); N = D0.t.nunique(); T = len(dates)
tick = sorted(D0.t.unique()); di = {d: i for i, d in enumerate(dates)}
O = np.full((T, N), np.nan); C = O.copy(); Hh = O.copy(); L = O.copy()
for j, t in enumerate(tick):
    g = D0[D0.t == t]; ix = np.array([di[d] for d in g.data])
    O[ix, j] = g.open.values; C[ix, j] = g.close.values; Hh[ix, j] = g.high.values; L[ix, j] = g.low.values
Cs = pd.DataFrame(C); Hs = pd.DataFrame(Hh); Ls = pd.DataFrame(L)
ten = (Hs.rolling(9).max() + Ls.rolling(9).min()) / 2
kij = (Hs.rolling(26).max() + Ls.rolling(26).min()) / 2
sa = ((ten + kij) / 2).shift(26); sb = ((Hs.rolling(52).max() + Ls.rolling(52).min()) / 2).shift(26)
top = np.fmax(sa.values, sb.values); bot = np.fmin(sa.values, sb.values)
ten, kij = ten.values, kij.values
chi = Cs.shift(26).values
mom = (Cs.shift(4 if FREQ == 'W' else 1) / Cs.shift(52 if FREQ == 'W' else 12) - 1).values
rk = pd.DataFrame(mom).rank(axis=1, pct=True).values * 100
valid = np.isfinite(C) & np.isfinite(O) & np.isfinite(mom) & np.isfinite(top) & np.isfinite(kij) & np.isfinite(chi) & np.isfinite(rk)
def b(x): return np.where(valid, x, False)
EB = np.zeros((T, N), np.int16); XB = np.zeros((T, N), np.int16)
ent = [mom > 0, rk >= 66.7, C > top, ten > kij, C > kij, sa.values > sb.values, C > chi]
ext = [mom <= 0, rk < 50, C < top, C < bot, ten < kij, C < kij, sa.values < sb.values, C < chi]
for k, a in enumerate(ent): EB |= (b(a).astype(np.int16) << k)
for k, a in enumerate(ext): XB |= (b(a).astype(np.int16) << k)
EM = np.arange(1, 128, dtype=np.int16); XM = np.arange(1, 256, dtype=np.int16)
combos = np.array([(e, x) for e in EM for x in XM], dtype=np.int16)
i0 = int(np.searchsorted(dates, np.datetime64('2013-01-01' if FREQ == 'W' else '2018-01-01'))); iD = int(np.searchsorted(dates, np.datetime64('2019-01-01' if FREQ == 'W' else '2022-07-01')))
cnt = valid[:, :].sum(1).astype(np.float64)

@njit(cache=True)
def metr_seg(r, a, b, ann):
    n = b - a
    if n <= 1: return np.nan, np.nan, np.nan, np.nan
    s = 0.0; s2 = 0.0; lg = 0.0; eq = 1.0; pk = 1.0; dd = 0.0
    for t in range(a, b):
        s += r[t]; s2 += r[t] * r[t]; lg += np.log1p(r[t]); eq *= (1 + r[t])
        if eq > pk: pk = eq
        if eq / pk - 1 < dd: dd = eq / pk - 1
    m = s / n; v = s2 / n - m * m
    sd = np.sqrt(v) if v > 0 else 0.0
    cagr = np.exp(lg * ann / n) - 1
    sh = m / sd * np.sqrt(ann) if sd > 0 else np.nan
    return cagr, sd * np.sqrt(ann), dd, sh

@njit(parallel=True, cache=True)
def licz(combos, EB, XB, valid, O, C, cnt, i0, iD, bh, ann):
    K = combos.shape[0]; T, N = C.shape
    out = np.full((K, 14), np.nan)
    for k in prange(K):
        if bh:
            em = 0; xm = 0
        else:
            em = combos[k, 0]; xm = combos[k, 1]
        r = np.zeros(T); inmk = 0.0; tot = 0.0; entries = 0.0
        for j in range(N):
            sp = 0; spp = 0
            for t in range(1, T):
                if t >= i0:
                    ok = valid[t, j] and valid[t - 1, j]
                    if ok:
                        if sp == 1 and spp == 1: x = C[t, j] / C[t - 1, j] - 1
                        elif sp == 1 and spp == 0: x = C[t, j] / O[t, j] - 1 - KOSZT; entries += 1
                        elif sp == 0 and spp == 1: x = O[t, j] / C[t - 1, j] - 1 - KOSZT
                        else: x = 0.0
                        r[t] += x
                        tot += 1
                        if sp == 1: inmk += 1
                if not valid[t, j]: sn = 0
                elif bh: sn = 1
                elif sp == 0: sn = 1 if (EB[t, j] & em) == em else 0
                else: sn = 0 if (XB[t, j] & xm) != 0 else 1
                spp = sp; sp = sn
        for t in range(T):
            if cnt[t] > 0: r[t] = r[t] / cnt[t]
            else: r[t] = 0.0
        c1, v1, d1, s1 = metr_seg(r, i0, iD, ann)
        c2, v2, d2, s2 = metr_seg(r, iD, T, ann)
        c3, v3, d3, s3 = metr_seg(r, i0, T, ann)
        out[k, 0] = c1; out[k, 1] = s1; out[k, 2] = d1
        out[k, 3] = c2; out[k, 4] = s2; out[k, 5] = d2
        out[k, 6] = c3; out[k, 7] = s3; out[k, 8] = d3; out[k, 9] = v3
        out[k, 10] = inmk / tot if tot > 0 else np.nan
        out[k, 11] = entries / (tot / ann) if tot > 0 else np.nan
    return out

# warmup kompilacji + kontrola
bhm = licz(np.array([[0, 0]], dtype=np.int16), EB, XB, valid, O, C, cnt, i0, iD, True, ANN)[0]
print('KUP-I-TRZYMAJ koszyka: discovery CAGR %.1f%% Sharpe %.2f DD %.0f%% | holdout CAGR %.1f%% Sharpe %.2f DD %.0f%% | całość CAGR %.1f%% Sharpe %.2f DD %.0f%%' % (
    bhm[0] * 100, bhm[1], bhm[2] * 100, bhm[3] * 100, bhm[4], bhm[5] * 100, bhm[6] * 100, bhm[7], bhm[8] * 100), flush=True)
res = licz(combos, EB, XB, valid, O, C, cnt, i0, iD, False, ANN)
cols = ['cagr_d', 'sh_d', 'dd_d', 'cagr_h', 'sh_h', 'dd_h', 'cagr', 'sh', 'dd', 'vol', 'czas_w_rynku', 'wejsc_na_rok', 'x1', 'x2']
R = pd.DataFrame(res, columns=cols); R['e'] = combos[:, 0]; R['x'] = combos[:, 1]
R.to_parquet(f'ichimoku_wyniki_{FREQ}.parquet', index=False)
np.save(f'ichimoku_bh_{FREQ}.npy', bhm)
print('KONIEC', R.shape)
