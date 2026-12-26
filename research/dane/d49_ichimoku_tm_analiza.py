"""Etap 151: analiza wyników d46 -> research/wyniki/r189_etap151.md"""
import os, sys, numpy as np, pandas as pd
FQ = sys.argv[1]
os.chdir(os.path.dirname(os.path.abspath(__file__)))
R = pd.read_parquet(f'ichimoku_wyniki_{FQ}.parquet'); bh = np.load(f'ichimoku_bh_{FQ}.npy')
EN = ['M1 12−1>0', 'M2 górna tercja 12−1', 'I1 cena>chmura', 'I2 Tenkan>Kijun', 'I3 cena>Kijun', 'I4 chmura wzr.', 'I5 Chikou>cena']
XN = ['XM1 12−1≤0', 'XM2 rank<50', 'XI1 cena<góra chmury', 'XI1b cena<dół chmury', 'XI2 Tenkan<Kijun', 'XI3 cena<Kijun', 'XI4 chmura spadk.', 'XI5 Chikou<cena']
def nm(m, names, sep): return sep.join(n.split(' ')[0] for k, n in enumerate(names) if (m >> k) & 1)
R['E'] = R.e.map(lambda m: nm(m, EN, '∧')); R['X'] = R.x.map(lambda m: nm(m, XN, '∨'))
B = dict(cagr_d=bh[0], sh_d=bh[1], dd_d=bh[2], cagr_h=bh[3], sh_h=bh[4], dd_h=bh[5], cagr=bh[6], sh=bh[7], dd=bh[8])
R['bije_sh'] = (R.sh_d > B['sh_d']) & (R.sh_h > B['sh_h'])
R['krit'] = (R.sh_h > B['sh_h']) & (R.cagr_h >= B['cagr_h'] - 0.02)
p = lambda x: f'{x * 100:.1f}'
out = ['# Wykres ' + ('TYGODNIOWY (discovery 2013–2018, holdout 2019–2026)' if FQ == 'W' else 'MIESIĘCZNY (discovery 2018-01 → 2022-06, holdout 2022-07 → 2026-11; krótka próba)') + '\n',
       'Tylko sprawdzenie. Protokół: `research/protokol.md` (etap 151). **Obciążenie przeżywalności:** 160 OBECNYCH największych spółek (zwycięzcy), więc kup-i-trzymaj jest bardzo mocny; porównujemy z nim i wyciągamy wnioski względne. Wykonanie na otwarciu następnego dnia, koszt 0,1 % za transakcję, gotówka 0 %.\n',
       f'**Kup i trzymaj koszyka (równe wagi 160 spółek):** discovery CAGR {p(B["cagr_d"])} %, Sharpe {B["sh_d"]:.2f}, DD {p(B["dd_d"])} %; holdout CAGR {p(B["cagr_h"])} %, Sharpe {B["sh_h"]:.2f}, DD {p(B["dd_h"])} %; całość CAGR {p(B["cagr"])} %, Sharpe {B["sh"]:.2f}, DD {p(B["dd"])} %.\n',
       f'Liczba reguł: {len(R)} (127 wejść × 255 wyjść).\n']
from scipy.stats import spearmanr
rho = spearmanr(R.sh_d, R.sh_h, nan_policy='omit')[0]; rhoc = spearmanr(R.cagr_d, R.cagr_h, nan_policy='omit')[0]
out.append('### 1. Ogólny obraz\n')
out.append(f'- Korelacja rang Sharpe\'a discovery vs holdout po wszystkich regułach: {rho:+.2f} (CAGR: {rhoc:+.2f}).')
out.append(f'- Reguł z Sharpe\'em wyższym niż kup-i-trzymaj w OBU okresach: {int(R.bije_sh.sum())} z {len(R)} ({R.bije_sh.mean() * 100:.1f} %).')
out.append(f'- Reguł z CAGR wyższym niż kup-i-trzymaj: discovery {int((R.cagr_d > B["cagr_d"]).sum())}, holdout {int((R.cagr_h > B["cagr_h"]).sum())}, całość {int((R.cagr > B["cagr"]).sum())}.')
out.append(f'- Mediana wszystkich reguł: Sharpe discovery {R.sh_d.median():.2f}, holdout {R.sh_h.median():.2f}; CAGR discovery {p(R.cagr_d.median())} %, holdout {p(R.cagr_h.median())} %; czas w rynku {R.czas_w_rynku.median() * 100:.0f} %.')
out.append(f'- Spełniających kryterium sukcesu na holdout (Sharpe > kup-i-trzymaj i CAGR ≥ kup-i-trzymaj − 2 pp): {int(R.krit.sum())} ({R.krit.mean() * 100:.1f} %).\n')
def tab(df, cols):
    t = df[cols].copy()
    return t.to_markdown(index=False)
