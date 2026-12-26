"""Etap 151d: analiza nowych sygnałów + część B (dobór spółek z limitem N i kolejnością wg zwrotu)."""
import os, numpy as np, pandas as pd
os.chdir(os.path.dirname(os.path.abspath(__file__)))
a = ['cena > chmura', 'Tenkan > Kijun', 'cena > Kijun', 'chmura wzrostowa', 'Chikou > cena', 'ŚWIEŻE przecięcie Tenkan↑Kijun', 'PŁASKI Kijun', 'ŚWIEŻE przebicie Kijun↑ ceną']
b = ['cena < góra chmury', 'cena < dół chmury', 'Tenkan < Kijun', 'cena < Kijun', 'chmura spadkowa', 'Chikou < cena', 'świeże przecięcie Tenkan↓Kijun', 'świeże przebicie Kijun↓ ceną']
d = pd.read_parquet('ichimoku_nowe.parquet'); E = d.e.astype(int).values; X = d.x.astype(int).values
d['we'] = [' + '.join(a[i] for i in range(8) if e >> i & 1) for e in E]; d['wy'] = [' LUB '.join(b[i] for i in range(8) if x >> i & 1) for x in X]
def tab(x):
    x = x[['we', 'wy', 'cagr', 'sh', 'dd', 'czas_w_rynku', 'wejsc_na_rok']].copy()
    x['cagr'] = (x.cagr * 100).round(1); x['sh'] = x.sh.round(2); x['dd'] = (x.dd * 100).round(0); x['czas_w_rynku'] = (x.czas_w_rynku * 100).round(0); x['wejsc_na_rok'] = x.wejsc_na_rok.round(2)
    x.columns = ['wejście', 'wyjście', 'CAGR %', 'Sharpe', 'maks. obsunięcie %', 'w rynku %', 'wejść/spółka-rok']; return x.to_markdown(index=False)
o = ['Okres 2018-01 → 2026-11, wykres miesięczny, 160 obecnych największych spółek, koszt 0,1 %, bez momentum.\n']
o.append('### 1. Najlepsze 10 reguł (CAGR)\n' + tab(d.nlargest(10, 'cagr')))
o.append('\n### 2. Najlepsze 10 reguł (Sharpe)\n' + tab(d.nlargest(10, 'sh')))
new_e = (E & (32 | 64 | 128)) > 0
o.append('\n### 3. Wejście ze świeżym przecięciem / płaskim Kijun / świeżym przebiciem — 10 najlepszych (CAGR)\n' + tab(d[new_e].nlargest(10, 'cagr')))
o.append('\n### 4. Pojedyncze wejścia: najlepsze wyjście dla każdego\n' + tab(d[np.isin(E, [1, 2, 4, 8, 16, 32, 64, 128])].pipe(lambda z: z.loc[z.groupby('we').cagr.idxmax()])))
for nm, m in [('stack 3 (cena>chmura + Tenkan>Kijun + Chikou>cena)', 1 | 2 | 16), ('stack 4 (+ cena>Kijun)', 1 | 2 | 4 | 16), ('stack 5 klasyczny (+ chmura wzrostowa)', 31), ('stack 3 + płaski Kijun', 1 | 2 | 16 | 64), ('płaski Kijun + świeże przebicie Kijun↑', 64 | 128)]:
    t = d[E == m]; o.append(f'\n### Stack: {nm}\n' + tab(t.nlargest(3, 'cagr')))
o.append('\n### 5. Wyjścia ze świeżym przecięciem przy wejściu cena > chmura\n' + tab(d[(E == 1) & np.isin(X, [64, 128, 4, 8, 16])]))
# ---- część B
D0 = pd.read_parquet('dzienne_ohlc.parquet').sort_values(['t', 'data'])
D0 = D0.set_index('data').groupby('t').resample('ME').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'}).dropna().reset_index()
D0 = D0[D0.data <= pd.Timestamp('2026-11-30')]
dates = np.array(sorted(D0.data.unique())); tick = sorted(D0.t.unique()); T = len(dates); N = len(tick); di = {x: i for i, x in enumerate(dates)}
O = np.full((T, N), np.nan); C = O.copy(); H = O.copy(); Lo = O.copy()
for j, t in enumerate(tick):
    g = D0[D0.t == t]; ix = np.array([di[x] for x in g.data]); O[ix, j] = g.open.values; C[ix, j] = g.close.values; H[ix, j] = g.high.values; Lo[ix, j] = g.low.values
