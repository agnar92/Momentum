"""Etap 167b: te same ceny, 2012-2026, różne definicje listy top 100: czy to lista (sektory / kapitalizacja) odpowiada za różnicę KC vs CEM10."""
import sys; sys.path.insert(0, '.')
src = open('d88_okresy_ceny_m.py').read().split("rows = []; yr = {}")[0].replace('A = A.where(~(A.pct_change() > 4)); ', '').replace("if '-' not in t and '_old' not in t", 'if True')
exec(src)
U = pd.read_parquet('uniwersum.parquet'); U['r2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first')
OK = U[U.k10 & (U.wyk == 'OK')]
oklist = {y: set(g.t) for y, g in OK.groupby('rok')}
kap = {y: [t for t in g[g.r2 <= 100].sort_values('r2').t if t in tk] for y, g in OK.assign(r2=OK.groupby('rok')['kap'].rank(ascending=False, method='first')).groupby('rok')}
KS = d.keltner(10, 1.5); base = listy(100)
wersje0 = {'A: obrót dolarowy, wszystkie sektory (jak etap 167)': base,
          'B: obrót dolarowy, tylko spółki 10-K bez wykluczonych sektorów': {y: [t for t in listy(400)[y] if t in oklist.get(y, set())][:100] for y in range(2012, 2027)},
          'C: kapitalizacja z SEC, bez wykluczonych sektorów (jak etap 165)': kap}
wersje = {k: v for k, v in wersje0.items() if k.startswith('C')}
rows = []
for nm, ls in wersje.items():
    ls = {y: v for y, v in ls.items() if y >= 2012}
    res = {'Keltner K10': d.sim(KS[0], KS[1], ls, 10, a='2012-01', b='2026-10'), 'Keltner bez doboru': d.sim(KS[0], KS[1], ls, None, a='2012-01', b='2026-10'), 'CEM10': d.cem10(ls, a='2012-01', b='2026-10'), 'Koszyk': d.basket(ls, a='2012-01', b='2026-10')}
    for k, r in res.items():
        c, dd, s = d.stat(r); rows.append(dict(lista=nm, strategia=k, CAGR=c, DD=dd, Sharpe=s))
T = pd.DataFrame(rows).round(2); T.to_csv('/home/user/Momentum/research/wyniki/r217_lista_vs_wynik_bez_czyszczenia.csv', index=False); print(T.to_string())
