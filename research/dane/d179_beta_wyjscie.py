"""Etap 193: zysk wg bety przy wejściu; zmiana bety jako sygnał wyjścia."""
import multiprocessing as mp
from d177_siatka import *   # noqa: F403
MR_ = pd.period_range('2012-02', '2026-11', freq='M'); MM = [m - 1 for m in MR_]; BB = {}
def bety(m): i = IDX.get_loc(m); A = np.arange(len(TK)); return m, {o: beta(i, A, o) for o in OK_}
def lista6(m): c = cechy(m); u = c['kap'] & (c['r6'] > -9); return c['L'][u][np.argsort(-c['r6'][u], kind='stable')]
def ust(b, l): global BB, LI; BB, LI = b, l
def zysk(m, L, h): i = IDX.get_loc(m); return np.expm1(CUM[i + h, L] - CUM[i, L]) if i + h < len(IDX) else np.full(len(L), np.nan)
def reg(a):
    """a = (N, okno bety, próg, znak, ziarno, częstość); znak -1 sprzedaj przy spadku, +1 przy wzroście, 0 bez reguły; ziarno -> losowe wyjścia o danej częstości."""
    N, o, pr, zn, zi, cz = a; rng = np.random.default_rng(zi) if zi is not None else None; w = {}; blok = {}; r = np.empty(len(MR_)); wyj = tr = 0
    for q, m in enumerate(MR_):
        d = m - 1; L = LI[d]; L = L[BB[d][60][L] < 2]; top = set(L[:3 * N]); W0 = sum(w.values()); got = 1 - W0 if q else 1.; ob = 0
        for t in list(w):
            sig = False
            if t in top:
                tr += 1
                if rng is not None: sig = rng.random() < cz
                elif zn and (d - 3) in BB: z = BB[d][o][t] - BB[d - 3][o][t]; sig = np.isfinite(z) and z * zn >= pr
                wyj += sig
            if t not in top or sig:
                x = w.pop(t); got += x; ob += x
                if sig: blok[t] = q
        for t in L:
            if len(w) >= N: break
            if t in w or q - blok.get(t, -99) < 3: continue
            k = got / (N - len(w)); w[t] = k; got -= k; ob += k
        x_ = RW[IDX.get_loc(m)]; g = sum(y * x_[t] for t, y in w.items()); r[q] = g - .001 * ob; w = {t: y * (1 + x_[t]) / (1 + g) for t, y in w.items()}
    return r, wyj / max(tr, 1)
