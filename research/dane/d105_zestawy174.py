"""Etap 174, część 2: wszystkie pary i trójki wskaźników; wybór w jednym okresie -> sprawdzian w drugim."""
exec(open('d104_etap174.py').read().split("if __name__ == '__main__':")[0])
pd.set_option('display.width', 230); pd.set_option('display.max_colwidth', 90); al = np.ones(len(M), bool)
cmb = [c for k in (2, 3) for c in itertools.combinations(range(len(FUND)), k)]; print('zestawów', len(cmb)); XF = {y: D['X'][FUND].fillna(.5).values.T.astype(np.float32) for y, D in DANE.items()}
rng = np.random.default_rng(3); SZ = {y: rng.random((60, len(D['g']))).astype(np.float32) for y, D in DANE.items()}
def licz(f, zr, lista):
    o = []
    for a in range(0, len(lista), 4000):
        ch = lista[a:a + 4000]; C = np.zeros((len(ch), zr[2012].shape[0]), np.float32)
        for i, c in enumerate(ch): C[i, list(c)] = 1 / len(c)
        r = bieg(lambda y, D: f(C @ zr[y], D)); o.append(pd.DataFrame(dict(c1=cagr(r[:, H1]) * 100, c2=cagr(r[:, H2]) * 100, c=cagr(r) * 100, dd=dd(r) * 100, t1=tst(r, H1), t2=tst(r, H2), t=tst(r, al), Sh=r.mean(1) / r.std(1) * 12 ** .5)))
    return pd.concat(o, ignore_index=True)
W = {}
for k in ('K1', 'K2', 'K3'):
    o = licz(K[k], XF, cmb); o['nazwa'] = [' + '.join(FUND[i] for i in c) for c in cmb]; o['oba'] = (o.c1 > b1) & (o.c2 > b2); W[k] = o
    s = licz(K[k], SZ, cmb[:0] + [c for c in itertools.combinations(range(60), 3)][:3000]); so = (s.c1 > b1) & (s.c2 > b2)
    a, b = o.nlargest(50, 't1'), o.nlargest(50, 't2')
    print(f"\n{k}: bije SPY w obu okresach {o.oba.mean() * 100:.0f} % zestawów (losowe sygnały {so.mean() * 100:.0f} %); korelacja t1–t2 {o.t1.corr(o.t2, method='spearman'):.2f}")
    print(f"  50 najlepszych 2012–18 -> 2019–26: mediana {a.c2.median():.1f} %/rok, bije SPY ({b2}) {(a.c2 > b2).mean() * 100:.0f} %; wszystkie zestawy mediana {o.c2.median():.1f}, losowe {s.c2.median():.1f}")
    print(f"  50 najlepszych 2019–26 -> 2012–18: mediana {b.c1.median():.1f} %/rok, bije SPY ({b1}) {(b.c1 > b1).mean() * 100:.0f} %; wszystkie {o.c1.median():.1f}, losowe {s.c1.median():.1f}")
    print(a.head(6)[['nazwa', 'c1', 'c2', 'dd', 'Sh', 't']].round(2).to_string(index=False))
sr = pd.DataFrame({'nazwa': W['K1'].nazwa, **{f'{k}_{x}': W[k][x] for k in W for x in ('c1', 'c2', 'c', 'dd', 'Sh', 't', 't1', 't2')}}); sr['ile'] = sum(W[k].oba.astype(int) for k in W); sr['min_t'] = sr[[f'{k}_t{h}' for k in W for h in (1, 2)]].min(axis=1); sr['sr_t'] = sr[[f'{k}_t' for k in W]].mean(axis=1)
sr.sort_values('min_t', ascending=False).head(500).round(2).to_csv('../wyniki/r224_zestawy_top500.csv', index=False)
print('\nzestawy bijące SPY w obu okresach we wszystkich 3 budowach:', int((sr.ile == 3).sum()), 'z', len(sr))
wsk = []
for i, n in enumerate(FUND):
    m = np.array([i in c for c in cmb]); wsk.append((n, (sr.ile[m] == 3).mean() * 100, sr.sr_t[m].mean(), sr[[f'{k}_t1' for k in W]].mean(axis=1)[m].mean(), sr[[f'{k}_t2' for k in W]].mean(axis=1)[m].mean()))
w = pd.DataFrame(wsk, columns=['wskaznik', 'proc_zestawow_3z3', 'sr_t', 't_12_18', 't_19_26']).sort_values('proc_zestawow_3z3', ascending=False); w.round(2).to_csv('../wyniki/r224_wklad.csv', index=False); print('korelacja wkładu między okresami', round(w.t_12_18.corr(w.t_19_26, method='spearman'), 2)); print(w.round(2).to_string(index=False))
print(sr.sort_values('min_t', ascending=False).head(15)[['nazwa', 'min_t', 'sr_t', 'K1_c1', 'K1_c2', 'K1_dd', 'K1_Sh', 'K2_c1', 'K2_c2', 'K2_dd', 'K2_Sh', 'K3_c1', 'K3_c2']].round(1).to_string(index=False))
sr['disc'] = sr[[f'{k}_t1' for k in W]].mean(axis=1); print('\nWYBÓR TYLKO Z 2012–18 (średnie t z 3 budów):'); q = sr.nlargest(10, 'disc'); print(q[['nazwa', 'disc', 'K1_c1', 'K1_c2', 'K1_dd', 'K2_c1', 'K2_c2', 'K2_dd', 'K3_c1', 'K3_c2']].round(1).to_string(index=False))