Hs, Ls, Cs = pd.DataFrame(H), pd.DataFrame(Lo), pd.DataFrame(C)
ten = (Hs.rolling(9).max() + Ls.rolling(9).min()) / 2; kij = (Hs.rolling(26).max() + Ls.rolling(26).min()) / 2
sa = ((ten + kij) / 2).shift(26); sb = ((Hs.rolling(52).max() + Ls.rolling(52).min()) / 2).shift(26)
top = np.fmax(sa.values, sb.values); red = (sa.values < sb.values)
valid = np.isfinite(C) & np.isfinite(O) & np.isfinite(top) & np.isfinite(kij.values)
ent = (C > top) & valid; ext = red | ~valid
i0 = int(np.searchsorted(dates, np.datetime64('2018-01-01')))
def sim(Ncap, Lret, rng=None):
    ret = None if Lret is None else (Cs / Cs.shift(Lret) - 1).values
    pos = np.zeros(N, bool); r = np.zeros(T); ent_n = 0
    for t in range(1, T):
        # wynik miesiąca t: pozycje z końca t-1 (wejście po otwarciu t)
        prev = pos.copy()
        # decyzje na zamknięciu t-1 -> wykonanie na otwarciu t
        pass
    return None
def sim(Ncap, Lret, seed=None):
    ret = None if Lret is None else (Cs / Cs.shift(Lret) - 1).values
    rg = np.random.default_rng(seed) if seed is not None else None
    pos = np.zeros(N, bool); r = np.zeros(T); nent = 0
    for t in range(i0, T):
        # decyzja na koniec t-1 (stan pos po poprzedniej decyzji), wykonanie na otwarciu t
        d = pos.copy()
        d[ext[t - 1] & d] = False
        free = (Ncap - d.sum()) if Ncap else 10**9
        cand = np.where(ent[t - 1] & ~d & valid[t - 1])[0]
        if len(cand) and free > 0:
            if rg is not None: rg.shuffle(cand)
            elif ret is not None: cand = cand[np.argsort(-np.nan_to_num(ret[t - 1, cand], nan=-9))]
            cand = cand[:free]; d[cand] = True
        held_prev, held_now = pos, d
        w = 1.0 / Ncap if Ncap else 1.0 / 160
        x = 0.0
        for j in np.where(held_prev | held_now)[0]:
            if not (np.isfinite(O[t, j]) and np.isfinite(C[t, j]) and np.isfinite(C[t - 1, j])): continue
            if held_prev[j] and held_now[j]: x += C[t, j] / C[t - 1, j] - 1
            elif held_now[j]: x += C[t, j] / O[t, j] - 1 - 0.001; nent += 1
            else: x += O[t, j] / C[t - 1, j] - 1 - 0.001
        r[t] = x * w; pos = d
    rr = r[i0:]; eq = np.cumprod(1 + rr); cagr = eq[-1] ** (12 / len(rr)) - 1; sh = rr.mean() / rr.std() * np.sqrt(12); dd = (eq / np.maximum.accumulate(eq) - 1).min()
    return cagr * 100, sh, dd * 100, nent
rows = []
for Ncap in [5, 10, 20, None]:
    if Ncap is None: c = sim(None, None); rows.append(['wszystkie (1/160 na spółkę)', 'bez kolejności', *c]); continue
    for Lr in [3, 6, 12]:
        c = sim(Ncap, Lr); rows.append([f'maks. {Ncap}, waga 1/{Ncap}', f'najwyższy zwrot {Lr} mies.', *c])
    rs = np.array([sim(Ncap, None, seed=s) for s in range(60)]); rows.append([f'maks. {Ncap}, waga 1/{Ncap}', 'losowo (średnia 60 losowań)', *rs.mean(0)])
B = pd.DataFrame(rows, columns=['limit pozycji', 'kolejność wyboru', 'CAGR %', 'Sharpe', 'maks. obsunięcie %', 'liczba wejść']).round(2)
o.append('\n### 6. Część B — dobór spółek (wejście cena > chmura, wyjście chmura spadkowa; limit pozycji i kolejność)\n' + B.to_markdown(index=False))
open('/tmp/r192.md', 'w').write('\n'.join(o)); print('\n'.join(o))
