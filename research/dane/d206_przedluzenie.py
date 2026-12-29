"""Etap 211: czy linia regresji z 1-5 lat przedłużona o 1-5 lat trafia w przyszłą cenę."""
import multiprocessing as mp
from d194_ranking_kata import *   # noqa: F403
def zb(a):
    m, H = a; i = IDX.get_loc(m); L = pula('10mld', m); w0 = i - H + 1
    if w0 < 0 or i + H >= len(IDX): return None
    L = L[FIN[w0:i + 1][:, L].all(0)]
    if len(L) < 50: return None
    Y = CUM[w0:i + 1][:, L]; x = np.arange(H) - (H - 1) / 2; b = x @ (Y - Y.mean(0)) / (x @ x); s = np.sqrt(((Y - Y.mean(0) - np.outer(x, b)) ** 2).mean(0)); kon = Y.mean(0) + b * ((H - 1) / 2 + H); c0 = Y[-1]; c1 = CUM[i + H, L]
    return pd.DataFrame(dict(m=str(m), t=L, b=b * 12, s=s, zap=kon - c0, wyn=c1 - c0, zyje=FIN[i + H, L]))
def nwl(x, q):
    x = np.asarray(x, float); n = len(x); u = x - x.mean(); q = min(q, n - 2); return x.mean() / ((u @ u + 2 * sum((1 - k / (q + 1)) * (u[k:] @ u[:-k]) for k in range(1, q + 1))) / n / n) ** .5
