"""Etap 157: warianty CEM10 / GLB. Protokół: etap 157."""
import runpy, io, contextlib, numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()): G = runpy.run_path('d70_cem_glb.py')
M0, spy, lista, A, C = G['M'], G['spy'], G['lista'], G['A'], G['C']
M = M0; sy = spy.resample('ME').last(); spsma = sy.rolling(12).mean()
months = [m for m in M.index if pd.Timestamp('2012-01-01') <= m <= pd.Timestamp('2026-09-30')]
def cem(Lr=6, th=0.30, sma=10, N=10, spf='new', trail=None, near=None, rank='r', glb=False, cost=0.001):
    sm = M.rolling(sma).mean(); r = M.pct_change(Lr); r121 = M.shift(1) / M.shift(12) - 1
    hi12 = M.rolling(12).max(); cash = 1.0; pos = {}; eq = {}; ntr = 0; held = []; inmk = []
    for m in months:
        ok = bool(sy.get(m, np.nan) > spsma.get(m, np.nan))
        for t, p in list(pos.items()):
            px = M.at[m, t]
            if np.isnan(px): continue
            p['pk'] = max(p['pk'], px)
            ex = px < sm.at[m, t] or (trail and px < p['pk'] * (1 - trail)) or (spf == 'exit' and not ok)
            if ex: cash += p['q'] * px * (1 - cost); held.append(p['n']); del pos[t]
        val = cash + sum(p['q'] * M.at[m, t] for t, p in pos.items() if not np.isnan(M.at[m, t]))
        if ok or spf == 'brak':
            row = M.loc[m]; cand = []
            for t in lista.get(m.year, ()):
                if t not in M.columns or t in pos or np.isnan(row[t]) or np.isnan(sm.at[m, t]): continue
                if not (row[t] > sm.at[m, t]): continue
                if rank == 'r12':
                    sc = r121.at[m, t]
                    if not sc > th: continue
                else:
                    sc = r.at[m, t]
                    if not sc > th: continue
                if near and row[t] < near * hi12.at[m, t]: continue
                cand.append((sc, t))
            for sc, t in sorted(cand, reverse=True):
                if len(pos) >= N: break
                amt = min(val / N, cash)
                if amt <= 0: break
                pos[t] = {'q': amt * (1 - cost) / M.at[m, t], 'pk': M.at[m, t], 'n': 0}; cash -= amt; ntr += 1
            for p in pos.values(): p['n'] += 0
        for p in pos.values(): p['n'] += 1
        v = cash + sum(p['q'] * M.at[m, t] for t, p in pos.items() if not np.isnan(M.at[m, t])); eq[m] = v; inmk.append(len(pos) / N)
    e = pd.Series(eq); return e, dict(ntr=ntr, hold=np.mean(held) if held else np.nan, inv=np.mean(inmk))
def stats(e):
    e = e / e.iloc[0]; r = e.pct_change().dropna(); dd = (e / e.cummax() - 1).min()
    f = lambda s: (s.iloc[-1] / s.iloc[0]) ** (12 / len(s)) - 1
    h1 = e[e.index.year <= 2018]; h2 = e[e.index.year >= 2019]
    w12 = (e / e.shift(12) - 1).min()
    return dict(CAGR=f(e) * 100, Sh=r.mean() / r.std() * 12 ** .5, DD=dd * 100, c1=f(h1) * 100, c2=f(h2) * 100, w12=w12 * 100)
rows = []
def add(name, e, extra=None):
    s = stats(e); s['wariant'] = name
    if extra: s.update(extra)
    rows.append(s)
