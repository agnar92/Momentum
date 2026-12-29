"""Etap 217, dopisek: czy Ichimoku dokłada coś do ROIC; bez najlepszych spółek; rok po roku."""
import d213_ichimoku_dobor as Q
from d213_ichimoku_dobor import *   # noqa: F403
def pt(a):   # portfel 10 / bez limitu z listą kandydatów z CEC i wyjściem: ichi | poza30 | brak (co rok wymiana)
    n, N, wyj, bz, od, sel = a; c0 = Q.CEC; Q.CEC = SLO[sel]; w, po, out, zys = {}, {}, [], {}
    for q, m in enumerate(pd.period_range(od, O_[1], freq='M')):
        d = m - 1; i = IDX.get_loc(d); st = dict(w); r = [t for t in rank(d, n) if t not in bz]
        for t in list(w):
            if not FIN[i, t] or (wyj == 'ichi' and Q.T_[i, t] < Q.K_[i, t]) or (wyj == 'poza30' and t not in set(r[:30])): w.pop(t)
        if wyj == 'rok' and q % 12 == 0: w = {}
        nowe = [t for t in r if t not in w][:N - len(w)] if N else [t for t in r[:10] if t not in w]
        if wyj == 'rok' and q % 12: nowe = []
        for t in nowe: w[t] = 0
        w = {t: 1 / max(len(w), N or 10) for t in w}; ob = sum(abs(w.get(t, 0) - st.get(t, 0)) for t in {*w, *st}); x = RW[i + 1]; g = sum(z * x[t] for t, z in w.items()); out.append(g - .001 * ob)
        for t, z in w.items(): zys[t] = zys.get(t, 0) + z * x[t]
        w = {t: z * (1 + x[t]) / (1 + g) for t, z in w.items()}
    Q.CEC = c0; return np.array(out), sorted(zys, key=zys.get)[::-1]
def ini3(slo, *a): global SLO; SLO = slo; ini2(*a)
if __name__ == '__main__':
    AM = pd.period_range('2012-06', '2026-10', freq='M'); Lw_, km, zr = tygodnie(); C, Tn, Kj, gora, dol, ma, xr = linie(Lw_, km); FU = fund(); PU = {m: pula('10mld', m) for m in AM}; WE = ma & (Tn > Kj) & (C > gora); KP = np.ones(C.shape)
    def cz(f):
        o = {}
        for m in AM: L = f(m); g = FU[m].reindex([TK[t] for t in L]); o[m] = (L, {'ROIC': g['ROIC'].values.astype(float)})
        return o
    i_ = IDX.get_loc; SLO = {'Ichimoku': cz(lambda m: PU[m][WE[i_(m), PU[m]]]), 'cała pula': cz(lambda m: PU[m]), 'Tenkan < Kijun': cz(lambda m: PU[m][ma[i_(m), PU[m]] & (Tn[i_(m), PU[m]] < Kj[i_(m), PU[m]])])}
    s = SR.loc[O_[0]:O_[1]].values[11:]; od_ = [str(pd.Period(O_[0], 'M') + j) for j in range(12)]; n = (('ROIC', 1),); arg = (SLO, SLO['Ichimoku'], PU, {}, {}, C, Tn, Kj, gora, WE, KP, FU); KL = [(sel, wyj, N) for sel, wyj in (('Ichimoku', 'ichi'), ('Ichimoku', 'poza30'), ('Ichimoku', 'rok'), ('cała pula', 'ichi'), ('cała pula', 'poza30'), ('cała pula', 'rok')) for N in (0, 10, 20)]
    with mp.Pool(initializer=ini3, initargs=arg) as p:
        R = p.map(pt, [(n, N, wyj, (), od, sel) for sel, wyj, N in KL for od in od_], 4); T = []; B = p.map(pt, [(n, N, wyj, tuple(R[12 * j][1][:z]), od_[0], sel) for j, (sel, wyj, N) in enumerate(KL) for z in (3, 5)], 1)
    for j, k in enumerate(KL): X = [r[0][-len(s):] for r in R[12 * j:12 * j + 12]]; h = len(s) // 2; f = lambda g: float(np.median([g(x) for x in X])); T.append(dict(wejscie=k[0], wyjscie=k[1], N=k[2] or 'bez lim.', CAGR=f(cagr), DD=f(dd), Sh=f(sh), I=f(lambda x: cagr(x[:h])), II=f(lambda x: cagr(x[h:])), t_SPY=nw(np.mean(X, 0) - s), bez3=cagr(B[2 * j][0][-len(s):]), bez5=cagr(B[2 * j + 1][0][-len(s):]), top=' '.join(TK[t] for t in R[12 * j][1][:5])))
    T = pd.DataFrame(T); h = len(s) // 2; print('SPY', round(cagr(s), 1), round(dd(s)), round(sh(s), 2), round(cagr(s[:h]), 1), round(cagr(s[h:]), 1)); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r267_roic.csv', index=False)
    L, o = SLO['Ichimoku'][AM[-1]]; v = o['ROIC']; g = np.isfinite(v); print('dziś', [(TK[t], round(100 * x)) for t, x in sorted(zip(L[g], v[g]), key=lambda z: -z[1])[:15]])