def fmt(d):
    d = d.copy()
    for c in ['cagr_d', 'cagr_h', 'cagr', 'dd_d', 'dd_h', 'dd', 'czas_w_rynku']: d[c] = (d[c] * 100).round(1)
    for c in ['sh_d', 'sh_h', 'sh', 'wejsc_na_rok']: d[c] = d[c].round(2)
    return d
cols = ['E', 'X', 'cagr_d', 'sh_d', 'cagr_h', 'sh_h', 'dd_h', 'cagr', 'sh', 'czas_w_rynku', 'wejsc_na_rok']
hd = {'E': 'wejście', 'X': 'wyjście', 'cagr_d': 'CAGR disc %', 'sh_d': 'Sharpe disc', 'cagr_h': 'CAGR hold %', 'sh_h': 'Sharpe hold', 'dd_h': 'DD hold %', 'cagr': 'CAGR cał. %', 'sh': 'Sharpe cał.', 'czas_w_rynku': 'w rynku %', 'wejsc_na_rok': 'wejść/spółka-rok'}
def show(df): return fmt(df)[cols].rename(columns=hd).to_markdown(index=False)
top_sh = R.sort_values('sh_d', ascending=False).head(20)
out.append('### 2. Top 20 wg Sharpe\'a na DISCOVERY (wybór uczciwy) i ich wynik na holdout\n\n' + show(top_sh) + '\n')
out.append(f'Mediana Sharpe\'a holdout tej dwudziestki: {top_sh.sh_h.median():.2f} (wszystkie reguły: {R.sh_h.median():.2f}; kup-i-trzymaj {B["sh_h"]:.2f}); mediana CAGR holdout: {p(top_sh.cagr_h.median())} % (kup-i-trzymaj {p(B["cagr_h"])} %).\n')
top_c = R.sort_values('cagr_d', ascending=False).head(20)
out.append('### 3. Top 20 wg CAGR na DISCOVERY i ich wynik na holdout\n\n' + show(top_c) + '\n')
out.append(f'Mediana CAGR holdout tej dwudziestki: {p(top_c.cagr_h.median())} % (kup-i-trzymaj {p(B["cagr_h"])} %).\n')
top_h = R.sort_values('sh_h', ascending=False).head(15)
out.append('### 4. Top 15 wg Sharpe\'a na HOLDOUT (z perspektywy czasu — wybór po fakcie, nie dowód) \n\n' + show(top_h) + '\n')
top_a = R.sort_values('sh', ascending=False).head(15)
out.append('### 5. Top 15 wg Sharpe\'a na CAŁYM okresie (wybór po fakcie)\n\n' + show(top_a) + '\n')
kb = R[R.krit & R.bije_sh].sort_values('sh_d', ascending=False)
out.append(f'### 6. Reguły spełniające kryterium sukcesu (holdout: Sharpe > kup-i-trzymaj, CAGR ≥ −2 pp) ORAZ Sharpe > kup-i-trzymaj także na discovery: {len(kb)}\n')
if len(kb): out.append(show(kb.head(15)) + '\n')
# marginalne
rows = []
for k, n in enumerate(EN):
    a = R[(R.e.values >> k) & 1 == 1]; z = R[(R.e.values >> k) & 1 == 0]
    rows.append([n, len(a), p(a.cagr_h.mean()), f'{a.sh_h.mean():.2f}', f'{a.sh_d.mean():.2f}', p(z.cagr_h.mean()), f'{z.sh_h.mean():.2f}', f'{z.sh_d.mean():.2f}', f'{a.czas_w_rynku.mean() * 100:.0f}'])
