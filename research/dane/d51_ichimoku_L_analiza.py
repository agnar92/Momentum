"""Etap 151c: analiza (momentum 1-12 mies. + Ichimoku, wykres miesięczny, cały okres)."""
import os, pandas as pd
os.chdir(os.path.dirname(os.path.abspath(__file__)))
a = ['zwrot > 0', 'w górnej 1/3 rankingu zwrotu', 'cena > chmura', 'Tenkan > Kijun', 'cena > Kijun', 'chmura wzrostowa', 'Chikou > cena z 26 mies. temu']
b = ['zwrot ≤ 0', 'poniżej mediany rankingu', 'cena < góra chmury', 'cena < dół chmury', 'Tenkan < Kijun', 'cena < Kijun', 'chmura spadkowa', 'Chikou < cena']
fr = []
for L in range(1, 13):
    d = pd.read_parquet(f'ichimoku_L{L}.parquet'); d.insert(0, 'L', L); fr.append(d)
d = pd.concat(fr, ignore_index=True)
d['wejscie'] = [' + '.join(a[i] for i in range(7) if int(e) >> i & 1) for e in d.e]
d['wyjscie'] = [' LUB '.join(b[i] for i in range(8) if int(x) >> i & 1) for x in d.x]
E = d.e.astype(int).values; X = d.x.astype(int).values
d['m_we'] = (E & 3) > 0; d['i_we'] = (E >> 2) > 0
d['m_wy'] = (X & 3) > 0; d['i_wy'] = (X >> 2) > 0
C = ['L', 'wejscie', 'wyjscie', 'cagr', 'sh', 'dd', 'czas_w_rynku', 'wejsc_na_rok']
def tab(x):
    x = x[C].copy(); x['cagr'] = (x.cagr * 100).round(1); x['sh'] = x.sh.round(2); x['dd'] = (x.dd * 100).round(0); x['czas_w_rynku'] = (x.czas_w_rynku * 100).round(0)
    x.columns = ['L (mies.)', 'wejście', 'wyjście', 'CAGR %', 'Sharpe', 'maks. obsunięcie %', 'w rynku %', 'wejść/spółka-rok']
    return x.to_markdown(index=False)
o = []
o.append('Okres 2018-01 → 2026-11, wykres miesięczny, 160 obecnych największych spółek (obciążenie przeżywalności), koszt 0,1 %, bez korekty na wielokrotne testy. L = liczba miesięcy, z których liczony jest zwrot (momentum) i ranking.\n')
o.append('### 1. Najlepsze reguły ogółem (wg CAGR)\n' + tab(d.nlargest(15, 'cagr')))
o.append('\n### 2. Najlepsze reguły ogółem (wg Sharpe\'a)\n' + tab(d.nlargest(15, 'sh')))
p = d[d.m_we & d.i_we]
o.append('\n### 3. Momentum I Ichimoku w wejściu — wg CAGR\n' + tab(p.nlargest(15, 'cagr')))
o.append('\n### 4. Momentum I Ichimoku w wejściu — wg Sharpe\'a\n' + tab(p.nlargest(15, 'sh')))
q = d[d.m_we & d.i_we & d.m_wy & d.i_wy]
o.append('\n### 5. Momentum i Ichimoku w wejściu I w wyjściu — wg CAGR\n' + tab(q.nlargest(10, 'cagr')))
o.append('\n### 6. To samo — wg Sharpe\'a\n' + tab(q.nlargest(10, 'sh')))
o.append('\n### 7. Najlepsza reguła dla każdego L (momentum I Ichimoku w wejściu; wg CAGR)\n' + tab(p.loc[p.groupby('L').cagr.idxmax()]))
o.append('\n### 8. Najlepsza reguła dla każdego L (momentum I Ichimoku w wejściu; wg Sharpe\'a)\n' + tab(p.loc[p.groupby('L').sh.idxmax()]))
g = p.groupby('L').agg(cagr_mediana=('cagr', 'median'), sh_mediana=('sh', 'median'), cagr_max=('cagr', 'max'), sh_max=('sh', 'max')).round(3)
g['cagr_mediana'] *= 100; g['cagr_max'] *= 100
o.append('\n### 9. Wpływ długości momentum L (reguły z momentum i Ichimoku w wejściu)\n' + g.reset_index().rename(columns={'L': 'L (mies.)', 'cagr_mediana': 'CAGR mediana %', 'sh_mediana': 'Sharpe mediana', 'cagr_max': 'CAGR maks %', 'sh_max': 'Sharpe maks'}).to_markdown(index=False))
open('/tmp/r191.md', 'w').write('\n'.join(o))
print('\n'.join(o))
