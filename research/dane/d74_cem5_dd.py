"""Etap 158: CEM5 — ograniczyć DD bez utraty CAGR. Protokół: etap 158."""
import runpy, io, contextlib, numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()): G = runpy.run_path('d71_ulepszenia.py')
M, spy, lista, sy, spsma = G['M'], G['spy'], G['lista'], G['sy'], G['spsma']; months = G['months']
sm10 = M.rolling(10).mean(); r6 = M.pct_change(6); mr = M.pct_change(); vol = mr.rolling(12).std() * 12 ** .5
sy_hi = sy.rolling(12).max(); sy_r = sy.pct_change()
def sim(N=5, rank='r', maxvol=False, ext=None, invvol=False, spy_half=False, spy_exit=False, spy_dd=None, mstop=None, trail=None, fill=False, spy_w=12, pstop=None, cost=0.001):
    cash = 1.0; pos = {}; eq = {}; prev = None; peak = 1.0; wait = False
    sma_s = sy.rolling(spy_w).mean()
    for m in months:
        ok = bool(sy.get(m, np.nan) > sma_s.get(m, np.nan))
        if fill and prev is not None and prev_ok and cash > 0: cash *= (1 + (sy_r.get(m, 0) if not np.isnan(sy_r.get(m, 0)) else 0))
        for t, p in list(pos.items()):
            px = M.at[m, t]
            if np.isnan(px): continue
            p['pk'] = max(p['pk'], px); ex = px < sm10.at[m, t]
            if mstop and mr.at[m, t] < -mstop: ex = True
            if trail and px < p['pk'] * (1 - trail): ex = True
            if spy_exit and not ok: ex = True
            if ex: cash += p['q'] * px * (1 - cost); del pos[t]
            elif spy_half and not ok and not p.get('h'): cash += 0.5 * p['q'] * px * (1 - cost); p['q'] *= .5; p['h'] = True
        val = cash + sum(p['q'] * M.at[m, t] for t, p in pos.items() if not np.isnan(M.at[m, t]))
        peak = max(peak, val)
        if pstop and val < peak * (1 - pstop) and pos:
            for t, p in list(pos.items()):
                if not np.isnan(M.at[m, t]): cash += p['q'] * M.at[m, t] * (1 - cost)
            pos = {}; wait = True; val = cash
        if wait and ok and val >= 0: wait = False; peak = val
        block = spy_dd and sy.get(m, 0) < (1 - spy_dd) * sy_hi.get(m, 0)
        if ok and not block and not wait:
            row = M.loc[m]; lst = [t for t in lista.get(m.year, ()) if t in M.columns]; vm = np.nanmedian([vol.at[m, t] for t in lst]) if lst else np.nan
            cand = []
            for t in lst:
                if t in pos or np.isnan(row[t]) or np.isnan(sm10.at[m, t]) or np.isnan(r6.at[m, t]): continue
                if not (row[t] > sm10.at[m, t] and r6.at[m, t] > .30): continue
                v = vol.at[m, t]
                if maxvol and (np.isnan(v) or v > vm): continue
                if ext and row[t] > ext * sm10.at[m, t]: continue
                sc = r6.at[m, t] / v if rank == 'rv' and v and not np.isnan(v) else r6.at[m, t]
                cand.append((sc, t, v))
            for sc, t, v in sorted(cand, reverse=True):
                if len(pos) >= N: break
                w = 1 / N
                if invvol and v and not np.isnan(v): w *= float(np.clip(vm / v, .5, 1.5))
                amt = min(val * w, cash)
                if amt <= 0: break
                pos[t] = {'q': amt * (1 - cost) / M.at[m, t], 'pk': M.at[m, t]}; cash -= amt
        eq[m] = cash + sum(p['q'] * M.at[m, t] for t, p in pos.items() if not np.isnan(M.at[m, t])); prev = m; prev_ok = ok
    return pd.Series(eq)
def st(e, lo=None, hi=None):
    e = e[(e.index.year >= (lo or 0)) & (e.index.year <= (hi or 9999))]; e = e / e.iloc[0]; r = e.pct_change().dropna()
    return (e.iloc[-1] ** (12 / len(e)) - 1) * 100, (e / e.cummax() - 1).min() * 100, r.mean() / r.std() * 12 ** .5
def row(name, e):
    a = st(e); d = st(e, 2012, 2018); h = st(e, 2019, 2026)
    return dict(wariant=name, CAGR=a[0], DD=a[1], Sh=a[2], CAGRd=d[0], DDd=d[1], CAGRh=h[0], DDh=h[1])
V = [('BAZA CEM5', {}), ('R1 ranking r/zmienność', dict(rank='rv')), ('R2 zmienność ≤ mediany', dict(maxvol=True)), ('R3 cena ≤ 1,3×SMA10', dict(ext=1.3)),
     ('R4 wagi ~ 1/zmienność', dict(invvol=True)), ('S1 SPY<SMA12 sprzedaj połowę', dict(spy_half=True)), ('S2 SPY<SMA12 całość do gotówki', dict(spy_exit=True)),
     ('S3 brak zakupów SPY −10 % od szczytu', dict(spy_dd=.10)), ('P1 stop miesięczny −15 %', dict(mstop=.15)), ('P2 trailing −30 %', dict(trail=.30)),
     ('F1 gotówka w SPY', dict(fill=True)), ('N = 6', dict(N=6)), ('N = 7', dict(N=7))]
X = [('X1 SPY<SMA8 sprzedaj połowę', dict(spy_half=True, spy_w=8)), ('X2 SPY<SMA6 całość do gotówki', dict(spy_exit=True, spy_w=6)), ('X3 stop portfela −15 %', dict(pstop=.15)), ('X4 stop portfela −20 %', dict(pstop=.20)), ('X5 N=6 + stop portfela −20 %', dict(N=6, pstop=.20)), ('X6 N=6 + SPY<SMA12 połowa', dict(N=6, spy_half=True))]
rows = []; E = {}
for n, kw in V: E[n] = sim(**kw); rows.append(row(n, E[n]))
for n, kw in X: E[n] = sim(**kw); rows.append(row(n, E[n]))
T = pd.DataFrame(rows).set_index('wariant'); b = T.loc['BAZA CEM5']
T['wybór_disc'] = (T.index.str.startswith('X') == False) & (T.CAGRd >= b.CAGRd - 1.5) & (T.DDd > b.DDd); T.loc['BAZA CEM5', 'wybór_disc'] = False
pd.set_option('display.width', 220); print(T.round(1).to_string())
sel = [n for n in T.index if T.at[n, 'wybór_disc']]; print('wybrane na discovery:', sel)
if len(sel) > 1:
    kw = {}
    for n in sel: kw.update(dict(V)[n])
    e = sim(**kw); r = row('KOMBINACJA wybranych', e); print(r); E['KOMB'] = e
T.round(2).to_csv('/home/user/Momentum/research/wyniki/r206_cem5_dd.csv')
import pickle; pickle.dump(E, open('/tmp/ich/e158.pkl', 'wb'))
