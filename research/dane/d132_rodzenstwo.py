"""Etap 179: co zrobiły od 2026-10-30 do 2026-12-24 wszystkie spółki z tym samym sygnałem co PANW (S8, CEM5) i AVGO (S10)."""
from d130_ruch30 import *   # noqa: F403
import yfinance as yf
x, S = przekroj(pd.Period('2026-10', 'M')); gr = {'CEM5: 5 pierwszych': ['MRNA', 'CRWD', 'SNOW', 'PANW', 'DELL'], 'S8 momentum+przychody (typ PANW)': list(x.index[S['S8_momentum_i_przych']]), 'S10 spadek+przychody (typ AVGO)': list(x.index[S['S10_spadek_i_przych']]), 'S1 momentum': list(x.index[S['S1_momentum']]), 'wszystkie 1000': list(x.index)}
T = sorted({t for l in gr.values() for t in l}); c = yf.download([t.replace('.', '-') for t in T] + ['SPY'], start='2026-10-28', auto_adjust=True, progress=False)['Close']; r = (c.ffill().iloc[-1] / c.loc['2026-10-30'] - 1).mul(100); w = []
print('do', c.index[-1].date(), 'SPY', round(r['SPY'], 1))
for n, l in gr.items():
    z = r.reindex([t.replace('.', '-') for t in l]).dropna().sort_values(ascending=False); w.append(dict(grupa=n, n=len(z), srednia=z.mean(), mediana=z.median(), plus30=(z >= 30).sum(), minus20=(z <= -20).sum()))
    if len(l) <= 70: print(n, ' '.join(f'{t} {v:+.0f}' for t, v in z.items()))
print(pd.DataFrame(w).round(1).to_string(index=False)); pd.DataFrame(w).round(2).to_csv('../wyniki/r229_od_pazdziernika.csv', index=False)
