"""Etap 180: cechy spółki znane na sesję k."""
from w180 import *   # noqa: F403
NC = np.log(C); CV = C.values; NCV = NC.values; RV = R.values; VV = V.values; IX = {t: i for i, t in enumerate(T)}; BRV = BR.reindex(T).values
_b = {b: np.where(BRV == b)[0] for b in set(BRV) if b > 0}
SMA200 = SPY.rolling(200).mean(); LSP = np.log(SPY).values
LIS = {y: set(g.t.str.replace('.', '-')) for y, g in pd.read_parquet('uniwersum178.parquet').groupby('rok')}
_byy = {}
_fc = {}
def _fund5(t, k):   # stan rodziny z dokładnością do 5 sesji wstecz (szybciej, bez zaglądania w przyszłość)
    q = (t, k // 5)
    if q not in _fc: _fc[q] = fund(t, k // 5 * 5)
    return _fc[q]
def rodz_yy(l, k):
    f = [x for x in (_fund5(z, k) for z in l) if x is not None]; return (np.nanmedian([x.yy for x in f]), np.nanmedian([x.acc for x in f])) if len(f) >= 4 else (np.nan, np.nan)
def branza_yy(b, k):
    """Mediana przychodów r/r i przyspieszenia spółek z branży (znane na sesję k)."""
    q = (b, k // 21)
    if q not in _byy:
        l = [f for f in (fund(T[i], (k // 21) * 21) for i in _b.get(b, [])) if f is not None]; _byy[q] = (np.nanmedian([f.yy for f in l]), np.nanmedian([f.acc for f in l])) if len(l) >= 4 else (np.nan, np.nan)
    return _byy[q]
def cechy(t, k, wyn=False):
    i = IX[t]; b = BRV[i]; ro = rodziny(DNI[k].year).get(t, ([], np.nan));  p = NCV[max(0, k - 252):k + 1, i]; d = lambda n: NCV[k, i] - NCV[k - n, i] if k >= n else np.nan; o = [IX[z] for z in ro[0]]; f = fund(t, k, wyn)
    c = dict(zmiennosc=np.nanstd(RV[k - 251:k + 1, i]) if k > 251 else np.nan, r1=d(21), r6=d(126), r12=d(252), od_szczytu=NCV[k, i] - np.nanmax(p), od_dolka=NCV[k, i] - np.nanmin(p), scisk=np.nanstd(RV[k - 20:k, i]) / np.nanstd(RV[k - 126:k, i]) if k > 126 else np.nan, obrot=np.log(np.nanmean(VV[k - 50:k + 1, i] * CV[k - 50:k + 1, i]) + 1), wolumen_trend=np.nanmean(VV[k - 20:k, i]) / np.nanmean(VV[k - 126:k, i]) if k > 126 else np.nan)
    c['br_r6'] = np.nanmedian(NCV[k, o] - NCV[k - 126, o]) if len(o) > 3 and k >= 126 else np.nan; c['br_r1'] = np.nanmedian(NCV[k, o] - NCV[k - 21, o]) if len(o) > 3 else np.nan; c['br_yy'], c['br_acc'] = rodz_yy(ro[0], k); c['rodz_kor'] = ro[1]
    c.update(dict(yy=f.yy, acc=f.acc, marza=f.m, dmarza=f.dm, zysk_wraca=f.zysk_wraca, strata=float(f.ni < 0) if f.ni == f.ni else np.nan) if f is not None else {})
    e = EPST.get(t)
    if e is not None:
        z = e[(e.k <= k) & (e.k > k - 270)]
        if len(z): c.update(sue_ost=z.sue.iloc[-1], sue_sr=z.sue.mean(), eps_seria=(z.sue > 0).mean())
    g = REKT.get(t)
    if g is not None:
        z = g[(g.k <= k) & (g.k > k - 63)]; c.update(cele_netto=(z.zm > 0).sum() - (z.zm < 0).sum(), cele_zm=z.zm.mean(), rek_up=(z.Action == 'up').sum() - (z.Action == 'down').sum(), analitycy=len(g[(g.k <= k) & (g.k > k - 252)]))
    s = SHT.get(t)
    if s is not None:
        z = s[(s.k <= k) & (s.k > k - 30)]
        if len(z): c.update(dtc=z.dtc.iloc[-1])
    z = ZAT.get(CIK[t]); c['zarzad_kupuje'] = float(((z.k <= k) & (z.k > k - 63) & (z.usd > 20000)).any()) if z is not None else 0.
    return c
