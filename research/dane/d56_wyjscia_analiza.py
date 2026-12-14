import pandas as pd, numpy as np
R = pd.read_parquet('wyjscia_wyniki.parquet')
b = ['cena < góra chmury', 'cena < dół chmury', 'Tenkan < Kijun', 'cena < Kijun', 'chmura spadkowa', 'Chikou < cena', 'świeże przecięcie Tenkan↓Kijun', 'świeże przebicie Kijun↓ ceną']
M = R.maska.astype(int).values
R['wyjście'] = [' LUB '.join(b[k] for k in range(8) if m >> k & 1) for m in M]
R['n_atomow'] = [bin(m).count('1') for m in M]
def t(x, n=None):
    x = x[['L', 'N', 'wyjście', 'CAGR', 'Sharpe', 'DD', 'sr_trzymanie', 'wejsc', 'CAGR1', 'CAGR2']].copy().round(1)
    x.columns = ['L (mies.)', 'N', 'wyjście', 'CAGR %', 'Sharpe', 'maks. obsunięcie %', 'śr. czas trzymania (mies.)', 'liczba wejść', 'CAGR 2018–22', 'CAGR 2023–26']
    return x.to_markdown(index=False)
o = ['Okres 2018-01 → 2026-11, wykres miesięczny, 160 OBECNYCH największych spółek (przeżywalność), koszt 0,1 %, bez korekty na wielokrotne testy. Wejście: spółki o najwyższym zwrocie z L miesięcy (nie kupuję spółki, która już spełnia warunek wyjścia); wyjście: alternatywa podzbioru sygnałów Ichimoku; pozycja trzymana do sygnału wyjścia. Portfel jest zawsze zainwestowany w 100 % miejsc (momentum zawsze znajdzie spółkę), więc „najdłużej w pozycji” = średni czas trzymania jednej pozycji.\n']
o.append('### 1. Mediana wszystkich 255 wyjść wg L (N = 5 / N = 10)\n' + R.groupby(['N', 'L'])[['CAGR', 'DD', 'sr_trzymanie']].median().round(1).reset_index().to_markdown(index=False))
for N in (5, 10):
    s = R[R.N == N]
    o.append(f'\n### 2. N = {N}: najmniejsze obsunięcie przy CAGR ≥ 25 %\n' + t(s[s.CAGR >= 25].nlargest(8, 'DD')))
    o.append(f'\n### 3. N = {N}: najdłuższe trzymanie przy CAGR ≥ 25 %\n' + t(s[s.CAGR >= 25].nlargest(8, 'sr_trzymanie')))
    o.append(f'\n### 4. N = {N}: najwyższy Sharpe\n' + t(s.nlargest(6, 'Sharpe')))
    o.append(f'\n### 5. N = {N}: najwyższy CAGR\n' + t(s.nlargest(5, 'CAGR')))
for N in (5, 10):
    s = R[R.N == N]; rows = []
    for k in range(8):
        z = s[((s.maska.astype(int).values >> k) & 1) == 1]; w = s[((s.maska.astype(int).values >> k) & 1) == 0]
        rows.append([b[k], *z[['CAGR', 'DD', 'sr_trzymanie', 'wejsc']].median().round(1).tolist(), *w[['CAGR', 'DD', 'sr_trzymanie', 'wejsc']].median().round(1).tolist()])
    o.append(f'\n### 6. N = {N}: wpływ sygnału wyjścia (mediana po regułach z sygnałem | bez niego)\n' + pd.DataFrame(rows, columns=['sygnał', 'CAGR z', 'DD z', 'trzymanie z', 'wejść z', 'CAGR bez', 'DD bez', 'trzymanie bez', 'wejść bez']).to_markdown(index=False))
    sing = s[s.maska.astype(int).isin([1 << k for k in range(8)])]
    g = sing.groupby('wyjście')[['CAGR', 'Sharpe', 'DD', 'sr_trzymanie', 'wejsc']].median().round(1).reset_index()
    o.append(f'\n### 7. N = {N}: pojedyncze sygnały wyjścia (mediana po L = 1…12)\n' + g.to_markdown(index=False))
open('/tmp/r194.md', 'w').write('\n'.join(o)); print('\n'.join(o))
