"""Etap 151e: top N po zwrocie z L miesięcy + Ichimoku, wykres miesięczny."""
import os, numpy as np, pandas as pd
os.chdir(os.path.dirname(os.path.abspath(__file__)))
KOSZT = 0.001
D0 = pd.read_parquet('dzienne_ohlc.parquet').sort_values(['t', 'data'])
D0 = D0.set_index('data').groupby('t').resample('ME').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'}).dropna().reset_index()
D0 = D0[D0.data <= pd.Timestamp('2026-11-30')]
dates = np.array(sorted(D0.data.unique())); tick = sorted(D0.t.unique()); T = len(dates); N = len(tick); di = {x: i for i, x in enumerate(dates)}
O = np.full((T, N), np.nan); C = O.copy(); H = O.copy(); Lo = O.copy()
for j, t in enumerate(tick):
    g = D0[D0.t == t]; ix = np.array([di[x] for x in g.data]); O[ix, j] = g.open.values; C[ix, j] = g.close.values; H[ix, j] = g.high.values; Lo[ix, j] = g.low.values
Hs, Ls, Cs = pd.DataFrame(H), pd.DataFrame(Lo), pd.DataFrame(C)
ten = ((Hs.rolling(9).max() + Ls.rolling(9).min()) / 2).values; kij = ((Hs.rolling(26).max() + Ls.rolling(26).min()) / 2).values
sa = (ten + kij) / 2; sa = pd.DataFrame(sa).shift(26).values; sb = ((Hs.rolling(52).max() + Ls.rolling(52).min()) / 2).shift(26).values
top = np.fmax(sa, sb); bot = np.fmin(sa, sb); chi = Cs.shift(26).values
valid = np.isfinite(C) & np.isfinite(O) & np.isfinite(top) & np.isfinite(kij) & np.isfinite(chi)
I1 = (C > top) & valid; I2 = (ten > kij) & valid; I3 = (C > kij) & valid; I4 = (sa > sb) & valid; I5 = (C > chi) & valid
FIL = {'brak': valid, 'cena > chmura': I1, 'Tenkan > Kijun': I2, 'cena > Kijun': I3, 'Chikou > cena': I5, 'chmura wzrostowa': I4,
       'stack 3': I1 & I2 & I5, 'stack 5': I1 & I2 & I3 & I4 & I5}
EXT = {'chmura spadkowa': (sa < sb) | ~valid, 'cena < dół chmury': (C < bot) | ~valid, 'Tenkan < Kijun': (ten < kij) | ~valid, 'cena < Kijun': (C < kij) | ~valid}
RET = {L: (Cs / Cs.shift(L) - 1).values for L in range(1, 13)}
i0 = int(np.searchsorted(dates, np.datetime64('2018-01-01'))); imid = int(np.searchsorted(dates, np.datetime64('2023-01-01')))
def stat(r):
    if len(r) < 3: return (np.nan,) * 3
    eq = np.cumprod(1 + r); return (eq[-1] ** (12 / len(r)) - 1) * 100, r.mean() / r.std() * np.sqrt(12) if r.std() > 0 else np.nan, (eq / np.maximum.accumulate(eq) - 1).min() * 100
def sim(Nc, L, fil, ext=None, seed=None):
    ret = RET[L]; rg = np.random.default_rng(seed) if seed is not None else None
    pos = np.zeros(N, bool); r = np.zeros(T); nent = 0
    for t in range(i0, T):
        d = pos.copy(); p = t - 1
        ok = fil[p] & np.isfinite(ret[p])
        if ext is None:  # tryb B: top N spośród spełniających filtr
            idx = np.where(ok)[0]
            if len(idx):
                idx = idx[rg.permutation(len(idx))] if rg is not None else idx[np.argsort(-ret[p, idx])]
            d = np.zeros(N, bool); d[idx[:Nc]] = True
        else:
            d[ext[p] & d] = False
            free = Nc - d.sum(); cand = np.where(ok & ~d)[0]
            if len(cand) and free > 0:
                cand = cand[rg.permutation(len(cand))] if rg is not None else cand[np.argsort(-ret[p, cand])]
                d[cand[:free]] = True
        x = 0.0
        for j in np.where(pos | d)[0]:
            if not (np.isfinite(O[t, j]) and np.isfinite(C[t, j]) and np.isfinite(C[t - 1, j])): continue
            if pos[j] and d[j]: x += C[t, j] / C[t - 1, j] - 1
            elif d[j]: x += C[t, j] / O[t, j] - 1 - KOSZT; nent += 1
            else: x += O[t, j] / C[t - 1, j] - 1 - KOSZT
        r[t] = x / Nc; pos = d
    a = stat(r[i0:]); b1 = stat(r[i0:imid]); b2 = stat(r[imid:])
    return a[0], a[1], a[2], nent, b1[0], b2[0], (1 if True else 0)

EXA = [(C < top) | ~valid, (C < bot) | ~valid, (ten < kij) | ~valid, (C < kij) | ~valid, (sa < sb) | ~valid, (C < chi) | ~valid,
       ((ten < kij) & (pd.DataFrame(ten).shift(1).values >= pd.DataFrame(kij).shift(1).values)) | ~valid,
       ((C < kij) & (Cs.shift(1).values >= pd.DataFrame(kij).shift(1).values)) | ~valid]
def simw(Nc, L, ext):
    ret = RET[L]; pos = np.zeros(N, bool); r = np.zeros(T); nent = 0; slot = 0
    for t in range(i0, T):
        d = pos.copy(); p = t - 1
        d[ext[p] & d] = False
        free = Nc - d.sum()
        if free > 0:
            cand = np.where(valid[p] & ~ext[p] & ~d & np.isfinite(ret[p]))[0]
            if len(cand): d[cand[np.argsort(-ret[p, cand])][:free]] = True
        x = 0.0
        for j in np.where(pos | d)[0]:
            if not (np.isfinite(O[t, j]) and np.isfinite(C[t, j]) and np.isfinite(C[t - 1, j])): continue
            if pos[j] and d[j]: x += C[t, j] / C[t - 1, j] - 1
            elif d[j]: x += C[t, j] / O[t, j] - 1 - KOSZT; nent += 1
            else: x += O[t, j] / C[t - 1, j] - 1 - KOSZT
        r[t] = x / Nc; pos = d; slot += d.sum()
    a = stat(r[i0:]); b1 = stat(r[i0:imid]); b2 = stat(r[imid:])
    tm = slot / (Nc * (T - i0))
    return a[0], a[1], a[2], tm * 100, (slot / nent if nent else np.nan), nent, b1[0], b2[0]
from multiprocessing import Pool
masks = list(range(1, 256))
def run(L, Nc):
    out = []
    for m in masks:
        ext = np.zeros((T, N), bool)
        for k in range(8):
            if m >> k & 1: ext |= EXA[k]
        out.append([L, Nc, m, *simw(Nc, L, ext)])
    return out
def _r(a): return run(*a)
with Pool() as P: res = P.map(_r, [(L, Nc) for L in range(1, 13) for Nc in (5, 10)])
R = pd.DataFrame([x for y in res for x in y], columns=['L', 'N', 'maska', 'CAGR', 'Sharpe', 'DD', 'czas_w_pozycji', 'sr_trzymanie', 'wejsc', 'CAGR1', 'CAGR2'])
R.to_parquet('wyjscia_wyniki.parquet', index=False); print(R.shape)