def opis(D, H, baza):
    e = D.wyn - D.zap; r = D[D.b > 0]; er = r.wyn - r.zap; pr = lambda x: 100 * np.expm1(x); ic = D.groupby('m').apply(lambda g: g.b.corr(g.wyn, method='spearman'), include_groups=False); iz = D.groupby('m').apply(lambda g: g.zap.corr(g.wyn, method='spearman'), include_groups=False)
    bl = lambda p, q: 100 * np.median(np.abs(np.expm1(q.wyn - p)))
    return dict(lat=H // 12, n=len(D), mies=D.m.nunique(), zniklo=100 * (1 - D.zyje.mean()), rosnace=100 * (D.b > 0).mean(), R_na_linii=100 * (er >= 0).mean(), R_10=100 * (np.abs(np.expm1(er)) <= .1).mean(), R_20=100 * (np.abs(np.expm1(er)) <= .2).mean(), R_ponizej20=100 * (np.expm1(er) < -.2).mean(), R_powyzej20=100 * (np.expm1(er) > .2).mean(), kanal1=100 * (np.abs(er) <= r.s).mean(), kanal2=100 * (np.abs(er) <= 2 * r.s).mean(), R_zapowiedz=pr(r.zap.median()), R_wynik=pr(r.wyn.median()), R_blad=pr(er.median()), R_wzrost=100 * (r.wyn > 0).mean(), M_wzrost=100 * (D[D.b <= 0].wyn > 0).mean(), M_wynik=pr(D[D.b <= 0].wyn.median()), W_wzrost=100 * (D.wyn > 0).mean(), blad_linia=bl(D.zap, D), blad_bezzmian=bl(0, D), blad_typowa=bl(D.m.map(baza), D), ic_kat=ic.mean(), t_kat=nwl(ic.dropna(), H), ic_zap=iz.mean(), t_zap=nwl(iz.dropna(), H))
if __name__ == '__main__':
    AM = pd.period_range('2008-01', '2026-10', freq='M'); HH = (12, 24, 36, 48, 60)
    with mp.Pool() as p: R = p.map(zb, [(m, H) for H in HH for m in AM], 8)
    W = {H: pd.concat([d for d in R[j * len(AM):(j + 1) * len(AM)] if d is not None]) for j, H in enumerate(HH)}; T = []; G = []
    for H in HH:
        D = W[H]; md = D.groupby('m').wyn.median(); ms = sorted(set(D.m)); baza = {}
        for m in ms: q = [k for k in ms if pd.Period(k, 'M') + H <= pd.Period(m, 'M')]; baza[m] = md[q].median() if q else np.log(1.08) * H / 12   # tylko wyniki znane w dniu m; na początku 8 % rocznie
        A = D[D.m >= '2012-01']; pol = sorted(set(A.m)); po = pol[len(pol) // 2]
        for n, d in (('2012+', A), ('I', A[A.m < po]), ('II', A[A.m >= po]), ('2008-11', D[D.m < '2012-01'])):
            if d.m.nunique() > 5: T.append(dict(okres=n, od=min(d.m), do=max(d.m), **opis(d, H, baza)))
        g = A.assign(gr=A.groupby('m').b.transform(lambda v: pd.qcut(v.rank(method='first'), 5, labels=False)))
        for k, d in g.groupby('gr'): G.append(dict(lat=H // 12, grupa=k + 1, linia_rok=100 * np.expm1(d.b.median()), zapowiedz=100 * np.expm1(d.zap.median()), wynik=100 * np.expm1(d.wyn.median()), sredni=100 * np.expm1(d.wyn).mean(), na_linii=100 * (d.wyn >= d.zap).mean(), traf20=100 * (np.abs(np.expm1(d.wyn - d.zap)) <= .2).mean(), wzrost=100 * (d.wyn > 0).mean()))
    T = pd.DataFrame(T); G = pd.DataFrame(G); print(T.round(2).T.to_string()); print(G.round(1).to_string(index=False)); T.round(3).to_csv('../wyniki/r261_przedluzenie.csv', index=False); G.round(2).to_csv('../wyniki/r261_grupy.csv', index=False)
    for t in ('AAPL', 'MSFT', 'NVDA', 'PANW', 'AVGO', 'KO'):
        j = TK.index(t) if isinstance(TK, list) else list(TK).index(t); print(t, {H // 12: [(q.m, round(100 * np.expm1(q.zap)), round(100 * np.expm1(q.wyn))) for q in W[H][(W[H].t == j) & W[H].m.str.endswith('-10')].itertuples()][-4:] for H in (12, 36, 60)})
    f, ax = plt.subplots(1, 2, figsize=(13, 5.2)); A = T[T.okres == '2012+']; x = np.arange(5); ax[0].bar(x - .2, A.R_zapowiedz, .38, color='tab:orange', label='zapowiadała linia'); ax[0].bar(x + .2, A.R_wynik, .38, color='tab:blue', label='naprawdę'); [ax[0].text(a + d, v + 1, f'{v:.0f} %', ha='center') for d, V in ((-.2, A.R_zapowiedz), (.2, A.R_wynik)) for a, v in zip(x, V)]; ax[0].set_title('Typowy wzrost ceny, linie rosnące'); ax[0].legend(); tt = [f'{k} → {k} ' + ('rok' if k == 1 else 'lata' if k < 5 else 'lat') for k in range(1, 6)]
    b1, b2, b3 = A.R_ponizej20.values, A.R_20.values, A.R_powyzej20.values; ax[1].bar(x, b1, color='tab:red', label='ponad 20 % poniżej linii'); ax[1].bar(x, b2, bottom=b1, color='tab:green', label='trafiona (±20 %)'); ax[1].bar(x, b3, bottom=b1 + b2, color='tab:blue', label='ponad 20 % powyżej linii'); [ax[1].text(a, o + v / 2, f'{v:.0f} %', ha='center', va='center', color='white') for O, V in ((b1 * 0, b1), (b1, b2), (b1 + b2, b3)) for a, o, v in zip(x, O, V)]; ax[1].set_title('Gdzie była cena na końcu przedłużonej linii'); ax[1].set_ylim(0, 118); ax[1].legend(ncol=3, fontsize=8, loc='upper center')
    [(a.set_xticks(x), a.set_xticklabels(tt)) for a in ax]; plt.tight_layout(); plt.savefig('../wyniki/r261_przedluzenie.png', dpi=130)
