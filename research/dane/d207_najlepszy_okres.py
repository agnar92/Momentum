"""Etap 212: która długość linii i jaki horyzont przewidywały najlepiej (80 par)."""
import multiprocessing as mp
from d206_przedluzenie import *   # noqa: F403
LL, HR = (3, 6, 7, 9, 12, 18, 24, 36, 48, 60), (1, 3, 6, 12, 24, 36, 48, 60)
def jeden(a):   # miesiąc: statystyki dla każdej pary
    m, PO = a; i = IDX.get_loc(m); P = pula('10mld', m); o = []
    for W in LL:
        w0 = i - W + 1
        if w0 < 0: continue
        L = P[FIN[w0:i + 1][:, P].all(0)]
        if len(L) < 50: continue
        Y = CUM[w0:i + 1][:, L]; x = np.arange(W) - (W - 1) / 2; b = x @ (Y - Y.mean(0)) / (x @ x); k = Y.mean(0) + b * (W - 1) / 2 - Y[-1]; top = b >= np.quantile(b, .9)
        for H in HR:
            if i + H >= len(IDX): continue
            r = CUM[i + H, L] - CUM[i, L]; z = k + b * H; R = pd.Series(r).rank(); e = lambda p: 100 * np.abs(np.expm1(r - p)); u = b > 0
            o.append((str(m), W, H, pd.Series(b).rank().corr(R), np.median(e(z)), np.median(e(b * H)), np.median(e(0)), np.median(e(PO.get((str(m), H), 0))), 100 * np.mean(np.abs(np.expm1(r - z)[u]) <= .2), 100 * (np.expm1(r[top]).mean() - np.expm1(r).mean()), 100 * (np.median(np.expm1(r[top])) - np.median(np.expm1(r))), 100 * np.mean(r[u] >= z[u]), 100 * (np.mean(r[u] > 0) - np.mean(r > 0))))
    return o
if __name__ == '__main__':
    AM = pd.period_range('2008-01', '2026-10', freq='M'); med = {}
    for m in AM:
        i = IDX.get_loc(m); L = pula('10mld', m)
        for H in HR:
            if i + H < len(IDX): med[m, H] = np.median(CUM[i + H, L] - CUM[i, L])
    PO = {(str(m), H): (np.median(q) if (q := [v for (k, h), v in med.items() if h == H and k + H <= m]) else np.log(1.08) * H / 12) for m in AM for H in HR}
    with mp.Pool() as p: X = pd.DataFrame([r for o in p.map(jeden, [(m, PO) for m in AM], 8) for r in o], columns='m W H ic bl bl2 bl0 blt tr20 topsr topmed nal kier'.split())
    T = []
    for (W, H), g in X.groupby(['W', 'H']):
        a = g[g.m >= '2012-01']; n = len(a) // 2; s = g[g.m < '2012-01']; T.append(dict(linia=W, przyszlosc=H, mies=len(a), ic=a.ic.mean(), t=nwl(a.ic, H), ic_I=a.ic[:n].mean(), ic_II=a.ic[n:].mean(), ic_08=s.ic.mean(), blad=a.bl.mean(), blad_od_kursu=a.bl2.mean(), bez_zmian=a.bl0.mean(), typowa=a.blt.mean(), traf20=a.tr20.mean(), na_linii=a.nal.mean(), top10sr=a.topsr.mean(), t_top=nwl(a.topsr, H), topI=a.topsr[:n].mean(), topII=a.topsr[n:].mean(), top08=s.topsr.mean(), top10med=a.topmed.mean(), kierunek=a.kier.mean()))
    T = pd.DataFrame(T); T['wzgl_typowej'] = T.blad / T.typowa; T['wzgl_bez'] = T.blad / T.bez_zmian; T['od_kursu_wzgl'] = T.blad_od_kursu / T.typowa; T.round(3).to_csv('../wyniki/r262_najlepszy_okres.csv', index=False)
    for c, k in (('ic', 3), ('t', 1), ('ic_I', 3), ('ic_II', 3), ('ic_08', 3), ('blad', 1), ('typowa', 1), ('wzgl_typowej', 2), ('od_kursu_wzgl', 2), ('wzgl_bez', 2), ('traf20', 0), ('na_linii', 0), ('top10sr', 2), ('t_top', 1), ('topI', 2), ('topII', 2), ('top08', 2), ('top10med', 2), ('kierunek', 1)): print(c); print(T.pivot(index='linia', columns='przyszlosc', values=c).round(k).to_string())
    P_ = T.pivot(index='linia', columns='przyszlosc', values='wzgl_typowej'); f, ax = plt.subplots(1, 2, figsize=(14, 5.6)); Q = T.pivot(index='linia', columns='przyszlosc', values='ic')
    for a, D, t, cm, v0, v1, fm in ((ax[0], P_, 'Błąd linii: ile razy większy niż prognoza „jak typowa spółka”', 'Reds', 1, 3, '{:.1f}×'), (ax[1], Q, 'Czy bardziej stroma linia = większy zwrot? (0 = wcale)', 'RdYlGn', -.12, .12, '{:+.2f}')):
        a.imshow(D.values, cmap=cm, vmin=v0, vmax=v1, aspect='auto'); a.set_xticks(range(len(HR)), [f'{h} mies.' if h < 12 else f'{h // 12} ' + ('rok' if h == 12 else 'lat' if h == 60 else 'lata') for h in HR]); a.set_yticks(range(len(LL)), [f'{w} mies.' for w in LL]); a.set_xlabel('Jak daleko przedłużona'); a.set_ylabel('Z ilu miesięcy linia'); a.set_title(t, fontsize=11); [a.text(x, y, fm.format(D.values[y, x]).replace('.', ','), ha='center', va='center', fontsize=9, color='white' if fm.endswith('×') and D.values[y, x] > 2.2 else 'black') for y in range(len(LL)) for x in range(len(HR))]
    plt.tight_layout(); plt.savefig('../wyniki/r262_najlepszy_okres.png', dpi=130)
