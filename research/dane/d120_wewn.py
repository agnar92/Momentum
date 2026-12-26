"""Etap 177, kontrole A2 (tożsamości i skoki) i A3 (lista spółek)."""
import numpy as np, pandas as pd, json, warnings; warnings.filterwarnings('ignore')
P = pd.read_parquet('panel177.parquet'); U = pd.read_parquet('uniwersum177.parquet').drop_duplicates(['rok', 't'])
J = P[(P.D.dt.month == 1) & (P.D.dt.year >= 2012)].copy(); n = len(J); print('== A2 tożsamości (styczeń 2012-26), obserwacji', n)
def nar(nazwa, war, gdzie): m = war & gdzie; print(f'  {nazwa}: {m.sum()} z {gdzie.sum()} = {100 * m.sum() / max(gdzie.sum(), 1):.2f} %'); return m
a = J.akt0
nar('gotówka > aktywa', J.cash0 > a * 1.001, J.cash0.notna()); nar('aktywa obrotowe > aktywa', J.ao0 > a * 1.001, J.ao0.notna())
nar('pasywa ≠ aktywa (±1 %)', (J.pas0 - a).abs() > .01 * a, J.pas0.notna())
kap_ = J.eqc0.fillna(J.eq0); nar('zobowiązania + kapitał ≠ aktywa (±5 %)', (J.zob0 + kap_ + J.temp0.fillna(0) - a).abs() > .05 * a, J.zob0.notna() & kap_.notna())
nar('dług > aktywa − kapitał (+5 % aktywów)', J.dlug0 > a - J.eq0 + .05 * a, J.dlug0.notna() & J.eq0.notna())
nar('brak długu (NaN)', J.dlug0.isna(), a.notna()); nar('dług = 0', J.dlug0 == 0, J.dlug0.notna())
print('== A2 skoki rok do roku (> 10×)')
for k in ('akt', 'rev', 'wad', 'eq', 'ocf'):
    x, y = J[k + '0'].abs(), J[k + '1'].abs(); m = (x > 0) & (y > 0) & ((x > 10 * y) | (y > 10 * x)); nar(k, m, (x > 0) & (y > 0)); 
    if k in ('akt', 'wad'): print('     ', J[m][['t', 'rok', k + '0', k + '1']].head(12).to_string(index=False).replace('\n', '\n      '))
m = (J.dlug1 > .1 * J.akt1) & ((J.dlug0 == 0) | J.dlug0.isna()); nar('dług znika (był > 10 % aktywów)', m, J.dlug1 > .1 * J.akt1)
print('     przykłady:', J[m].sample(min(10, m.sum()), random_state=1)[['t', 'rok', 'dlug0', 'dlug1']].values.tolist())
