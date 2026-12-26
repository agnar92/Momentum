"""Etap 182: portfele z ocen uczonych krocząco (B) vs najprostsze momentum, z i bez warunku rynku; krzywe. Test 2013–2026."""
from d153_kiedy_budowa import *   # noqa: F403
import d152_ocena as O
S0 = MR >= pd.Period('2013-02', 'M')
def w2(n, r, o=0):
    r = r[S0]; s = sr[S0]; h = MR[S0] <= pd.Period('2019-12', 'M'); a, d, sh = st(r); e = r - s; return dict(portfel=n, CAGR=a, DD=d, Sharpe=sh, do2019=st(r[h])[0], od2020=st(r[~h])[0], okna12=okna(r, s, 12), okna36=okna(r, s, 36), t_vs_spy=e.mean() / e.std() * len(e) ** .5, obrot=o)
if __name__ == '__main__':
    D = {m: g for m, g in O.A.groupby('m')}; ry = {m: bool(lsp[IDX.get_loc(m)] > lsp[IDX.get_loc(m) - 12]) for m in D}; w = [w2('SPY', sr)]; KR = {}
    for n, c in (('najprostsze momentum (śr. rang)', 'mom_sr'), ('6 mies.', 'mom6'), ('od zera, średnia 3', 'A_średnia'), ('od zera, drzewa', 'A_drzewa'), ('wśród zwycięzców, średnia 3', 'P_średnia'), ('wśród zwycięzców, drzewa', 'P_drzewa'), ('wśród zwycięzców, losowo', 'losowo w puli')):
        for N, H in ((10, 1), (20, 1), (20, 3)):
            for f in (None, ry): r, o = portfel(c, N, H, wl=f, dane=D); k = f'{n} | N={N}, H={H}' + (' | rynek 12 m > 0' if f else ''); KR[k] = r; w.append(w2(k, r, o))
    T = pd.DataFrame(w).round(2); print(T.to_string(index=False)); T.to_csv('../wyniki/r232_portfele.csv', index=False); pd.to_pickle(KR, f'{E}/krzywe182.pkl')