e0, x0 = cem(); add('BAZA CEM10', e0, x0)
for Lr in (3, 9, 12): e, x = cem(Lr=Lr); add(f'okno {Lr} mies.', e, x)
for th in (0, .15, .5): e, x = cem(th=th); add(f'próg {int(th*100)} %', e, x)
for s_ in (6, 8, 12): e, x = cem(sma=s_); add(f'SMA wyjścia {s_}', e, x)
for N in (5, 15, 20): e, x = cem(N=N); add(f'N = {N}', e, x)
for f_ in ('brak', 'exit'): e, x = cem(spf=f_); add(f'filtr SPY: {f_}', e, x)
for tr in (.2, .25): e, x = cem(trail=tr); add(f'trailing −{int(tr*100)} %', e, x)
e, x = cem(near=.9); add('blisko szczytu 12 m (≥ 90 %)', e, x)
e, x = cem(rank='r12'); add('ranking 12−1', e, x)
e, x = cem(Lr=6, th=0.3, near=.9, trail=.25); add('blisko szczytu + trailing −25 %', e, x)
# GLB warianty
Cw = G['Cadj']; spw = G['spy']
def glb(conf=13, exit_sma=30, trail=None, spfilter=False, N=10, cost=0.001):
    weeks = G['weeks']; ev = {}
    for t in Cw.columns:
        c = Cw[t].dropna(); pm = c.shift(1).cummax(); idx = c.expanding().apply(lambda x: x.argmax(), raw=True)
        pos_ = np.arange(len(c)); wiek = pos_ - idx.shift(1).values; ok = (c > pm) & (wiek >= conf) & (pos_ >= 52)
        for w in c.index[ok.values]: ev.setdefault(w, []).append(t)
    S = Cw.rolling(exit_sma).mean(); sps = spw.rolling(52).mean() if False else spw.rolling(40).mean()
    cash = 1.0; pos = {}; eq = []; ntr = 0
    for w in weeks:
        for t, p in list(pos.items()):
            if np.isnan(A.at[w, t]): continue
            p['pk'] = max(p['pk'], A.at[w, t])
            if C.at[w, t] < S.at[w, t] or (trail and A.at[w, t] < p['pk'] * (1 - trail)):
                cash += p['q'] * A.at[w, t] * (1 - cost); del pos[t]
        val = cash + sum(p['q'] * A.at[w, t] for t, p in pos.items() if not np.isnan(A.at[w, t]))
        if not spfilter or spw.get(w, 0) > sps.get(w, 1e9):
            for t in ev.get(w, []):
                if t in pos or len(pos) >= N or t not in lista.get(w.year, ()) or np.isnan(A.at[w, t]): continue
                amt = min(val / N, cash)
                if amt <= 0: continue
                pos[t] = {'q': amt * (1 - cost) / A.at[w, t], 'pk': A.at[w, t]}; cash -= amt; ntr += 1
        eq.append(cash + sum(p['q'] * A.at[w, t] for t, p in pos.items() if not np.isnan(A.at[w, t])))
    return pd.Series(eq, index=weeks).resample('ME').last(), ntr
g0, n0 = glb(); add('BAZA GLB', g0, dict(ntr=n0))
for kw, nm in [(dict(conf=26), 'GLB potwierdzenie 26 tyg.'), (dict(exit_sma=40), 'GLB wyjście SMA 40'), (dict(trail=.25), 'GLB trailing −25 %'), (dict(spfilter=True), 'GLB + filtr SPY'), (dict(exit_sma=20), 'GLB wyjście SMA 20')]:
    g, n = glb(**kw); add(nm, g, dict(ntr=n))
sp = spy.resample('ME').last(); sp = sp[(sp.index >= '2012-01-31') & (sp.index <= '2026-09-30')]; add('SPY', sp)
T = pd.DataFrame(rows).set_index('wariant')
base = T.loc['BAZA CEM10']; bg = T.loc['BAZA GLB']
T['poprawa'] = ''
for k in T.index:
    b = bg if k.startswith('GLB') else base
    if k.startswith('BAZA') or k == 'SPY': continue
    if T.at[k, 'CAGR'] > 0 and T.at[k, 'c1'] > b.c1 and T.at[k, 'c2'] > b.c2 and T.at[k, 'Sh'] > b.Sh and T.at[k, 'DD'] > b.DD - 3: T.at[k, 'poprawa'] = 'TAK'
pd.set_option('display.width', 220); print(T.round(2).to_string())
T.round(2).to_csv('/home/user/Momentum/research/wyniki/r205_warianty.csv')
