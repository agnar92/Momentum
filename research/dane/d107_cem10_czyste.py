"""Etap 174: CEM10 na oczyszczonym i uzupełnionym uniwersum (100 największych) + szczegóły wybranego zestawu."""
exec(open('d104_etap174.py').read().split("if __name__ == '__main__':")[0]); s = open('d98_cf_cem10.py').read(); exec(s[s.index('def cem('):s.index('def uni(')])
sv = sp.set_index(pd.to_datetime(sp.Date).dt.to_period('M')).SPY
def cem_na(U, nazwa):
    global A, AV, MOM6, SMA, OK, col
    Pp = pd.read_parquet('ceny_m.parquet', filters=[('t', 'in', sorted(set(U.t)))]); Pp['ym'] = pd.to_datetime(Pp.data).dt.to_period('M'); A = Pp.drop_duplicates(['t', 'ym'], keep='last').pivot(index='ym', columns='t', values='adj'); A = A.where(A > 0); A = A.where(~(A.pct_change(fill_method=None) > 4))
    AV = A.values; MOM6 = (A / A.shift(6) - 1).values; SMA = A.rolling(10).mean().values; q = sv.reindex(A.index); OK = (q > q.rolling(12).mean()).values; col = {t: j for j, t in enumerate(A.columns)}; L = {y: [t for t in g.nsmallest(100, 'r2').t if t in col] for y, g in U.groupby('rok')}
    r = cem(list(M), lambda m, i: (L[m.year], False)); print(nazwa, opis(r.values).iloc[0].to_dict()); return r
U0 = pd.read_parquet('uniwersum.parquet'); U0 = U0[U0.k10 & (U0.wyk == 'OK') & (U0.rok >= 2012)].copy(); U0['r2'] = U0.groupby('rok')['kap'].rank(ascending=False, method='first')
cem_na(U0, 'CEM10 stara lista'); U1 = pd.read_parquet('uniwersum174.parquet'); U1['r2'] = U1.groupby('rok')['kap'].rank(ascending=False, method='first'); c10 = cem_na(U1, 'CEM10 czysta lista').values
sc = lambda D, c: D['X'][c].fillna(.5).values.mean(1)[None].astype(np.float32); z = ['roic', 'stopa_wyplat', 'zm_akcji1']; b = bieg(lambda y, D: topn(sc(D, z), 20))
print('zestaw', opis(b).iloc[0].to_dict()); mx = [opis(.5 * b + .5 * c10[None]).iloc[0].to_dict()]; print('50/50 z CEM10', mx, 'korelacja', np.corrcoef(b[0], c10)[0, 1].round(2))
g = pd.DataFrame({'zestaw': b[0], 'SPY': spy, 'CEM10': c10}); print(((1 + g).groupby(np.array([m.year for m in M])).prod() - 1).mul(100).round(1).T.to_string())
for N in (10, 15, 30, 50): print(N, opis(bieg(lambda y, D: topn(sc(D, z), N))).iloc[0][['CAGR', 'h1', 'h2', 'DD', 't']].to_dict())
rng = np.random.default_rng(0); e = b[0] - spy; bl = [np.concatenate([e[i:i + 12] for i in rng.integers(0, len(e) - 12, 15)]).mean() * 1200 for _ in range(5000)]; print('nadwyżka pp/rok', round(e.mean() * 1200, 1), 'CI95 blokowy', np.percentile(bl, [2.5, 97.5]).round(1))
