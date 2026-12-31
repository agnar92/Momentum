"""Etap 230: skąd przewaga zwykłej listy nad 2 najlepszymi sektorami w latach 2016–2020 (opis)."""
import d231_sektory as D
from d231_sektory import *   # noqa: F403
from d228_dlaczego_2021 import slad
if __name__ == '__main__':
    d = pd.read_csv('../wyniki/r280_krzywa.csv', index_col=0); OKR = (('2012-01', '2015-12'), ('2015-12', '2020-12'), ('2020-12', '2023-12'), ('2023-12', '2026-11'))
    for a, b in OKR: n = len(pd.period_range(a, b, freq='M')) - 1; print(a, b, {c: round(100 * ((d[c][b] / (d[c][a] if a in d.index else 1)) ** (12 / n) - 1), 1) for c in d})
    D.SEKT = {t: DZ.get(n) or D._S[t] or 'XLI' for t, n in enumerate(TK)}; e = pd.read_parquet('sektory230.parquet')[E9]; e.index = pd.PeriodIndex(e.index, freq='M'); mo = e / e.shift(12) - 1; rk = przygotuj()[0]['kąt']; _, sk = slad(rk, T1); sk['s'] = [D.sek(TI[t], m - 1) for t, m in zip(sk.t, sk.m)]; top = {m: mo.loc[m - 1].dropna().nlargest(2).index.tolist() for m in sk.m.unique()}; sk['w2'] = [s in top[m] for s, m in zip(sk.s, sk.m)]
    for a, b in OKR: g = sk[(sk.m > a) & (sk.m <= b)]; print(a, b, 'udział spółek listy w 2 najlepszych sektorach %', round(100 * g.w2.mean()), 'śr. zwrot mies. w / poza', round(100 * g.r[g.w2].mean(), 2), round(100 * g.r[~g.w2].mean(), 2), '| najwięcej dały spoza:', (100 * g[~g.w2].groupby('t').wkl.sum()).nlargest(6).round(0).to_dict(), '| liderzy', pd.Series([x for m, v in top.items() if a < str(m) <= b for x in v]).value_counts().head(4).to_dict())
