"""Etap 164: Keltner i Supertrend, N spółek, dobór spółek. Protokół: etap 164."""
import numpy as np, pandas as pd, warnings, itertools, sys; warnings.filterwarnings('ignore')
P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.to_datetime(P.data).dt.to_period('M'); P = P.sort_values(['t', 'ym']).drop_duplicates(['t', 'ym'], keep='last')
A = P.pivot(index='ym', columns='t', values='adj'); C = A.copy(); H = A.copy(); L = A.copy()
A = A[A.index >= pd.Period('2005-01', 'M')]; C = C.loc[A.index]; H = A.copy(); L = A.copy()
# kalibracja ATR: stosunek prawdziwego ATR(OHLC, ocalałe) do ATR z samych zamknięć
O_ = pd.read_parquet('ohlc_top500.parquet'); O_['ym'] = pd.PeriodIndex(O_.ym, freq='M'); O_ = O_.drop_duplicates(['t', 'ym'], keep='last')
Ho = O_.pivot(index='ym', columns='t', values='High'); Lo = O_.pivot(index='ym', columns='t', values='Low'); Co = O_.pivot(index='ym', columns='t', values='Adj Close'); Cr = O_.pivot(index='ym', columns='t', values='Close')
ff = (Co / Cr); tro = np.maximum(Ho - Lo, np.maximum((Ho - Cr.shift()).abs(), (Lo - Cr.shift()).abs())) * ff
K_ATR = float((tro.rolling(10).mean() / Co.diff().abs().rolling(10).mean()).stack().median()); print('K_ATR', K_ATR, flush=True)
ix = A.index; tk = A.columns
ema = lambda x, n: x.ewm(span=n, adjust=False, min_periods=n).mean(); wil = lambda x, n: x.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
tr = C.diff().abs() * K_ATR; atr = lambda n: wil(tr, n)
def latch(en, ex):
    e = en.values; x = ex.values; s = np.zeros(e.shape, bool); cur = np.zeros(e.shape[1], bool)
    for i in range(e.shape[0]): cur = np.where(cur, ~x[i], e[i]); s[i] = cur
    return pd.DataFrame(s, index=en.index, columns=en.columns)
def supertrend(n, m):
    a = atr(n).values; hl = ((H + L) / 2).values; c = C.values; out = np.zeros(c.shape, bool)
    for j in range(c.shape[1]):
        ub = hl[:, j] + m * a[:, j]; lb = hl[:, j] - m * a[:, j]; fu = ub.copy(); fl = lb.copy(); st = False
        for i in range(1, len(c)):
            if np.isnan(ub[i]) or np.isnan(c[i, j]) or np.isnan(fu[i - 1]): continue
            fu[i] = ub[i] if (ub[i] < fu[i - 1] or c[i - 1, j] > fu[i - 1]) else fu[i - 1]
            fl[i] = lb[i] if (lb[i] > fl[i - 1] or c[i - 1, j] < fl[i - 1]) else fl[i - 1]
            st = True if c[i, j] > fu[i - 1] else False if c[i, j] < fl[i - 1] else st; out[i, j] = st
    return pd.DataFrame(out, index=ix, columns=tk)
S = {}; TREND = {}
for n, m in itertools.product((8, 10, 12, 14), (1.2, 1.5, 1.8, 2.0)):
    e = ema(C, n); S[f'Keltner({n};{m})'] = latch(C > e + m * atr(n), C < e).fillna(False); TREND[f'Keltner({n};{m})'] = (C - e) / atr(n)
for n, m in itertools.product((5, 7, 10, 14), (1.5, 2, 3)):
    S[f'Supertrend({n};{m})'] = supertrend(n, m); TREND[f'Supertrend({n};{m})'] = (C - ema(C, n)) / atr(n)
print('sygnałów', len(S), flush=True)
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['r2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first')
Q = pd.read_parquet('cechy.parquet'); 
for c_ in ('nm', 'gm', 'fcf_m', 'nc_mc', 'sga_gp', 'capex_ni'): Q[c_ + '_p'] = Q.groupby('rok')[c_].rank(pct=True)
Q['q'] = Q[['nm_p', 'gm_p', 'fcf_m_p', 'nc_mc_p']].join(1 - Q[['sga_gp_p', 'capex_ni_p']]).mean(axis=1, skipna=False).fillna(0.5)
Qm = Q.pivot_table(index='rok', columns='t', values='q')
months = [m for m in ix if pd.Period('2012-01', 'M') <= m <= pd.Period('2026-10', 'M')]; mi = [ix.get_loc(m) for m in months]
Rm = A.pct_change(fill_method=None).values; Cv = C.values
mom6 = (C / C.shift(6) - 1).values; mom121 = (C.shift(1) / C.shift(12) - 1).values; vol12 = A.pct_change(fill_method=None).rolling(12).std().values
def members(N):
    M = np.zeros((len(months), len(tk)), bool); cov = []
    for y, g in U[U.r2 <= N].groupby('rok'):
        t_ok = [t for t in g.t if t in tk]; cov.append(len(t_ok) / len(g)); j = [tk.get_loc(t) for t in t_ok]
        for k, m in enumerate(months):
            if m.year == y: M[k, j] = True
    return M, np.mean(cov)
