"""Etap 153: portfel w stylu CEM10 z regułami Ichimoku / Hosody + część B (zdarzeniowa)."""
import json, sys, numpy as np, pandas as pd
rng = np.random.default_rng(153)
rows = []
for i in range(4):
    for l in open(f'/tmp/ich/cz_{i}.jsonl'):
        o = json.loads(l)
        for r in o['r']:
            r['t'] = o['t']; rows.append(r)
P = pd.DataFrame(rows)
P = P[P.ym < '2026-12'].copy()          # ostatnia świeca niepełna
P = P.sort_values(['t', 'ym']).reset_index(drop=True)
for c in ['top','bot','tk','ch','up','C','B','N','E','wN','tw']:
    if c not in P: P[c] = np.nan
P['nxt'] = P.groupby('t').c.shift(-1)
P['r1'] = P.nxt / P.c - 1
P['ymn'] = P.groupby('t').ym.shift(-1)
sp = pd.read_parquet('/tmp/ich/SPY_dl.parquet'); sp = sp.set_index(pd.to_datetime(sp.Date))['Adj Close'].sort_index()
spm = sp.resample('ME').last(); spm.index = spm.index.strftime('%Y-%m')
spsma = spm.rolling(12).mean()
months = [m for m in sorted(P.ym.unique()) if '2010-01' <= m <= '2026-11']
by = {m: g.set_index('t') for m, g in P.groupby('ym')}
COST = 0.001
def entry(name, g):
    c = g.c
    if name == 'P0': return (g.m6 > 0.30) & (c > g.sma10)
    san = (c > g.top) & (g.tk == 1) & (g.ch == 1)
    wave = (g.up == 1) & (g.wN == 1) & (c > g.B) & g.N.notna() & (c < g.N)
    if name == 'P1': return san
    if name in ('P2a', 'P2b'): return wave
    if name == 'P3': return san & wave
    if name == 'P4': return san & (g.up == 1) & (g.tw == 1)
def exitf(name, row, st):
    c = row.c
    if name == 'P0': return c < row.sma10
    cloud = pd.notna(row.bot) and c < row.bot
    if name in ('P1', 'P4'): return cloud
    if name == 'P2a': return (pd.notna(st['N']) and row.h >= st['N']) or c < st['C']
    if name == 'P2b': return (pd.notna(st['E']) and row.h >= st['E']) or c < st['C']
    if name == 'P3': return cloud or c < st['C'] or (pd.notna(st['E']) and row.h >= st['E'])
def sim(name):
    pos = {}; cash = 1.0; V = 1.0; vals = []; npos = []; ntr = 0; prev_m = None
    for k, m in enumerate(months):
        g = by[m]
        # wycena
        tot = cash
        for t, p in list(pos.items()):
            if t in g.index:
                p['v'] *= g.c[t] / p['last']; p['last'] = g.c[t]
            tot += p['v']
        # wyjścia
        for t, p in list(pos.items()):
            if t not in g.index:
                cash += p['v'] * (1 - COST); del pos[t]; ntr += 1; continue
            if exitf(name, g.loc[t], p):
                cash += p['v'] * (1 - COST); del pos[t]; ntr += 1
        tot = cash + sum(p['v'] for p in pos.values())
        # wejścia
        if m in spsma.index and spm[m] >= spsma[m] and len(pos) < 10:
            ok_ = entry(name, g); cand = g[ok_ & g.m6.notna() & g.r1.notna()].drop(index=list(pos), errors='ignore')
            cand = cand.sort_values('m6', ascending=False)
            for t, row in cand.iterrows():
                if len(pos) >= 10: break
                size = min(tot / 10, cash)
                if size <= 1e-9: break
                cash -= size; pos[t] = {'v': size * (1 - COST), 'last': row.c, 'N': row.N, 'E': row.E, 'C': row.C}; ntr += 1
        vals.append(cash + sum(p['v'] for p in pos.values())); npos.append(len(pos))
    v = pd.Series(vals, index=months); ret = v.pct_change().fillna(v.iloc[0] - 1)
    return ret, npos, ntr
def stat(ret, label):
    n = len(ret); cg = (1 + ret).prod() ** (12 / n) - 1
    vol = ret.std() * np.sqrt(12); sh = ret.mean() * 12 / vol if vol > 0 else np.nan
    eq = (1 + ret).cumprod(); dd = (eq / eq.cummax() - 1).min()
    return dict(w=label, CAGR=cg, zm=vol, Sharpe=sh, DD=dd)
def boot(d, B=5000, L=12):
    d = d.values; n = len(d); nb = int(np.ceil(n / L)); out = []
    for _ in range(B):
        s = rng.integers(0, n - L + 1, nb); out.append(np.concatenate([d[i:i + L] for i in s])[:n].mean())
    return np.percentile(out, [2.5, 97.5])
