"""Etap 180 C: zapłony (dzień ≥ +8 pp ponad SPY, wolumen ≥ 2,5x, pierwszy od 60 sesji) -> zaplony.pkl."""
from f180 import *   # noqa: F403
import multiprocessing as mp
VS = V.rolling(50, min_periods=30).mean().shift(1).values; XR = np.expm1(RV) - np.expm1(RS.values)[:, None]; N = len(DNI)
def jed(t):
    i = IX[t]; x = XR[:, i]; vx = VV[:, i] / VS[:, i]; ks = np.where((x >= .08) & (vx >= 2.5))[0]; out = []; ost = -999
    for k in ks:
        if k - ost <= 60: ost = k; continue
        ost = k
        if k < 260 or k + 3 >= N or t not in LIS.get(DNI[k].year, ()): continue
        wy = any(j in WYN[t] for j in (k - 1, k)); inn = any(j in INNE[t] for j in (k - 1, k)); e = EPST.get(t); wy = wy or (e is not None and any(j in (k - 1, k) for j in e.k))
        o = [IX[z] for z in rodziny(DNI[k].year).get(t, ([], 0))[0]]; br = np.nanmedian(XR[k, o]) if len(o) >= 3 else np.nan; typ = 'wyniki' if wy else 'branża' if br >= .02 else 'wiadomość' if inn else 'brak'
        c = cechy(t, k + 1, wy); e1 = NCV[k + 2, i]; ex = lambda a, b: np.expm1(NCV[b, i] - NCV[a, i]) - np.expm1(LSP[b] - LSP[a]) if b < N else np.nan
        g = REKT.get(t); z = g[(g.k >= k) & (g.k <= k + 1)] if g is not None else None; zw = lambda a, b: np.expm1(NCV[b, i] - NCV[a, i]) if b < N else np.nan
        r = dict(t=t, k=k, data=DNI[k], rok=DNI[k].year, typ=typ, skok=x[k], wol=vx[k], br_dzien=br, dzien2=x[k + 1], rynek200=float(SPY.iloc[k] > SMA200.iloc[k]), cel_dzis=(z.zm > 0).sum() - (z.zm < 0).sum() if z is not None else np.nan, cel_dzis_zm=z.zm.mean() if z is not None and len(z) else np.nan, up_dzis=(z.Action == 'up').sum() if z is not None else np.nan, przed_r6=NCV[k - 1, i] - NCV[k - 127, i], przed_szczyt=NCV[k - 1, i] - np.nanmax(NCV[k - 252:k, i]), wybicie=float(NCV[k, i] >= np.nanmax(NCV[k - 252:k, i])), zamroz=np.nanstd(RV[k + 2:k + 22, i]) if k + 22 < N else np.nan, zw6=zw(k + 2, k + 128), ex6=ex(k + 2, k + 128), ex3=ex(k + 2, k + 65), ex1=ex(k + 2, k + 23), **c)
        # podtrzymanie: pierwsze 63 sesje, wynik od 63. do 189.
        if k + 65 < N:
            seg = NCV[k:k + 64, i]; r.update(p_trzyma=float(np.nanmin(seg[1:]) >= seg[0] - .03), p_nad=float(seg[-1] > seg[0]), p_r3=seg[-1] - seg[2], p_br=np.nanmedian(NCV[k + 63, o] - NCV[k + 2, o]) if len(o) >= 3 else np.nan, p_wol=np.nanmean(VV[k + 2:k + 64, i]) / VS[k, i])
            z = g[(g.k > k + 1) & (g.k <= k + 63)] if g is not None else None; r['p_cele'] = (z.zm > 0).sum() - (z.zm < 0).sum() if z is not None else np.nan
            z = e[(e.k > k + 5) & (e.k <= k + 61)] if e is not None else None
            if z is not None and len(z): q = int(z.k.iloc[0]); r['p_sue2'] = z.sue.iloc[0]; r['p_reak2'] = x[max(q - 0, 0):q + 2].sum()
            f0, f1 = fund(t, k + 1, wy), fund(t, k + 63, True); r['p_acc'] = f1.yy - f0.yy if f0 is not None and f1 is not None and f1.end > f0.end else np.nan; r['p_ex'] = ex(k + 63, k + 189); r['p_zw'] = zw(k + 63, k + 189)
        out.append(r)
    return out
if __name__ == '__main__':
    with mp.Pool() as p: Z = pd.DataFrame([r for l in p.imap_unordered(jed, T, 16) for r in l])
    Z.to_pickle(f'{E}/zaplony.pkl'); print(len(Z), Z.groupby('rok').size().to_dict()); print(Z.typ.value_counts().to_dict(), 'zamrożone', (Z.zamroz < .007).sum())
