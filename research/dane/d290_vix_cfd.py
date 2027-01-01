"""Etap 271 cd.: VIX / VIX3M na S&P 500 i Nasdaq-100, ETF i CFD."""
import numpy as np
import pandas as pd
import yfinance as yf
px = yf.download(['^VIX', '^VIX3M', 'SPY', 'QQQ', '^GSPC', '^NDX', '^IRX'], start='2006-01-01', end='2026-12-01', auto_adjust=True, progress=False)['Close']; px.index = pd.DatetimeIndex(px.index).tz_localize(None); S = (px['^VIX'] / px['^VIX3M']).dropna(); d = px['^GSPC'].dropna().index; d = d[d > S.index[0]]; R = px[['SPY', 'QQQ', '^GSPC', '^NDX']].reindex(d).pct_change(fill_method=None).fillna(0); st = px['^IRX'].reindex(d).ffill().fillna(0).values / 100; dz = np.append(1, np.diff(d.values).astype('timedelta64[D]').astype(int))
cg = lambda r: 100 * (np.prod(1 + np.maximum(r, -1)) ** (252 / len(r)) - 1); sh = lambda r: np.mean(r) / np.std(r) * 252 ** .5
def dd(r): e = np.append(1, np.cumprod(1 + np.maximum(r, -1))); return 100 * (e / np.maximum.accumulate(e) - 1).min()
def gra(n, f, cfd, L):
    r = R[n].values; kosz = np.abs(np.diff(f, prepend=f[0])) * L * (.0002 if cfd else .0005); return L * f * r - (L * f * (st + .03) * dz / 365 if cfd else 0) - kosz
T = []; h = len(d) // 2; print('od', d[0].date(), 'dni', len(d))
for n, cfd, L in (('SPY', 0, 1), ('QQQ', 0, 1), ('^GSPC', 1, 1), ('^NDX', 1, 1), ('^GSPC', 1, 2), ('^NDX', 1, 2)):
    jed = np.ones(len(d)); wer = [('bez filtra', jed)]
    for nz, s in (('', S), ('śr. 5 dni ', S.rolling(5).mean())):
        for p in (.7, .8, .85, .9, .95, 1., 1.05): wer.append((f'{nz}wyjście > {p:.2f}', 1. - (s > p).reindex(d).ffill().shift(2).fillna(False).astype(float).values))
    wer.append(('odwrotnie: tylko > 1,00', (S > 1).reindex(d).ffill().shift(2).fillna(False).astype(float).values))
    for w, f in wer: r = gra(n, f, cfd, L); g = gra(n, jed * f.mean(), cfd, L); T.append(dict(co=f'{n.strip("^")} {"CFD" if cfd else "ETF"} {L}x', wersja=w, CAGR=cg(r), DD=dd(r), Sh=sh(r), I=cg(r[:h]), II=cg(r[h:]), w_poz=100 * f.mean(), zmian=np.sum(np.diff(f) != 0) / len(f) * 252, stala_CAGR=cg(g), stala_DD=dd(g)))
T = pd.DataFrame(T); print(T.round(1).assign(Sh=T.Sh.round(2)).to_string(index=False)); T.round(3).to_csv('../wyniki/r322_vix_cfd.csv', index=False)
