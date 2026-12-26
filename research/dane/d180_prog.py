"""Etap 193, dopisek: reguła bazowa (beta < 2) - do którego miejsca trzymać."""
import inspect
import d179_beta_wyjscie as B
from d179_beta_wyjscie import *   # noqa: F403
if __name__ == '__main__':
    li = {m: lista6(m) for m in MM}; bb = dict(bety(m) for m in MM); src = inspect.getsource(B.reg); s = SR.loc['2012-02':'2026-11'].values; T = []
    for K in (1, 2, 3, 5):
        ns = dict(vars(B)); exec(src.replace('3 * N', f'{K} * N'), ns); ns['BB'], ns['LI'] = bb, li
        for N in (10, 20): r = ns['reg']((N, 60, 0, 0, None, 0))[0]; T.append(dict(N=N, trzymaj_do=K * N, CAGR=cagr(r), DD=dd(r), pol1=cagr(r[:89]), pol2=cagr(r[89:]), t=nw(r - s), do2023=cagr(r[:143]), bez3=bez(pd.Series(r), pd.Series(s))))
    T = pd.DataFrame(T).sort_values(['N', 'trzymaj_do']); print('SPY do 2023', round(cagr(s[:143]), 1)); print(T.round(1).to_string(index=False)); T.round(3).to_csv('../wyniki/r243_prog.csv', index=False)
