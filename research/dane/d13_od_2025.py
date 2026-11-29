import os
HERE = os.path.dirname(os.path.abspath(__file__))
_s = open(os.path.join(HERE, 'd10_etap136.py')).read()
exec(_s[:_s.index("H = {12:")])
SPYj = json.loads(urllib.request.urlopen(f"https://eodhd.com/api/eod/SPY.US?period=m&from=2024-10-01&api_token={os.environ['EODHD_API_KEY']}&fmt=json", timeout=60).read())
SPY = pd.Series({pd.Period(r['date'][:7], 'M'): r['adjusted_close'] for r in SPYj}); m0 = pd.Period('2025-01', 'M')
print('okres:', m0, '→', DO, ' SPY:', round(100 * (SPY[DO] / SPY[m0] - 1), 1), '%', flush=True)
def zwrot(t): 
    s = AP[t].dropna(); s = s.loc[m0:]
    return s.iloc[-1] / s.iloc[0] - 1 if len(s) and s.index[0] == m0 else np.nan
for kol, n in (('p7', '7/7 (PEG z historii)'), ('p6', '6/6 bez PEG')):
    tk = list(X[(X.rok == 2025) & X[kol]].t); r = {t: zwrot(t) for t in tk}; v = [x for x in r.values() if pd.notna(x)]
    print(n, 'spółek:', len(tk), 'zwrot równych wag:', round(100 * np.mean(v), 1), '%, mediana', round(100 * np.median(v), 1), '%; najlepsze:', sorted(((round(100 * x), t) for t, x in r.items() if pd.notna(x)), reverse=True)[:6], 'najgorsze:', sorted(((round(100 * x), t) for t, x in r.items() if pd.notna(x)))[:3], flush=True)
# kryteria n>=6 z 7
tk = list(X[(X.rok == 2025) & (X.n7 >= 6)].t); v = [zwrot(t) for t in tk]; v = [x for x in v if pd.notna(x)]; print('≥ 6/7 (PEG z historii): spółek', len(tk), 'równe wagi', round(100 * np.mean(v), 1), '%', flush=True)
# wszystkie z top 500
tk = list(X[X.rok == 2025].t); v = [zwrot(t) for t in tk]; v = [x for x in v if pd.notna(x)]; print('wszystkie z top 500: równe wagi', round(100 * np.mean(v), 1), '% mediana', round(100 * np.median(v), 1), '%', flush=True)
