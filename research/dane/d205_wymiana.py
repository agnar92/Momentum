"""Etap 210: kiedy wymienić spółkę na lepszą — próg sprzedaży dla kąta z 30 tygodni."""
from d204_cem10_kat import *   # noqa: F403
def w5(a): n, N, o, kw = a; r, _, _, _, tr = kat(T1, N, o, **kw); r8 = kat(T8, N, o, **kw)[0]; return dict(n=n, CAGR=cagr(r), DD=dd(r), Sharpe=sh(r), I=cagr(r[:89]), II=cagr(r[89:]), c08=cagr(r8), dd08=dd(r8), zakupy=len(tr) / 14.83, mies=tr[:, 1].mean())
if __name__ == '__main__':
    AM = pd.period_range('2008-01', '2026-10', freq='M'); L_, km, zr = tygodnie()
    with mp.Pool(initializer=stw, initargs=(L_,)) as p, np.errstate(all='ignore'): LN = {k: v for d in p.map(katy, [(m, km[IDX.get_loc(m)]) for m in AM], 8) for k, v in d.items()}
    with mp.Pool() as p: BT = dict(zip(AM, p.starmap(beta, [(IDX.get_loc(m), np.arange(len(TK)), 60) for m in AM])))
    PU = {m: pula('10mld', m) for m in AM}; A = [(f'poza {int(K * 10)}' + ('' if ro else ', bez wyrównywania'), 10, dict(K=K, vt=.25, rowno=ro), {}) for ro in (1, 0) for K in (1, 1.5, 2, 3, 4, 5, 10)] + [('poza 30, co kwartał', 10, dict(K=3, vt=.25, fr=3), {}), ('poza 30 lub kurs < średnia 10 mies.', 10, dict(K=3, vt=.25, sma=1), {}), ('poza 30, SPY słaby → bez zakupów', 10, dict(K=3, vt=.25, rynek='stop'), {}), ('poza 30, bez celu zmienności', 10, dict(K=3), {})]
    with mp.Pool(initializer=init, initargs=(LN, PU, BT)) as p: T = pd.DataFrame(p.map(w5, A, 1))
    print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r260_wymiana.csv', index=False)
