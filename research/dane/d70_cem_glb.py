"""Etap 156b: krzywa kapitału i obsunięcie portfela z pullbacków (SMA 10/20/40), 10 miejsc po 1/10 wartości portfela, koszt 0,1 %/stronę."""
import runpy, io, contextlib, numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()): G = runpy.run_path('d68_pullback.py')
D, full, spy = G['D'], G['full'], G['spy']
A = full['Adj Close'].unstack(0).ffill(limit=4); C = full['Close'].unstack(0).ffill(limit=4)
weeks = sorted(set(D.Date)); weeks = [w for w in A.index if '2012-01-01' <= str(w.date()) <= '2026-09-30']
def sim(mn, L, N=10, cost=0.001):
    E = D[D[mn] & D[f'ev{L}'] & D[f'tr{L}']].sort_values(['Date', 'm26'], ascending=[True, False])
    ev = {w: g.t.tolist() for w, g in E.groupby('Date')}
    S = full[f's{L}'].unstack(0)
    cash = 1.0; pos = {}; eq = []; sold = 0
    for i, w in enumerate(weeks):
        for t, p in list(pos.items()):  # wyjście: zamknięcie < SMA lub 52 tyg.
            if np.isnan(A.at[w, t]): continue
            if C.at[w, t] < S.at[w, t] or i - p['i'] >= 52:
                cash += p['q'] * A.at[w, t] * (1 - cost); del pos[t]
        val = cash + sum(p['q'] * A.at[w, t] for t, p in pos.items() if not np.isnan(A.at[w, t]))
        for t in ev.get(w, []):
            if t in pos or len(pos) >= N or np.isnan(A.at[w, t]): continue
            amt = min(val / N, cash)
            if amt <= 0: continue
            pos[t] = {'q': amt * (1 - cost) / A.at[w, t], 'i': i}; cash -= amt
        val = cash + sum(p['q'] * A.at[w, t] for t, p in pos.items() if not np.isnan(A.at[w, t]))
        eq.append(val)
    return pd.Series(eq, index=weeks)