def stats(r):
    e = np.cumprod(1 + r); y = len(r) / 12; dd = (e / np.maximum.accumulate(e) - 1).min()
    return (e[-1] ** (1 / y) - 1) * 100, dd * 100, r.mean() / r.std() * 12 ** .5 if r.std() > 0 else np.nan
yrs = np.array([m.year for m in months]); h1 = yrs <= 2018; h2 = ~h1
def simulate(sigv, M, rank=None, K=None, cost=0.001):
    nm_ = len(months); nt = len(tk); W = np.zeros(nt); held = np.zeros(nt, bool); r = np.zeros(nm_); ex = np.zeros(nm_)
    for k in range(nm_):
        p = mi[k] - 1; ok = M[k] & sigv[p] & ~np.isnan(Cv[p])
        if K is None: w = ok / ok.sum() if ok.sum() > 0 else np.zeros(nt)
        else:
            held &= ok
            free = K - held.sum()
            if free > 0:
                cand = np.where(ok & ~held)[0]; sc = rank[k][cand]; cand = cand[np.argsort(-np.nan_to_num(sc, nan=-1e9), kind='stable')][:free]; held[cand] = True
            w = held / K
        rr = np.nan_to_num(Rm[mi[k]]); r[k] = (w * rr).sum() - cost * np.abs(w - W).sum(); ex[k] = w.sum(); W = w
    return r, ex
def basket(M):
    r = np.zeros(len(months)); W = np.zeros(len(tk))
    for k in range(len(months)):
        w = M[k] / M[k].sum(); r[k] = (w * np.nan_to_num(Rm[mi[k]])).sum() - 0.001 * np.abs(w - W).sum(); W = w
    return r
Nlist = [50, 100, 200, 500]; rows = []; curves = {}
for N in Nlist:
    M, cov = members(N); bk = basket(M); b_all, b1, b2 = stats(bk), stats(bk[h1]), stats(bk[h2]); print('N', N, 'pokrycie %.0f%%' % (cov * 100), 'koszyk CAGR %.1f DD %.1f Sh %.2f' % b_all, flush=True)
    starts = {s: stats(bk[yrs >= s])[0] for s in range(2012, 2021)}
    curves[(N, 'koszyk')] = bk
    for name, sg in S.items():
        sv = sg.values
        ranks = {'S0': (None, None)}
        tv = TREND[name].values
        for K in (10, 20):
            for sn, arr in (('S1_mom6', mom6), ('S2_mom12-1', mom121), ('S3_trend', tv), ('S4_niskaZm', -vol12)): ranks[f'{sn}_K{K}'] = (arr, K)
            qr = np.array([[Qm.at[m.year, t] if (m.year in Qm.index and t in Qm.columns) else np.nan for t in tk] for m in months]) if 'qr' not in globals() else qr
            ranks[f'S5_Q_K{K}'] = ('Q', K)
        for sel, (arr, K) in ranks.items():
            rank = qr if isinstance(arr, str) else (None if arr is None else np.array([arr[i - 1] for i in mi]))
            r, exv = simulate(sv, M, rank, K)
            a, x1, x2 = stats(r), stats(r[h1]), stats(r[h2]); st = {s: stats(r[yrs >= s])[0] for s in range(2012, 2021)}
            rows.append(dict(N=N, sygnal=name, rodzina=name.split('(')[0], dobor=sel, CAGR=a[0], DD=a[1], Sharpe=a[2], wrynku=exv.mean() * 100, C1=x1[0], C2=x2[0], S1=x1[2], S2=x2[2],
                dC=a[0] - b_all[0], dS=a[2] - b_all[2], dC1=x1[0] - b1[0], dC2=x2[0] - b2[0], dS1=x1[2] - b1[2], dS2=x2[2] - b2[2], starty=np.mean([st[s] > starts[s] for s in st]), bCAGR=b_all[0], bDD=b_all[1], bSh=b_all[2]))
            if len(rows) % 100 == 0: print(len(rows), flush=True)
            curves[(N, name, sel)] = r
T = pd.DataFrame(rows); T['oba'] = (T[['dC1', 'dC2', 'dS1', 'dS2']] > 0).all(axis=1)
T.round(3).to_csv('/home/user/Momentum/research/wyniki/r214_bez_przezywalnosci.csv', index=False)
pd.to_pickle((curves, months), '/tmp/curves164b.pkl')
print('konfiguracji', len(T))
