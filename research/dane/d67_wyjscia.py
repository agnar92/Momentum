"""Etap 155: wyjścia z CEM10 na 100 największych spółkach (zamiennik NDX). Protokół: etap 155."""
import numpy as np, pandas as pd
rng = np.random.default_rng(155)
P = pd.read_parquet('ceny_m.parquet'); P['data'] = pd.to_datetime(P['data']); P['ym'] = P['data'].dt.strftime('%Y-%m')
P = P.sort_values(['t', 'ym']).drop_duplicates(['t', 'ym'], keep='last'); P = P[P.adj > 0]
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['r2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); U = U[U.r2 <= 100]
lista = {int(y): set(g.t) for y, g in U.groupby('rok')}
O = pd.read_parquet('ohlc_top100.parquet')
spy = pd.read_csv('spy_miesieczne_2004.csv'); spy.index = spy.Date; irx = pd.read_csv('irx_miesieczne.csv'); irx.index = irx.Date
rf = (irx.Close / 100 / 12)
def feats(df, price='adj'):
    df = df.sort_values(['t', 'ym']).copy(); g = df.groupby('t')[price]
    df['r'] = g.pct_change(); df.loc[df.r.abs() > 5, 'r'] = np.nan
    df['nr'] = g.shift(-1) / df[price] - 1
    for k in (6, 8, 10, 12, 15): df[f'sma{k}'] = g.transform(lambda s: s.rolling(k).mean())
    df['m6'] = g.pct_change(6); df['min10'] = g.transform(lambda s: s.shift(1).rolling(10).min())
    df['p'] = df[price]
    return df
F1 = feats(P)
# grupa 2: ceny z yfinance (Adj Close), linie z High/Low
O = O.rename(columns={'Adj Close': 'adj', 'Close': 'c', 'High': 'h', 'Low': 'l'}).sort_values(['t', 'ym']).drop_duplicates(['t', 'ym'])
O = O[O.adj > 0].copy()
def lin(g):
    g = g.copy(); H, L = g.h, g.l
    mid = lambda k: (H.rolling(k).max() + L.rolling(k).min()) / 2
    g['tenkan'] = mid(9); g['kijun'] = mid(26); a = ((g.tenkan + g.kijun) / 2).shift(26); b = mid(52).shift(26)
    g['bot'] = pd.concat([a, b], axis=1).min(axis=1, skipna=False); return g
F2 = feats(O); F2 = pd.concat([lin(g) for _, g in F2.groupby('t')])
F2['kc'] = F2.c  # zamknięcie nieskorygowane do porównań z liniami
months = [m for m in sorted(F1.ym.unique()) if '2012-01' <= m <= '2026-10']
spm = spy.SPY; spsma = spm.rolling(12).mean()
def sim(F, rule, top20=False):
    by = {m: g.set_index('t') for m, g in F.groupby('ym')}
    rk = {}
    pos = {}; cash = 1.0; vals = []; npos = []; trades = 0; hold = []
    for m in months:
        if m not in by: vals.append(vals[-1] if vals else 1.0); npos.append(len(pos)); continue
        g = by[m]; yr = int(m[:4]); lst = lista.get(yr, set())
        for t, p in list(pos.items()):
            if t in g.index:
                p['v'] *= g.p[t] / p['last']; p['last'] = g.p[t]; p['mx'] = max(p['mx'], g.p[t]); p['age'] += 1
        # wyjścia
        gl = g[g.index.isin(lst)]; rank6 = gl.m6.rank(ascending=False, method='first')
        for t, p in list(pos.items()):
            if t not in g.index: cash += p['v'] * (1 - 0.001); del pos[t]; trades += 1; hold.append(p['age']); continue
            x = g.loc[t]; out = False
            if rule == 'sma6': out = x.p < x.sma6
            elif rule == 'sma8': out = x.p < x.sma8
            elif rule == 'sma10': out = x.p < x.sma10
            elif rule == 'sma12': out = x.p < x.sma12
            elif rule == 'sma15': out = x.p < x.sma15
            elif rule.startswith('tr'): out = x.p < p['mx'] * (1 - int(rule[2:]) / 100)
            elif rule == 'min10': out = x.p < x.min10
            elif rule == 'm6neg': out = x.m6 < 0
            elif rule == 'sma10_tr25': out = x.p < x.sma10 or x.p < p['mx'] * 0.75
            elif rule == 'top20': out = not (t in rank6.index and rank6[t] <= 20)
            elif rule == 'kijun': out = x.kc < x.kijun
            elif rule == 'tenkan': out = x.kc < x.tenkan
            elif rule == 'tk': out = x.tenkan < x.kijun
            elif rule == 'chmura': out = x.kc < x.bot
            elif rule == 'tk_chmura': out = (x.tenkan < x.kijun) or (x.kc < x.bot)
            if out and not (isinstance(out, float) and np.isnan(out)): cash += p['v'] * 0.999; del pos[t]; trades += 1; hold.append(p['age'])
        tot = cash + sum(p['v'] for p in pos.values())
        if m in spsma.index and spm[m] >= spsma[m] and len(pos) < 10:
            c = gl[(gl.m6 > 0.30) & (gl.p > gl.sma10) & gl.nr.notna()].drop(index=list(pos), errors='ignore').sort_values('m6', ascending=False)
            for t, x in c.iterrows():
                if len(pos) >= 10: break
                size = min(tot / 10, cash)
                if size <= 1e-9: break
                cash -= size; pos[t] = {'v': size * 0.999, 'last': x.p, 'mx': x.p, 'age': 0}; trades += 1
        vals.append(cash + sum(p['v'] for p in pos.values())); npos.append(len(pos))
    v = pd.Series(vals, index=months); ret = v.pct_change(); ret.iloc[0] = v.iloc[0] - 1
    return ret, np.array(npos), trades, (np.mean(hold) if hold else np.nan)
def cg(r): return (1 + r).prod() ** (12 / len(r)) - 1
def stat(ret, nm, npos=None, tr=None, hd=None):
    ex = ret - rf.reindex(ret.index).fillna(0); vol = ret.std() * np.sqrt(12); eq = (1 + ret).cumprod()
    h1 = ret[ret.index < '2019-01']; h2 = ret[ret.index >= '2019-01']
    d = dict(w=nm, CAGR=cg(ret), zm=vol, Sharpe=ex.mean() * 12 / vol, DD=(eq / eq.cummax() - 1).min(), CAGR_1=cg(h1), CAGR_2=cg(h2))
    if npos is not None: d.update(poz=npos.mean(), rynek=(npos > 0).mean(), trans=tr, czas=hd)
    return d
def boot(d, B=5000, L=12):
    d = d.values; n = len(d); nb = int(np.ceil(n / L)); o = []
    for _ in range(B):
        s = rng.integers(0, n - L + 1, nb); o.append(np.concatenate([d[i:i + L] for i in s])[:n].mean())
    return np.percentile(o, [2.5, 97.5])
def blok(F, rules, ref, titulek):
    res = {}; rows = []
    for nm, rule in rules:
        r, npz, tr, hd = sim(F, rule); res[nm] = r; s = stat(r, nm, npz, tr, hd)
        if nm != ref: ci = boot(r - res[ref]); s['dX0_ci'] = f'{ci[0]*100:+.2f}…{ci[1]*100:+.2f}'
        rows.append(s)
    T = pd.DataFrame(rows); fm = {c: '{:.1%}'.format for c in ['CAGR', 'zm', 'DD', 'CAGR_1', 'CAGR_2', 'rynek']}; fm.update({'Sharpe': '{:.2f}'.format, 'poz': '{:.1f}'.format, 'czas': '{:.1f}'.format})
    print('##', titulek); print(T.to_string(index=False, formatters=fm), flush=True); return res
G1 = [('X0 SMA10 (CEM10)', 'sma10'), ('X1 SMA6', 'sma6'), ('X2 SMA8', 'sma8'), ('X3 SMA12', 'sma12'), ('X4 SMA15', 'sma15'), ('X5 trailing -15%', 'tr15'), ('X6 trailing -20%', 'tr20'), ('X7 trailing -25%', 'tr25'), ('X8 min 10 mies.', 'min10'), ('X9 zwrot 6M<0', 'm6neg'), ('X10 SMA10 lub -25%', 'sma10_tr25'), ('X11 poza top20 6M', 'top20')]
r1 = blok(F1, G1, 'X0 SMA10 (CEM10)', 'Grupa 1: wyjścia z zamknięć, pełne uniwersum (100 największych, 2012–2026)')
G2 = [('X0 SMA10 (CEM10)', 'sma10'), ('X2 SMA8', 'sma8'), ('X3 SMA12', 'sma12'), ('X6 trailing -20%', 'tr20'), ('K1 Kijun', 'kijun'), ('K2 Tenkan', 'tenkan'), ('K3 Tenkan<Kijun', 'tk'), ('K4 dół chmury', 'chmura'), ('K5 K3 lub K4', 'tk_chmura')]
r2 = blok(F2, G2, 'X0 SMA10 (CEM10)', 'Grupa 2: Ichimoku z High/Low, tylko 169 spółek z nadal dostępnymi notowaniami')
# odniesienia
Sx = spy.SPY.pct_change().reindex(months); print('\n## Odniesienia'); rows = [stat(Sx, 'SPY')]
import yfinance as yf
q = yf.download('QQQ', start='2011-10-01', end='2026-12-15', interval='1mo', auto_adjust=False, progress=False); q.columns = [c[0] if isinstance(c, tuple) else c for c in q.columns]
q.index = q.index.strftime('%Y-%m'); Q = q['Adj Close'].pct_change().reindex(months); rows.append(stat(Q, 'QQQ'))
B = {m: g[g.t.isin(lista.get(int(m[:4]), set()))].nr.mean() for m, g in F1.groupby('ym') if m in months}; B = pd.Series(B).shift(1).reindex(months).fillna(0); rows.append(stat(B, 'koszyk 100'))
fm = {c: '{:.1%}'.format for c in ['CAGR', 'zm', 'DD', 'CAGR_1', 'CAGR_2']}; fm['Sharpe'] = '{:.2f}'.format
print(pd.DataFrame(rows).to_string(index=False, formatters=fm))
print('\nPokrycie OHLC: ', O.t.nunique(), 'tickerów; w rocznych listach średnio', np.mean([len(lista[y] & set(O.t)) for y in lista]), 'z 100')