if __name__ == '__main__':
    ALLM = pd.period_range('2011-06', '2026-10', freq='M')
    with mp.Pool() as p: bb = dict(p.map(bety, ALLM, 4)); li = dict(zip(MM, p.map(lista6, MM, 4)))
    ust(bb, li); P = []
    for m in MM:
        L = li[m][:20]; b = bb[m]; i = IDX.get_loc(m); d = pd.DataFrame(dict(m=m, t=L, poz=np.arange(len(L)), b=b[60][L], **{f'd{o}_{k}': b[o][L] - (bb[m - k][o][L] if m - k in bb else np.nan) for o in OK_ for k in (3, 6)}))
        for h in (1, 3, 6, 12): d[f'f{h}'] = zysk(m, L, h); d[f's{h}'] = np.prod(1 + sr_[i + 1:i + h + 1]) - 1 if i + h < len(IDX) else np.nan
        P.append(d)
    P = pd.concat(P, ignore_index=True); P['kosz'] = pd.cut(P.b, [-9, .5, 1, 1.5, 2, 3, 99], labels=['< 0,5', '0,5–1', '1–1,5', '1,5–2', '2–3', '> 3'], right=False).astype(object).where(P.b.notna(), 'brak bety'); pol = P.m < pd.Period('2019-07', 'M')
    for N in (20, 10):
        T = []
        for k in ['< 0,5', '0,5–1', '1–1,5', '1,5–2', '2–3', '> 3', 'brak bety', 'razem']:
            g = P[(P.poz < N) & ((P.kosz == k) | (k == 'razem'))]; w = dict(beta=k, n=len(g), spolek=g.t.nunique())
            for h in (1, 3, 6, 12): x = g.dropna(subset=[f'f{h}', f's{h}']); w |= {f'śr{h}': 100 * x[f'f{h}'].mean(), f'med{h}': 100 * x[f'f{h}'].median(), f'nadSPY{h}': 100 * (x[f'f{h}'] - x[f's{h}']).mean()}
            x = g.dropna(subset=['f6', 'f12']); w |= dict(plus6=100 * (x.f6 > 0).mean(), bije6=100 * (x.f6 > x.s6).mean(), duzy12=100 * (x.f12 >= .5).mean(), strata12=100 * (x.f12 <= -.3).mean(), pol1_6=100 * (x.f6 - x.s6)[pol.reindex(x.index)].mean(), pol2_6=100 * (x.f6 - x.s6)[~pol.reindex(x.index)].mean()); s_ = (g.f6 - g.s6).groupby(g.m).mean().dropna(); w['t6'] = nw(s_.values); T.append(w)
        T = pd.DataFrame(T); print(f'\nA. BETA PRZY WEJŚCIU, {N} najmocniejszych'); print(T.round(1).to_string(index=False)); T.round(2).to_csv(f'../wyniki/r243_beta_wejscie_{N}.csv', index=False)
    T = []
    for o in OK_:
        for k in (3, 6):
            c = f'd{o}_{k}'; x = P.dropna(subset=[c]).copy(); x['g'] = np.ceil(x.groupby('m')[c].rank(pct=True) * 3).clip(1, 3)
            w = dict(beta=f'{o // 12} l', zmiana=f'{k} mies.', sr_spadek=x[x.g == 1][c].mean(), sr_wzrost=x[x.g == 3][c].mean())
            for h in (1, 3, 6): z = x[f'f{h}'] - x.groupby('m')[f'f{h}'].transform('mean'); w |= {f'spada{h}': 100 * z[x.g == 1].mean(), f'stoi{h}': 100 * z[x.g == 2].mean(), f'rośnie{h}': 100 * z[x.g == 3].mean()}; q = (z[x.g == 3].groupby(x.m).mean() - z[x.g == 1].groupby(x.m).mean()).dropna(); w[f't{h}'] = nw(q.values, 6); w[f'I/II{h}'] = f'{100 * q[q.index < pd.Period("2019-07", "M")].mean():.1f}/{100 * q[q.index >= pd.Period("2019-07", "M")].mean():.1f}'
            T.append(w)
    T = pd.DataFrame(T); print('\nB. ZMIANA BETY (pp ponad średnią listy; t i I/II = rośnie minus spada)'); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r243_zmiana_bety.csv', index=False)
    RE = [(0, 0, 0)] + [(o, pr, z) for o, ps in ((60, (.1, .2)), (12, (.3,))) for pr in ps for z in (-1, 1)]; A = [(N, o, pr, z, None, 0) for N in (10, 20) for o, pr, z in RE]
    with mp.Pool(initializer=ust, initargs=(bb, li)) as p:
        R = p.map(reg, A, 1); AL = [(a[0], 0, 0, 0, zi, r[1]) for a, r in zip(A, R) if a[3] for zi in range(100)]; RL = p.map(reg, AL, 10)
    s = SR.loc['2012-02':'2026-11'].values; T = []; j = 0; H = 89
    for a, (r, cz) in zip(A, R):
        w = dict(N=a[0], regula='bez wyjścia po becie' if not a[3] else f'beta {a[1] // 12} l {"spadła" if a[3] < 0 else "wzrosła"} ≥ {a[2]}', wyjscia_mies=100 * cz, CAGR=cagr(r), DD=dd(r), Sharpe=r.mean() / r.std() * 12 ** .5, pol1=cagr(r[:H]), pol2=cagr(r[H:]))
        if a[3]: l = RL[j:j + 100]; j += 100; w |= dict(los_CAGR=np.median([cagr(x[0]) for x in l]), centyl=100 * np.mean([cagr(x[0]) < w['CAGR'] for x in l]), centyl_DD=100 * np.mean([dd(x[0]) < w['DD'] for x in l]))
        T.append(w)
    T = pd.DataFrame(T); print('\nC. WYJŚCIE PO BECIE; SPY', round(cagr(s), 1), round(dd(s)), 'połowy', round(cagr(s[:H]), 1), round(cagr(s[H:]), 1)); print(T.round(1).to_string(index=False)); T.round(3).to_csv('../wyniki/r243_wyjscie.csv', index=False)
    W = pd.read_csv('../wyniki/r243_beta_wejscie_20.csv').iloc[:6]; f, ax = plt.subplots(1, 2, figsize=(13, 5.5)); x = np.arange(6); ax[0].bar(x - .2, W['śr6'], .4, color='tab:blue', label='średnio'); ax[0].bar(x + .2, W['med6'], .4, color='tab:orange', label='typowa spółka (mediana)'); sp = float(100 * P.s6.mean()); ax[0].axhline(sp, color='k', ls='--', lw=1, label=f'S&P 500: {sp:.1f} %'.replace('.', ',')); ax[0].set_title('Zysk w 6 miesięcy po wejściu, % (20 najmocniejszych)'); ax[1].bar(x - .2, W.duzy12, .4, color='tab:green', label='wzrost o ≥ 50 %'); ax[1].bar(x + .2, W.strata12, .4, color='tab:red', label='strata ≥ 30 %'); ax[1].set_title('Jak często w 12 miesięcy, % przypadków')
    for a, cs in ((ax[0], (('śr6', -.2), ('med6', .2))), (ax[1], (('duzy12', -.2), ('strata12', .2)))): a.set_xticks(x, W.beta); a.set_xlabel('beta z 5 lat w dniu wejścia'); a.legend(fontsize=9); a.grid(alpha=.3, axis='y'); [a.text(i + d, W[c][i] + .3, f'{W[c][i]:.0f}', ha='center', fontsize=9) for c, d in cs for i in range(6)]
    plt.tight_layout(); plt.savefig('../wyniki/r243_beta.png', dpi=130)
