"""Etap 148 (uzupełnienie): korelacja rang (IC) każdego parametru filtrów A i B z późniejszym zwrotem. Uruchom: python3 d42_ic148.py"""
import os, numpy as np, pandas as pd
src = open('d41_etap148.py').read().split('# ---------- warunki')[0]
exec(src)
V = panel[(panel.kind == 'VI') & (panel.kap_real >= 2e9)].copy()
V['a6n'] = V.a6.astype(float)
V['b4c'] = V.b4v.replace([np.inf, -np.inf], np.nan).clip(-10, 50)
V['b3c'] = V.b3v.replace([np.inf, -np.inf], np.nan).clip(-5, 20)
F = {'A1 przychody/akcję CAGR 5l': 'a1v', 'A2 EBIT/akcję CAGR 5l': 'a2v', 'A3 kapitalizacja (real)': 'kap_real', 'A4 lata dywidenda/skup': 'a4n',
     'A5 lata wzrostu przychodów': 'a5r', 'A5 lata wzrostu EBIT': 'a5e', 'A6 cena > 3l i 5l temu': 'a6n', 'B2 dług/aktywa (−)': 'b2v', 'B3 CFO/dług': 'b3c',
     'B4 pokrycie odsetek': 'b4c', 'B5 current ratio': 'b5v', 'B6 Ohlson P (−)': 'b6v', 'B7 mediana wzrostu przychodów': 'b7v', 'B8 mediana wzrostu EPS': 'b8v'}
rows = []; rng = np.random.default_rng(1)
for nm, c in F.items():
    row = [nm]
    for h in (12, 36, 60):
        ics = []
        for D, g in V.groupby('D'):
            g = g[g[c].notna() & g[f'r{h}'].notna()]
            if len(g) >= 30: ics.append(g[c].rank().corr(g[f'r{h}'].rank()))
        ics = np.array(ics)
        if len(ics) < 3: row.append('–'); continue
        bs = rng.choice(ics, (2000, len(ics))).mean(1); k = len(ics) // 2
        row.append(f'{ics.mean():+.3f} [{np.percentile(bs,2.5):+.2f};{np.percentile(bs,97.5):+.2f}] {"✔" if (np.percentile(bs,2.5)>0 or np.percentile(bs,97.5)<0) and np.sign(ics[:k].mean())==np.sign(ics[k:].mean())==np.sign(ics.mean()) else ""}')
    rows.append(row)
t = pd.DataFrame(rows, columns=['parametr', 'IC 12 m', 'IC 36 m', 'IC 60 m'])
md = '## 10. Korelacja rang (IC) parametrów A i B z późniejszym zwrotem (baza ≥ 2 mld realnych, decyzje VI 2015–2025; średnia IC po datach [CI bootstrap]; ✔ = CI bez zera + ten sam znak w obu połowach)\n\n' + t.to_markdown(index=False) + '\n'
open('../wyniki/r186_etap148.md', 'a').write('\n' + md); print(md)
