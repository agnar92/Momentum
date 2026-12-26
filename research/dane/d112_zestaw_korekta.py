"""Etap 175: zestaw z etapu 174 (ROIC + wypłaty + mniej akcji) z poprawionym ROIC."""
exec(open('d110_etap175.py').read().split("\nif __name__ == '__main__':")[0]); O = lambda r: opis(r).iloc[0][['CAGR', 'h1', 'h2', 'DD', 'Sh', 't', 't2']].to_dict()
F2 = pd.read_parquet('cechy174.parquet').drop_duplicates(['rok', 't']); c1 = pd.read_parquet('cechy175.parquet').query('m == 1').drop_duplicates(['rok', 't']); F2 = F2.merge(c1[['rok', 't', 'roic']].rename(columns={'roic': 'rn'}), on=['rok', 't'], how='left')
def test(kol, sek=False):
    for y, D in DANE.items():
        g = F2[F2.rok == y].set_index('t').reindex(D['g'].t); D['Z'] = pd.DataFrame({'r': g[kol].values, 'w': g.stopa_wyplat.values, 'a': -g.zm_akcji1.values}); s = pd.Series(D['g'].t).map(UY[y].sek).values
        D['Q'] = (D['Z'].groupby(s) if sek else D['Z']).rank(pct=True).fillna(.5).mean(1).values[None].astype(np.float32); D['sk'] = s
    def w(y, D):
        if not sek: return topn(D['Q'], 20)
        q = D['Q'][0]; W = np.zeros((1, len(q)), np.float32)
        for k in set(D['sk']): m = np.where(D['sk'] == k)[0]; n = max(1, round(20 * len(m) / len(q))); W[0, m[np.argsort(-q[m], kind='stable')[:n]]] = len(m) / len(q) / n
        return W / W.sum()
    return bieg(w)[0], bieg(lambda y, D: topn(D['Q'], 20, D['big']))[0]
for k, n in (('roic', 'stary ROIC'), ('rn', 'poprawiony ROIC')): a, b = test(k); print(n, O(a), '\n   ze 100:', O(b), '\n   sektorowo:', O(test(k, True)[0]))
F2['x'] = np.nan; print('bez ROIC (wypłaty + mniej akcji)', O(test('x')[0]))
