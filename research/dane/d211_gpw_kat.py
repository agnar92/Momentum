"""Etap 215: kąt linii z 30 tygodni na GPW (dzisiejszy skład indeksów, więc tylko porównanie z tą samą pulą)."""
import sys
import warnings

import numpy as np
import pandas as pd
warnings.filterwarnings("ignore")
C = pd.read_pickle(sys.argv[1])['Close']; C.index = pd.to_datetime(C.index); C = C[C.index <= '2026-11-27']; C = C.where(C > 0); r_ = C.ffill(limit=4).pct_change(fill_method=None); C = C.where(~((r_ > 2) | (r_ < -.67))).ffill(limit=4); L = np.log(C)
km = (C.index + pd.Timedelta(days=4)).to_period('M'); kon = pd.Series(range(len(C)), index=km).groupby(level=0).last(); W_ = C.iloc[kon.values].set_axis(kon.index); R = W_.pct_change(fill_method=None); pula = R.mean(axis=1)
def kat(W):
    o = {}; x = np.arange(W) - (W - 1) / 2
    for m, i in kon.items():
        if i >= W - 1: Y = L.values[i - W + 1:i + 1]; o[m] = pd.Series((x @ np.nan_to_num(Y - np.nanmean(Y, 0))) / (x @ x), L.columns).where(np.isfinite(Y).all(0))
    return pd.DataFrame(o).T
def bety():
    o = {}
    for j, m in enumerate(R.index): a = R.iloc[max(0, j - 59):j + 1]; p = pula.reindex(a.index); n = a.notna().sum(); o[m] = (a.apply(lambda s: s.cov(p)) / p.var()).where(n >= 24)
    return pd.DataFrame(o).T
def test(S, N, K, vt, B, od, do, koszt=.003, rowno=True):
    w = {}; out = []; zak = 0
    for m in pd.period_range(od, do, freq='M'):
        d = m - 1; s = S.loc[d].dropna()
        if B is not None: s = s[B.loc[d].reindex(s.index) < 2]
        s = s.sort_values(ascending=False); top = set(s.index[:K * N]); st = dict(w); w = {t: a for t, a in w.items() if t in top}; now = [t for t in s.index if t not in w][:max(0, N - len(w))]; zak += len(now); w = {t: 1 / N for t in [*w, *now]}; ob = sum(abs(w.get(t, 0) - st.get(t, 0)) for t in {*w, *st})
        e = 1.
        if vt: h = R.loc[d - 5:d, list(w)].mean(axis=1); e = min(1, vt / max(h.std(ddof=0) * 12 ** .5, .01))
        x = R.loc[m].reindex(list(w)).fillna(0); g = sum(a * x[t] for t, a in w.items()); out.append(e * g - koszt * ob / 2 * e); w = {t: a * (1 + x[t]) / (1 + g) for t, a in w.items()}
    return np.array(out), zak / len(out) * 12
cagr = lambda x: 100 * (np.prod(1 + x) ** (12 / len(x)) - 1); sh = lambda x: x.mean() / x.std() * 12 ** .5
def dd(x): v = np.r_[1, np.cumprod(1 + x)]; return 100 * (v / np.maximum.accumulate(v) - 1).min()
if __name__ == '__main__':
    B = bety(); S6 = W_ / W_.shift(6) - 1; KA = {W: kat(W) for W in (26, 30, 39, 52)}; T = []; O = ('2010-02', '2026-11'); X = pula.loc[O[0]:O[1]].values; h = len(X) // 2; P8 = pula.loc['2007-02':'2010-01'].values; T.append(dict(n='pula po równo', CAGR=cagr(X), DD=dd(X), Sh=sh(X), I=cagr(X[:h]), II=cagr(X[h:]), c08=cagr(P8), dd08=dd(P8)))
    for n, S, b, vt, K in [('6 mies. (obecna lista)', S6, None, None, 1), ('6 mies., poza 3N, vt', S6, None, .25, 3)] + [(f'kąt {W}{" beta<2" if b is not None else ""}{" vt" if v else ""}', KA[W], b, v, 3) for W in KA for b in (None, B) for v in (None, .25) if W == 30 or (b is not None and v)] + [('kąt 30 beta<2 vt, poza 2N', KA[30], B, .25, 2), ('kąt 30 beta<2 vt, poza 5N', KA[30], B, .25, 5)]:
        q = {N: test(S, N, K, vt, b, *O) for N in (5, 10, 20)}; q8 = [test(S, N, K, vt, b, '2007-02', '2010-01')[0] for N in q]; md = lambda f: np.median([f(x[0]) for x in q.values()]); df = np.mean([x[0] for x in q.values()], 0) - X; u = df - df.mean(); k = len(u); v = (u @ u + 2 * sum((1 - j / 7) * (u[j:] @ u[:-j]) for j in range(1, 7))) / k; T.append(dict(n=n, CAGR=md(cagr), DD=md(dd), Sh=md(sh), I=md(lambda x: cagr(x[:h])), II=md(lambda x: cagr(x[h:])), c08=np.median([cagr(x) for x in q8]), dd08=np.median([dd(x) for x in q8]), t_pula=df.mean() / (v / k) ** .5, N5=cagr(q[5][0]), N10=cagr(q[10][0]), N20=cagr(q[20][0]), DD10=dd(q[10][0]), zak10=q[10][1]))
    T = pd.DataFrame(T); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r265_gpw.csv', index=False); print('spółek w puli', {y: int(R.loc[f'{y}-01'].notna().sum()) for y in (2007, 2010, 2015, 2020, 2026)}, 'beta>=2 dziś', int((B.iloc[-1] >= 2).sum()), 'brak', int(B.iloc[-1].isna().sum()))
