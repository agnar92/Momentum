"""Etap 201: kanał regresji tygodniowy (20/50/100) i złudzenie przerysowania; wykres."""
from d177_siatka import *   # noqa: F403
if __name__ == '__main__':
    Y = pd.read_pickle(os.environ['TYG']); Q = pd.read_pickle(f'{E}/jakosciowe.pkl'); T_ = sorted({TK[t] for v in Q.values() for t in v} & set(Y)); C = pd.DataFrame({t: Y[t][~Y[t].index.duplicated()] for t in T_}).sort_index(); C = C.loc['2008':].ffill(limit=1); A = np.log(C.values); di = C.index; kol = {t: j for j, t in enumerate(C.columns)}
    MK = np.zeros(A.shape, bool)
    for a, d in enumerate(di):
        m = pd.Period(d, 'M') - 1; k = m - ((m.month - 1) % 3)
        if k in Q: MK[a, [kol[TK[t]] for t in Q[k] if TK[t] in kol]] = True
    print('jakościowe z notowaniami tygodniowymi, średnio', round(MK[MK.any(1)].sum(1).mean()), 'z', round(np.mean([len(v) for v in Q.values()])))
    def z_(W, prz=0):   # prz > 0: linia dopasowana do okna kończącego się prz tygodni później
        o = np.full(A.shape, np.nan); x = np.arange(W) - (W - 1) / 2; X2 = x @ x
        for a in range(W - 1 - prz, len(A) - prz):
            if a < 0 or a + prz - W + 1 < 0: continue
            q = A[a + prz - W + 1:a + prz + 1]; m = q.mean(0); b = x @ (q - m) / X2; e = q - m - x[:, None] * b; o[a] = e[W - 1 - prz] / np.sqrt((e ** 2).mean(0))
        return o
    F = {h: np.vstack([np.exp(A[h:] - A[:-h]) - 1, np.full((h, A.shape[1]), np.nan)]) for h in (4, 13, 26)}; T = []
    for W in (20, 50, 100):
        for prz in (0, 13 if W == 20 else 26):
            z = z_(W, prz); ok = MK & np.isfinite(z)
            for n, q in (('< −2', z < -2), ('−2…−1', (z >= -2) & (z < -1)), ('−1…0', (z >= -1) & (z < 0)), ('0…1', (z >= 0) & (z < 1)), ('1…2', (z >= 1) & (z < 2)), ('> 2', z >= 2), ('pod linią', z < 0)):
                w = dict(okno=W, linia='na bieżąco' if not prz else f'dorysowana {prz} tyg. później', poz=n, udzial=100 * (ok & q).sum() / ok.sum())
                for h, f in F.items():
                    e = np.where(ok, f, np.nan); e = e - np.nanmean(np.where(ok.any(1)[:, None], e, 0), 1)[:, None]; r = np.nanmean(np.where(q, e, np.nan)[ok.any(1)], 1); r = r[np.isfinite(r)]; w[f'{h}t'] = 100 * r.mean(); w[f't{h}'] = nw(r, max(h, 6))
                T.append(w)
    T = pd.DataFrame(T); print(T.round(2).to_string(index=False)); T.round(3).to_csv('../wyniki/r251_tygodnie.csv', index=False)
    a = T[(T.okno == 50)]; k = ['< −2', '−2…−1', '−1…0', '0…1', '1…2', '> 2']; f, ax = plt.subplots(1, 2, figsize=(13, 5.5), sharey=True)
    for x, l, t in ((ax[0], 'na bieżąco', 'Naprawdę: linia z dnia zakupu'), (ax[1], 'dorysowana 26 tyg. później', 'Złudzenie: linia taka, jaką widać na wykresie pół roku później')):
        v = a[a.linia == l].set_index('poz').loc[k, '26t']; x.bar(range(6), v, color=['tab:green' if q > 0 else 'tab:red' for q in v]); [x.text(i, q + (.3 if q >= 0 else -.9), f'{q:+.1f}'.replace('.', ','), ha='center') for i, q in enumerate(v)]; x.set_xticks(range(6), k); x.axhline(0, color='k', lw=.8); x.set_title(t); x.set_xlabel('położenie kursu w kanale (odchylenia od linii)'); x.grid(alpha=.3, axis='y')
    ax[0].set_ylabel('zysk w 26 tygodni ponad średnią spółkę jakościową, pkt %'); plt.tight_layout(); plt.savefig('../wyniki/r251_regresja.png', dpi=130)
