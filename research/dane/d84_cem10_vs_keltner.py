"""Etap 165: CEM10 vs Keltner/Supertrend (dobór wg siły trendu) na tych samych listach i danych. Protokół: etap 165."""
import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['r2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first')
sp = pd.read_csv('spy_miesieczne_2004.csv'); sp['Date'] = pd.to_datetime(sp.Date); sp = sp.set_index(sp.Date.dt.to_period('M')).SPY
def pivot_ceny():
    P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.to_datetime(P.data).dt.to_period('M'); P = P.sort_values(['t', 'ym']).drop_duplicates(['t', 'ym'], keep='last'); return P.pivot(index='ym', columns='t', values='adj')
def pivot_ohlc():
    O = pd.read_parquet('ohlc_top500.parquet'); O['ym'] = pd.PeriodIndex(O.ym, freq='M'); O = O.drop_duplicates(['t', 'ym'], keep='last'); return O.pivot(index='ym', columns='t', values='Adj Close')
def cem10(A, N, slots=10, thr=0.30, sma_n=10, cost=0.001):
    A = A[A.index >= pd.Period('2005-01', 'M')]; ix = A.index; tk = A.columns
    mom = (A / A.shift(6) - 1).values; sma = A.rolling(sma_n).mean().values; Av = A.values
    spy = sp.reindex(ix); spy_ok = (spy > spy.rolling(12).mean()).values
    lst = {int(y): [t for t in g.t if t in tk] for y, g in U[U.r2 <= N].groupby('rok')}
    months = [m for m in ix if pd.Period('2012-01', 'M') <= m <= pd.Period('2026-10', 'M')]
    held = {}; cash = 1.0; rets = []; ntr = 0
    for m in months:
        i = ix.get_loc(m); prev = i - 1
        # 1) wynik miesiąca m dla pozycji ustalonych na koniec m-1
        pv0 = cash + sum(held.values())
        for j in list(held):
            a0, a1 = Av[prev, j], Av[i, j]
            if np.isnan(a1): held[j] = held[j]; cash += held.pop(j) * (1 - cost); continue  # zniknęła: sprzedaż po ostatniej cenie
            held[j] *= a1 / a0
        pv1 = cash + sum(held.values()); rets.append(pv1 / pv0 - 1)
        # 2) decyzje na koniec miesiąca m (sygnał) -> pozycja na m+1
        for j in list(held):
            if not (Av[i, j] > sma[i, j]): cash += held.pop(j) * (1 - cost); ntr += 1
        free = slots - len(held)
        if free > 0 and spy_ok[i]:
            c = [tk.get_loc(t) for t in lst.get(m.year, []) if t in tk]
            cand = [j for j in c if j not in held and mom[i, j] > thr and Av[i, j] > sma[i, j]]
            cand.sort(key=lambda j: -mom[i, j]); tot = cash + sum(held.values())
            for j in cand[:free]:
                amt = min(tot / slots, cash / (1 + cost))
                if amt <= 0: break
                cash -= amt * (1 + cost); held[j] = amt; ntr += 1
    return pd.Series(rets, index=months), ntr
def st(r):
    e = (1 + r).cumprod(); y = len(r) / 12; return dict(CAGR=(e.iloc[-1] ** (1 / y) - 1) * 100, DD=(e / e.cummax() - 1).min() * 100, Sharpe=r.mean() / r.std() * 12 ** .5)
def rep(r, nm):
    a = st(r); c1 = st(r[[m.year <= 2018 for m in r.index]])['CAGR']; c2 = st(r[[m.year >= 2019 for m in r.index]])['CAGR']; s1 = st(r[[m.year <= 2018 for m in r.index]])['Sharpe']; s2 = st(r[[m.year >= 2019 for m in r.index]])['Sharpe']
    return dict(strategia=nm, CAGR=a['CAGR'], DD=a['DD'], Sharpe=a['Sharpe'], C1=c1, C2=c2, S1=s1, S2=s2, najgorszy12m=((1 + r).rolling(12).apply(np.prod, raw=True) - 1).min() * 100)
out = []; allc = {}
for lab, A, pk in (('A: ceny z wycofanymi', pivot_ceny(), '/tmp/curves164b.pkl'), ('B: OHLC ocalałych', pivot_ohlc(), '/tmp/curves164.pkl')):
    curves, months = pd.read_pickle(pk)
    for N in (100, 200, 500):
        r, ntr = cem10(A, N); allc[(lab, N, 'CEM10')] = r
        rows = [rep(r, f'CEM10 ({ntr} transakcji)')]
        for name, sel in (('Keltner(10;1.5)', 'S3_trend_K10'), ('Supertrend(10;3)', 'S3_trend_K20'), ('Supertrend(7;3)', 'S3_trend_K10')):
            k = curves[(N, name, sel)]; kr = pd.Series(k, index=months); allc[(lab, N, name)] = kr; rows.append(rep(kr, f'{name} + siła trendu K{sel.split("K")[-1]}'))
        bk = pd.Series(curves[(N, 'koszyk')], index=months); allc[(lab, N, 'koszyk')] = bk; rows.append(rep(bk, f'Koszyk top {N}'))
        rows.append(rep(sp.pct_change().reindex(months).fillna(0), 'SPY'))
        T = pd.DataFrame(rows); T.insert(0, 'dane', lab); T.insert(1, 'N', N); out.append(T)
        print(lab, N); print(T.drop(columns=['dane', 'N']).round(2).to_string(), flush=True)
pd.concat(out).round(3).to_csv('/home/user/Momentum/research/wyniki/r215_cem10_vs_keltner.csv', index=False); pd.to_pickle(allc, '/tmp/curves165.pkl')