out.append('### 7. Wpływ atomu WEJŚCIA (średnia po wszystkich regułach z atomem vs bez niego)\n\n' + pd.DataFrame(rows, columns=['atom', 'n z', 'CAGR hold z %', 'Sharpe hold z', 'Sharpe disc z', 'CAGR hold bez %', 'Sharpe hold bez', 'Sharpe disc bez', 'w rynku z %']).to_markdown(index=False) + '\n')
rows = []
for k, n in enumerate(XN):
    a = R[(R.x.values >> k) & 1 == 1]; z = R[(R.x.values >> k) & 1 == 0]
    rows.append([n, len(a), p(a.cagr_h.mean()), f'{a.sh_h.mean():.2f}', f'{a.sh_d.mean():.2f}', p(z.cagr_h.mean()), f'{z.sh_h.mean():.2f}', f'{z.sh_d.mean():.2f}', f'{a.czas_w_rynku.mean() * 100:.0f}'])
out.append('### 8. Wpływ atomu WYJŚCIA (średnia po regułach z atomem vs bez niego)\n\n' + pd.DataFrame(rows, columns=['atom', 'n z', 'CAGR hold z %', 'Sharpe hold z', 'Sharpe disc z', 'CAGR hold bez %', 'Sharpe hold bez', 'Sharpe disc bez', 'w rynku z %']).to_markdown(index=False) + '\n')
# typy wejścia
mom = R.e.values & 3; ich = R.e.values >> 2
typ = np.where((mom > 0) & (ich == 0), 'tylko momentum', np.where((mom == 0) & (ich > 0), 'tylko Ichimoku', 'momentum ∧ Ichimoku'))
R['typ_e'] = typ
mx = R.x.values & 3; ix = R.x.values >> 2
R['typ_x'] = np.where((mx > 0) & (ix == 0), 'tylko momentum', np.where((mx == 0) & (ix > 0), 'tylko Ichimoku', 'momentum ∨ Ichimoku'))
g = R.groupby(['typ_e', 'typ_x']).agg(n=('sh_h', 'size'), cagr_d=('cagr_d', 'mean'), sh_d=('sh_d', 'mean'), cagr_h=('cagr_h', 'mean'), sh_h=('sh_h', 'mean'), czas=('czas_w_rynku', 'mean'), max_sh_d=('sh_d', 'max'), max_sh_h=('sh_h', 'max')).reset_index()
for c in ['cagr_d', 'cagr_h', 'czas']: g[c] = (g[c] * 100).round(1)
for c in ['sh_d', 'sh_h', 'max_sh_d', 'max_sh_h']: g[c] = g[c].round(2)
out.append('### 9. Rodzaj wejścia × rodzaj wyjścia (średnie po regułach grupy)\n\n' + g.rename(columns={'typ_e': 'wejście', 'typ_x': 'wyjście', 'cagr_d': 'CAGR disc %', 'sh_d': 'Sharpe disc', 'cagr_h': 'CAGR hold %', 'sh_h': 'Sharpe hold', 'czas': 'w rynku %', 'max_sh_d': 'maks Sharpe disc', 'max_sh_h': 'maks Sharpe hold'}).to_markdown(index=False) + '\n')
# wybrane reguły referencyjne
ref = {'momentum 12−1: wejście M1, wyjście XM1': (1, 1), 'górna tercja: wejście M2, wyjście XM2': (2, 2),
       'klasyk Ichimoku: I1∧I2∧I5, wyjście XI1b': (4 + 8 + 64, 8), 'I1∧I2, wyjście XI2': (4 + 8, 16), 'I1, wyjście XI1': (4, 4), 'I3 (cena>Kijun), wyjście XI3': (16, 32),
       'M1∧I1∧I2, wyjście XM1∨XI1b': (1 + 4 + 8, 1 + 8), 'M1∧I1∧I2∧I5, wyjście XM1∨XI2': (1 + 4 + 8 + 64, 1 + 16)}
rr = []
for n, (e, x) in ref.items():
    r = R[(R.e == e) & (R.x == x)].iloc[0]
    rr.append([n, p(r.cagr_d), f'{r.sh_d:.2f}', p(r.cagr_h), f'{r.sh_h:.2f}', p(r.dd_h), p(r.cagr), f'{r.sh:.2f}', f'{r.czas_w_rynku * 100:.0f}', f'{r.wejsc_na_rok:.2f}'])
out.append('### 10. Wybrane reguły referencyjne\n\n' + pd.DataFrame(rr, columns=['reguła', 'CAGR disc %', 'Sharpe disc', 'CAGR hold %', 'Sharpe hold', 'DD hold %', 'CAGR cał. %', 'Sharpe cał.', 'w rynku %', 'wejść/spółka-rok']).to_markdown(index=False) + '\n')
open(f'/tmp/r190_{FQ}.md', 'w').write('\n'.join(out)); print('\n'.join(out))
