"""Etap 209: kąt linii z 30 tygodni + beta < 2 wobec CEM10 z tej samej puli (>= 10 mld USD)."""
from d203_tygodnie import *   # noqa: F403
import d203_tygodnie as T3
T3.WT = [29, 30, 31]
def kat(okr, N, o, koszt=.001, op=0, bez_=(), W=30):
    ns = dict(vars(Z)); src = SRC.replace('.001 * ob', f'{koszt} * ob').replace('LN[d, W, 6]; L = PU[d]', f'LN[d - {op}, W, 6]; L = PU[d - {op}]; L = L[~np.isin(L, BEZ)]').replace('g = e * sum(a_ * x[t] for t, a_ in w.items());', 'g = e * sum(a_ * x[t] for t, a_ in w.items()); [WK.__setitem__(t, WK.get(t, 0) + e * a_ * x[t]) for t, a_ in w.items()]; EK.append(e * sum(w.values())); SKL.append(set(w));'); ns |= dict(BEZ=np.array(list(bez_), int), WK={}, EK=[], SKL=[]); exec(src, ns); r, tr = ns['bw']((*okr, W, N, o, 1)); return r, sorted(ns['WK'], key=ns['WK'].get)[::-1], ns['EK'], ns['SKL'], tr
def cem(okr, N, o, koszt=.001, op=0, bez_=(), prog=.3, pula_=None):   # o: beta (limit przy zakupie), vt; dawne reguły z d98
    P = pula_ or Z.PU; w = {}; po = {}; cash = 1.; out = []; WK = {}; EK = []; SKL = []; tr = []; bz = set(bez_)
    for m in pd.period_range(*okr, freq='M'):
        d = m - 1; i = IDX.get_loc(d); j = i - op; ob = 0.; tot = cash + sum(w.values())
        for t in list(w):
            if not (FIN[i, t] and GW[i, t] > 0 and (not FIN[j, t] or GW[j, t] > SM10[j, t])): x = w.pop(t); cash += x; ob += x; c, i0 = po.pop(t); tr.append((GW[i, t] / c - 1, i - i0))
        if len(w) < N and lsp[j] > np.log(np.exp(lsp[j - 11:j + 1]).mean()):
            L = [t for t in P[d - op] if t not in w and t not in bz and FIN[i, t] and FIN[j - 6, t] and GW[j, t] > SM10[j, t]]; mo = {t: np.exp(CUM[j, t] - CUM[j - 6, t]) - 1 for t in L}; L = [t for t in L if mo[t] > prog and ('beta' not in o or np.nan_to_num(Z.BT[d - op][t], nan=9) < o['beta'])]; L.sort(key=lambda t: -mo[t])
            for t in L[:N - len(w)]:
                x = min(tot / N, cash)
                if x <= 1e-9: break
                cash -= x; w[t] = x; ob += x; po[t] = (GW[i, t], i)
        e = min(1., o['vt'] / max(np.mean([RW[i - 5:i + 1, t] for t in w], 0).std() * 12 ** .5, .01)) if 'vt' in o and w else 1.
        x = RW[i + 1]; g0 = sum(a_ * x[t] for t, a_ in w.items()) / tot; g = e * g0 - koszt * ob / tot; out.append(g); EK.append(e * sum(w.values()) / tot); SKL.append(set(w))
        for t, a_ in w.items(): WK[t] = WK.get(t, 0) + e * a_ / tot * x[t]
        w = {t: a_ * (1 + x[t]) for t, a_ in w.items()}; tot2 = cash + sum(w.values()); w = {t: a_ / tot2 for t, a_ in w.items()}; cash /= tot2
    return np.array(out), sorted(WK, key=WK.get)[::-1], EK, SKL, np.array(tr)
def wiersz(a):
    n, f, N, o, kw = a; F = dict(kat=kat, cem=cem)[f]; r, top, ek, skl, tr = F(T1, N, o, **kw); r8 = F(T8, N, o, **{k: v for k, v in kw.items() if k != 'pula_'})[0] if 'pula_' not in kw else np.zeros(48); s = SR.loc[T1[0]:T1[1]].values; kr = {W: cagr(F(T1, N, o, bez_=top[:W], **kw)[0]) for W in (3, 5)}
    return dict(n=n, N=N, CAGR=cagr(r), DD=dd(r), Sharpe=sh(r), I=cagr(r[:89]), II=cagr(r[89:]), bez3=kr[3], bez5=kr[5], k03=cagr(F(T1, N, o, koszt=.003, **kw)[0]), pozno=cagr(F(('2012-04', T1[1]), N, o, op=1, **kw)[0]), c08=cagr(r8), dd08=dd(r8), t_SPY=nw(r - s), okna36=okna(pd.Series(r), pd.Series(s), 36), w_akcjach=100 * np.mean(ek), spolek=np.mean([len(q) for q in skl]), zakupy_rok=len(tr) / 14.83, mies=tr[:, 1].mean(), plus=100 * (tr[:, 0] > 0).mean(), top=' '.join(TK[t] for t in top[:5])), r, skl