def st(e):
    r = e.pct_change().dropna(); y = len(e) / 52
    dd = (e / e.cummax() - 1)
    return dict(CAGR=(e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1, vol=r.std() * 52 ** .5, DD=dd.min(), Sharpe=r.mean() / r.std() * 52 ** .5)

# --- GLB (Green Line Breakout, Wish): zamknięcie tygodnia > najwyższe zamknięcie z przeszłości, ustanowione >= 13 tyg. temu i nieprzekroczone; wyjście: zamknięcie < SMA 30 tyg.
Cadj = full['Close'].unstack(0).ffill(limit=4)
def glb_ev():
    ev = {}
    for t in Cadj.columns:
        c = Cadj[t].dropna()
        pm = c.shift(1).cummax()                       # najwyższe dotychczasowe zamknięcie
        idx = c.expanding().apply(lambda x: x.argmax(), raw=True)  # pozycja pierwszego maksimum
        pos = np.arange(len(c)); wiek = pos - idx.shift(1).values
        ok = (c > pm) & (wiek >= 13) & (pos >= 52)
        for w in c.index[ok.values]: ev.setdefault(w, []).append(t)
    return ev
S30 = Cadj.rolling(30).mean()
def sim_glb(N=10, cost=0.001):
    ev = glb_ev(); lista = G['lista']
    cash = 1.0; pos = {}; eq = []
    for i, w in enumerate(weeks):
        for t, p in list(pos.items()):
            if np.isnan(A.at[w, t]): continue
            if C.at[w, t] < S30.at[w, t]: cash += p['q'] * A.at[w, t] * (1 - cost); del pos[t]
        val = cash + sum(p['q'] * A.at[w, t] for t, p in pos.items() if not np.isnan(A.at[w, t]))
        for t in ev.get(w, []):
            if t in pos or len(pos) >= N or t not in lista.get(w.year, ()) or np.isnan(A.at[w, t]): continue
            amt = min(val / N, cash)
            if amt <= 0: continue
            pos[t] = {'q': amt * (1 - cost) / A.at[w, t], 'i': i}; cash -= amt
        eq.append(cash + sum(p['q'] * A.at[w, t] for t, p in pos.items() if not np.isnan(A.at[w, t])))
    return pd.Series(eq, index=weeks)
# --- CEM10 na tym samym uniwersum (miesięcznie z tygodniowych zamknięć)
lista = G['lista']
M = A.resample('ME').last(); sm = M.rolling(10).mean(); m6 = M.pct_change(6)
sy = spy.resample('ME').last(); spf = sy > sy.rolling(12).mean()
def sim_cem(N=10, cost=0.001):
    cash = 1.0; pos = {}; eq = {}
    ms = [m for m in M.index if pd.Timestamp('2012-01-01') <= m <= pd.Timestamp('2026-09-30')]
    for m in ms:
        for t, p in list(pos.items()):
            if np.isnan(M.at[m, t]): continue
            if M.at[m, t] < sm.at[m, t]: cash += p * M.at[m, t] * (1 - cost); del pos[t]
        val = cash + sum(p * M.at[m, t] for t, p in pos.items() if not np.isnan(M.at[m, t]))
        if spf.get(m, False):
            cand = [t for t in lista.get(m.year, ()) if t in M.columns and t not in pos and m6.at[m, t] > 0.30 and M.at[m, t] > sm.at[m, t]]
            for t in sorted(cand, key=lambda t: -m6.at[m, t]):
                if len(pos) >= N: break
                amt = min(val / N, cash)
                if amt <= 0: break
                pos[t] = amt * (1 - cost) / M.at[m, t]; cash -= amt
        eq[m] = cash + sum(p * M.at[m, t] for t, p in pos.items() if not np.isnan(M.at[m, t]))
    return pd.Series(eq)
res = {}
for mn, L in [('m1', 20), ('m2', 20), ('m2', 40)]: res[f'pullback {mn} SMA{L}'] = sim(mn, L)
res['GLB'] = sim_glb()
res = {k: e.resample('ME').last() for k, e in res.items()}
res['CEM10'] = sim_cem()
sp = spy.resample('ME').last(); res['SPY'] = sp[(sp.index >= '2012-01-31') & (sp.index <= '2026-09-30')]
ix = res['CEM10'].index
for k in res: res[k] = res[k].reindex(ix).ffill(); res[k] = res[k] / res[k].iloc[0]
rows = {}
for k, e in res.items():
    r = e.pct_change().dropna(); y = len(e) / 12; dd = e / e.cummax() - 1
    h1 = e[e.index.year <= 2018]; h2 = e[e.index.year >= 2019]
    rows[k] = dict(CAGR=(e.iloc[-1]) ** (1 / y) - 1, vol=r.std() * 12 ** .5, DD=dd.min(), Sharpe=r.mean() / r.std() * 12 ** .5,
                   c1=(h1.iloc[-1] / h1.iloc[0]) ** (12 / len(h1)) - 1, c2=(h2.iloc[-1] / h2.iloc[0]) ** (12 / len(h2)) - 1, ddd=str(dd.idxmin().date()))
T = pd.DataFrame(rows).T
for c in ['CAGR', 'vol', 'DD', 'c1', 'c2']: T[c] = (T[c].astype(float) * 100).round(1)
T['Sharpe'] = T.Sharpe.astype(float).round(2); print(T.to_string())
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
for k, e in res.items():
    kw = dict(lw=2.4, color='k') if k == 'SPY' else (dict(lw=2, color='C3') if k == 'CEM10' else (dict(lw=2, color='C2') if k == 'GLB' else dict(lw=1)))
    ax[0].plot(e.index, e, label=k, **kw); ax[1].plot(e.index, (e / e.cummax() - 1) * 100, **kw)
ax[0].set_yscale('log'); ax[0].set_title('Krzywa kapitału (miesięczne, start = 1, skala log)'); ax[0].legend(fontsize=8); ax[1].set_title('Obsunięcie od szczytu, %'); ax[0].grid(alpha=.3); ax[1].grid(alpha=.3)
plt.tight_layout(); plt.savefig('/home/user/Momentum/research/wyniki/r204_krzywa2.png', dpi=110)
