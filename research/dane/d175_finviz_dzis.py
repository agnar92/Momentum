"""Etap 189: dzisiejsza lista skanu z bieżących kursów Yahoo (spółki z docs/data/lista.json)."""
import json, numpy as np, pandas as pd, yfinance as yf
d = json.load(open('../../docs/data/lista.json')); r = d.get('rows') or d['spolki']; r = [x for x in r if (x.get('mc') or 0) >= 1e10]; T = [x['t'].replace('.', '-') for x in r]; P = {}
c = pd.concat([yf.download(T[i:i + 200], period='14mo', auto_adjust=True, progress=False)['Close'] for i in range(0, len(T), 200)], axis=1).dropna(how='all').ffill(limit=5)
m = pd.concat([yf.download([*T[i:i + 200], 'SPY'], period='5y', interval='1mo', auto_adjust=True, progress=False)['Close'].pct_change(fill_method=None).pipe(lambda z: z.drop(columns='SPY').apply(lambda a: a.cov(z.SPY) / z.SPY[a.notna()].var())) for i in range(0, len(T), 200)])
g = lambda n: (c.iloc[-1] / c.iloc[-1 - n] - 1) * 100
X = pd.DataFrame(dict(m1=g(21), m3=g(63), m6=g(126), sma200=(c.iloc[-1] / c.rolling(200).mean().iloc[-1] - 1) * 100, beta=m.reindex(c.columns))); X['mc'] = pd.Series({x['t'].replace('.', '-'): x['mc'] / 1e9 for x in r}); X['s'] = pd.Series({x['t'].replace('.', '-'): x.get('s') for x in r})
print('dzień', c.index[-1].date(), 'spółek ≥ 10 mld', len(X)); Y = X[(X.m1 > 0) & (X.m3 > 0) & (X.sma200 > 0) & (X.beta < 2)].sort_values('m6', ascending=False); print('przechodzi', len(Y)); print(Y.head(25).round(1).to_string()); print(X.loc[[t for t in ('PANW', 'AVGO', 'NVDA', 'MU') if t in X.index]].round(1).to_string()); Y.head(50).round(2).to_csv('../wyniki/r239_dzis.csv')
X.round(3).to_csv('../wyniki/r240_dzis_wszystkie.csv'); Z = X[(X.beta >= 2)].sort_values('m6', ascending=False).head(12); print('odrzucone przez betę:', Z.m6.round(0).to_dict())