if __name__ == '__main__':
    AM = pd.period_range('2008-01', '2026-10', freq='M'); L_, km, zr = tygodnie(); s = SR.loc[T1[0]:T1[1]].values
    with mp.Pool(initializer=stw, initargs=(L_,)) as p, np.errstate(all='ignore'): LN = {k: v for d in p.map(katy, [(m, km[IDX.get_loc(m)]) for m in AM], 8) for k, v in d.items()}
    with mp.Pool() as p: BT = dict(zip(AM, p.starmap(beta, [(IDX.get_loc(m), np.arange(len(TK)), 60) for m in AM])))
    PU = {m: pula('10mld', m) for m in AM}; U = pd.read_parquet('uniwersum174.parquet'); U['r2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); ix = {t: j for j, t in enumerate(TK)}; LL = {y: np.array([ix[t] for t in g.nsmallest(100, 'r2').t if t in ix]) for y, g in U.groupby('rok')}; P1 = {m: LL.get((m + 1).year if (m + 1).year in LL else max(LL), np.array([], int)) for m in AM}
    A = [(n, f, N, o, kw) for n, f, o, kw in (('30 tyg., beta < 2, zm. 25 %', 'kat', dict(K=3, vt=.25), {}), ('30 tyg., beta < 2', 'kat', dict(K=3), {}), ('CEM10', 'cem', {}, {}), ('CEM10 + beta < 2', 'cem', dict(beta=2), {}), ('CEM10 + zm. 25 %', 'cem', dict(vt=.25), {}), ('CEM10 + beta < 2 + zm. 25 %', 'cem', dict(beta=2, vt=.25), {}), ('CEM10 dawna pula (100 największych)', 'cem', {}, dict(pula_=P1))) for N in (5, 10, 20)]
    with mp.Pool(initializer=init, initargs=(LN, PU, BT)) as p: O = p.map(wiersz, A, 1)
    T = pd.DataFrame([o[0] for o in O]); print('SPY', cagr(s), dd(s), sh(s)); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r259_cem10.csv', index=False); KR = {(a[0], a[2]): (o[1], o[2]) for a, o in zip(A, O)}; mk = pd.period_range(*T1, freq='M'); y = np.array([m.year for m in mk])
    for a in ('30 tyg., beta < 2, zm. 25 %', '30 tyg., beta < 2'):
        for b in ('CEM10', 'CEM10 + zm. 25 %', 'CEM10 + beta < 2'):
            for N in (5, 10, 20): q = KR[a, N][0] - KR[b, N][0]; print(a, '−', b, N, f'{q.mean() * 1200:.1f} pp/rok, t {nw(q):.2f}, I {q[:89].mean() * 1200:.1f} II {q[89:].mean() * 1200:.1f}, korelacja {np.corrcoef(KR[a, N][0], KR[b, N][0])[0, 1]:.2f}, wspólne {np.mean([len(u & v) for u, v in zip(KR[a, N][1], KR[b, N][1])]):.1f}')
    W3 = {'kąt': KR['30 tyg., beta < 2, zm. 25 %', 10][0], 'CEM10': KR['CEM10', 10][0], 'SPY': s}; print(pd.DataFrame({k: {v: round(100 * (np.prod(1 + r[y == v]) - 1)) for v in np.unique(y)} for k, r in W3.items()}).T.to_string()); mx = (W3['kąt'] + W3['CEM10']) / 2; print('pół na pół', cagr(mx), dd(mx), sh(mx))
    x = pd.PeriodIndex([mk[0] - 1, *mk]).to_timestamp(how='end'); f, ax = plt.subplots(2, 1, figsize=(11, 9), sharex=True, height_ratios=[5, 2])
    for l, r, c in (('S&P 500', s, 'gray'), ('CEM10', W3['CEM10'], 'tab:orange'), ('Kąt linii z 30 tygodni, beta < 2', W3['kąt'], 'tab:blue')): v = np.r_[1, np.cumprod(1 + r)]; ax[0].plot(x, v, color=c, lw=2.2, label=l + f': {cagr(r):.1f} % rocznie, spadek {dd(r):.0f} %'.replace('.', ',')); ax[1].plot(x, (v / np.maximum.accumulate(v) - 1) * 100, color=c, lw=1.4)
    ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 8, 12, 20, 40, 60])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×')); ax[0].legend(fontsize=10); ax[0].set_title('Ta sama pula: spółki od 10 mld USD, 10 spółek'); ax[1].set_title('Spadek od szczytu, %'); [q.grid(alpha=.3) for q in ax]; plt.tight_layout(); plt.savefig('../wyniki/r259_cem10.png', dpi=130)
