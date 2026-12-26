import os
HERE = os.path.dirname(os.path.abspath(__file__))
_s = open(os.path.join(HERE, 'd10_etap136.py')).read()
exec(_s[:_s.index("H = {12:")])
m0 = pd.Period('2024-12', 'M')
AP2 = P[P.t.isin(set(X.t))].drop_duplicates(['t', 'ym']).pivot(index='ym', columns='t', values='adj').sort_index()
def zw0(t):
    s = AP2[t].dropna().loc[m0:]; return s.iloc[-1] / s.iloc[0] - 1 if len(s) and s.index[0] == m0 else np.nan
for nm, f in (('spełniają DZIŚ (styczeń 2026 raporty) 7/7 z PEG z historii', X.p7), ('spełniają DZIŚ 6/6 bez PEG', X.p6), ('spełniają DZIŚ ≥ 6/7', X.n7 >= 6)):
    tk = list(X[(X.rok == 2026) & f].t); v = [zw0(t) for t in tk]; v = [x for x in v if pd.notna(x)]
    print(nm, ': spółek', len(tk), ' zwrot od I 2025 (równe wagi):', round(100 * np.mean(v), 1), '% mediana', round(100 * np.median(v), 1), '%', flush=True)
tk = list(X[X.rok == 2026].t); v = [zw0(t) for t in tk]; v = [x for x in v if pd.notna(x)]; print('wszystkie z top 500 (dziś):', len(v), round(100 * np.mean(v), 1), '% mediana', round(100 * np.median(v), 1), flush=True)
tk = list(X[(X.rok == 2025) & X.p6].t); v = [zw0(t) for t in tk]; v = [x for x in v if pd.notna(x)]; print('dla porównania: spełniali 6/6 w STYCZNIU 2025 (bez wiedzy z przyszłości):', len(v), round(100 * np.mean(v), 1), flush=True)
