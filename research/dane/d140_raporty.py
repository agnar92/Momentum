"""Etap 180 D i E: co dzieje się w roku wzrostu (2013–2026) oraz każdy raport wynikowy jako moment wykrycia -> raporty.pkl."""
from f180 import *   # noqa: F403
import multiprocessing as mp, sys
from d136_przed import auc
XR = np.expm1(RV) - np.expm1(RS.values)[:, None]; N = len(DNI); RE = {}
for t, g in EPST.items():
    if t in IX: ks = g.k.values; ks = ks[(ks > 1) & (ks < N)]; RE[t] = {int(k): float(XR[k, IX[t]]) for k in ks}   # reakcja = sesja, w której rynek poznał wynik
def rodz_dobre(ro, k, okno=30):
    a = [v for z in ro if z in RE for q, v in RE[z].items() if k - okno < q <= k]; return (np.mean(np.array(a) > .02), len(a)) if len(a) >= 3 else (np.nan, len(a))
def jed(t):
    i = IX[t]; out = []; g = EPST[t].reset_index(drop=True); s = 0; ko = -999
    for r in g.itertuples():
        k = int(r.k); 
        if not 1 < k < N or k - ko < 20: continue
        x = XR[k, i]; dob = r.sue > 0 and x > 0
        if k >= 260 and k + 2 < N and t in LIS.get(DNI[k].year, ()) and x == x:
            c = cechy(t, k, True); ro = rodziny(DNI[k].year).get(t, ([], 0))[0]; o = [IX[z] for z in ro]; rd, _n = rodz_dobre(ro, k - 1); q = REKT.get(t); z = q[(q.k >= k) & (q.k <= k + 1)] if q is not None else None
            ex = lambda a, b: np.expm1(NCV[b, i] - NCV[a, i]) - np.expm1(LSP[b] - LSP[a]) if b < N else np.nan
            out.append(dict(t=t, k=k, rok=DNI[k].year, m=DNI[k].to_period('M'), sue=r.sue, reakcja=x, reak2=XR[k + 1, i], seria=s, rodz_dobre=rd, cel_dzis=(z.zm > 0).sum() - (z.zm < 0).sum() if z is not None else np.nan, cel_dzis_zm=z.zm.mean() if z is not None and len(z) else np.nan, rynek200=float(SPY.iloc[k] > SMA200.iloc[k]), ex3=ex(k + 2, k + 65), ex6=ex(k + 2, k + 128), zw3=np.expm1(NCV[k + 65, i] - NCV[k + 2, i]) if k + 65 < N else np.nan, zw6=np.expm1(NCV[k + 128, i] - NCV[k + 2, i]) if k + 128 < N else np.nan, nast=np.nan, m_rd=rodz_dobre(ro, k - 6)[0], m_rodz=np.nanmedian(NCV[k - 6, o] - NCV[k - 27, o]) if o else np.nan, m_spolka=NCV[k - 6, i] - NCV[k - 27, i], m_ex_raport=ex(k - 6, k + 2), m_ex3=ex(k - 6, k + 57), **c))
        s = s + 1 if dob else 0; ko = k
    for a, b in zip(out, out[1:]): a['nast'] = float(b['sue'] > 0 and b['reakcja'] > 0) if b['k'] - a['k'] < 90 else np.nan
    return out
def wtrakcie(y):
    k = DNI.searchsorted(pd.Timestamp(y, 1, 1)) - 1; k1 = min(DNI.searchsorted(pd.Timestamp(y + 1, 1, 1)) - 1, N - 1); w = []
    for t in LIS[y]:
        if t not in IX or k <= 0 or not (CV[k, IX[t]] == CV[k, IX[t]] and CV[k1, IX[t]] == CV[k1, IX[t]]): continue
        f0, f1 = fund(t, k), fund(t, k1); e = EPST.get(t); e = e[(e.k > k) & (e.k <= k1)] if e is not None else None; q = REKT.get(t); q = q[(q.k > k) & (q.k <= k1)] if q is not None else None; o = [IX[z] for z in rodziny(y).get(t, ([], 0))[0]]; re = [v for kk, v in RE.get(t, {}).items() if k < kk <= k1]
        w.append(dict(rok=y, t=t, zw=CV[k1, IX[t]] / CV[k, IX[t]] - 1, d_tempo=f1.yy - f0.yy if f0 is not None and f1 is not None else np.nan, tempo_koniec=f1.yy if f1 is not None else np.nan, d_marza=f1.dm if f1 is not None else np.nan, sue_sr=e.sue.mean() if e is not None and len(e) else np.nan, lepsze=(e.sue > 0).mean() if e is not None and len(e) > 1 else np.nan, dobre_reakcje=np.mean(np.array(re) > .02) if len(re) > 1 else np.nan, cele_netto=(q.zm > 0).sum() - (q.zm < 0).sum() if q is not None else np.nan, rodzina=np.nanmedian(NCV[k1, o] - NCV[k, o]) if o else np.nan))
    return pd.DataFrame(w)
if __name__ == '__main__':
    rodziny(2013); [rodziny(y) for y in range(2014, 2027)]
    with mp.Pool() as p:
        Q = pd.concat(p.map(wtrakcie, range(2013, 2027), 1)); Z = pd.DataFrame([r for l in p.imap_unordered(jed, [t for t in EPST if t in IX], 16) for r in l])
    Q.to_pickle(f'{E}/wtrakcie.pkl'); Z.to_pickle(f'{E}/raporty.pkl'); F = [c for c in Q.columns if c not in ('rok', 't', 'zw')]
    A = pd.DataFrame({y: {f: auc(g[f].values.astype(float), (g.zw >= .5).values) for f in F} for y, g in Q.groupby('rok')}); print('AUC w trakcie roku'); print(A.assign(srednia=A.mean(axis=1), lat_pow_05=(A > .5).sum(axis=1)).round(2).to_string()); A.round(3).to_csv('../wyniki/r230_w_trakcie.csv')
    g = Q.assign(gr=np.select([Q.zw >= .5, Q.zw >= 0], ['≥+50%', '0..50%'], '<0')).groupby('gr')[F]; print(g.median().round(3).T.to_string()); print('raporty', len(Z), Z.groupby('rok').size().to_dict())