# kontrole
B = pd.Series({m: by[m].r1.dropna().mean() for m in months})
S = (spm.shift(-1) / spm - 1)
S = S[months]
# SPY zwrot z decyzji m -> m+1; przesunięcie: wartość portfela V_m po m ... sim zwraca zwrot wartości z m-1 do m (zwrot miesiąca m).
# Zwrot portfela w miesiącu m = V_m/V_{m-1}: odpowiada zwrotowi z zamknięcia m-1 do m. Dla kontroli analogicznie:
Bm = B.shift(1).fillna(0); Sm = S.shift(1).fillna(0)
res = []; rets = {}
for name in ['P0', 'P1', 'P2a', 'P2b', 'P3', 'P4']:
    ret, npos, ntr = sim(name); rets[name] = ret
    h1 = ret[ret.index < '2018-01']; h2 = ret[ret.index >= '2018-01']
    st = stat(ret, name); st['CAGR_2010_17'] = (1 + h1).prod() ** (12 / len(h1)) - 1; st['CAGR_2018_26'] = (1 + h2).prod() ** (12 / len(h2)) - 1
    st['poz'] = np.mean(npos); st['zainw'] = np.mean(np.array(npos) > 0); st['trans'] = ntr
    dB = ret - Bm; dS = ret - Sm
    st['dB_mies'] = dB.mean(); st['dB_ci'] = tuple(np.round(boot(dB) * 100, 2)); st['dS_ci'] = tuple(np.round(boot(dS) * 100, 2))
    res.append(st)
for nm, r in [('SPY', Sm), ('Koszyk B', Bm)]:
    st = stat(r, nm); h1 = r[r.index < '2018-01']; h2 = r[r.index >= '2018-01']
    st['CAGR_2010_17'] = (1 + h1).prod() ** (12 / len(h1)) - 1; st['CAGR_2018_26'] = (1 + h2).prod() ** (12 / len(h2)) - 1; res.append(st)
R = pd.DataFrame(res); pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
fm = {c: '{:.1%}'.format for c in ['CAGR', 'zm', 'DD', 'CAGR_2010_17', 'CAGR_2018_26']}
print('## Część A — portfele (2010-01…2026-11)\n'); print(R.to_markdown(index=False, floatfmt='.3f') if False else R.to_string(index=False, formatters={**fm, 'Sharpe': '{:.2f}'.format, 'poz': '{:.1f}'.format, 'zainw': '{:.0%}'.format, 'dB_mies': '{:.2%}'.format}))
# ---- część B
D = P[(P.ym >= '2010-01') & (P.ym <= '2026-11')].copy()
def fwd(h):
    return D.groupby('t').c.shift(-h) / D.c - 1
for h in (12, 36):
    D[f'f{h}'] = fwd(h)
    D[f'x{h}'] = D[f'f{h}'] - D.groupby('ym')[f'f{h}'].transform('median')
D['poz'] = np.where(D.up != 1, 'brak fali w górę', np.where(D.c < D.B, '< B', np.where(D.c < D.N, 'B–N', np.where(D.c < D.E, 'N–E', '> E'))))
D['chm'] = np.where(D.top.isna(), 'brak', np.where(D.c > D.top, 'nad', np.where(D.c < D.bot, 'pod', 'w')))
D['san'] = ((D.c > D.top) & (D.tk == 1) & (D.ch == 1)).astype(int)
D['okno'] = np.where(D.up != 1, 'brak fali', np.where(D.tw == 1, 'okno Kihon', 'poza oknem'))
grp = {'typ fali': 'wt', 'położenie w fali w górę': 'poz', 'chmura': 'chm', 'san\'yaku': 'san', 'czas od C': 'okno', 'Chikou ≥ cena 26 mies. temu': 'ch', 'Tenkan ≥ Kijun': 'tk'}
out = []
for gn, col in grp.items():
    for v, g in D.groupby(col, dropna=True):
        row = {'cecha': gn, 'grupa': v, 'n': len(g)}
        for h in (12, 36):
            ser = g.dropna(subset=[f'x{h}']).groupby('ym')[f'x{h}'].median()
            if len(ser) < 24: row[f'{h}m'] = 'n/d'; continue
            mu = ser.mean(); ci = boot(ser, B=2000, L=1) if False else np.percentile([ser.sample(len(ser), replace=True, random_state=int(rng.integers(1e9))).mean() for _ in range(1000)], [2.5, 97.5])
            h1 = ser[ser.index < '2018-01'].mean(); h2 = ser[ser.index >= '2018-01'].mean()
            row[f'{h}m'] = f'{mu*100:+.1f} pp [{ci[0]*100:+.1f}; {ci[1]*100:+.1f}] ({h1*100:+.1f}/{h2*100:+.1f})'
        out.append(row)
print('\n## Część B — nadwyżka ponad medianę spółek miesiąca, mediana grupy (średnia po miesiącach) [95 % CI] (połowy 2010–17 / 2018–26)\n')
print(pd.DataFrame(out).to_string(index=False))
R.to_json('/tmp/ich/p153_A.json')
