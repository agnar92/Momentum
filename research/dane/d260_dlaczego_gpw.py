"""Etap 249, opis: czym spółki z GPW różnią się od 100 największych z USA pod kątem zasad „na lata” (nic nie wybieramy)."""
import sys
from d257_tempo import *   # noqa: F403
def opis(nazwa, H, R, fin, os_, pul):
    D12 = np.full_like(H, np.nan); D12[12:] = H[12:] - H[:-12]; M12 = np.fmax.accumulate(D12, 0); O = []
    with np.errstate(all='ignore'):
        for m in pd.period_range('2010-01', '2025-11', freq='M'):
            k = H.shape[0] - len(os_) + os_.get_loc(m); i = os_.get_loc(m); b, r2, l, z, bn = cechy(H, M12, k); P = pul(m); P = P[np.isfinite(H[k, P])]; zw = 100 * (np.prod(1 + np.nan_to_num(R[i + 1:i + 13][:, P]), 0) - 1); te = nach(H, k, 24)[P] / b[P]; ok = np.isfinite(b[P]) & (b[P] > 0) & (bn[P] > 0) & (np.abs(z[P]) <= 2) & np.isfinite(te); B = (np.exp(12 * bn[P]) - 1) * r2[P]; h5 = (H[k] - H[k - 60])[P] if k >= 60 else np.full(len(P), np.nan); p5 = (H[k + 12] - H[k])[P]; g = ok & np.isfinite(zw); top = np.argsort(-np.where(g, B, -9))[:10]; st = np.isfinite(b[P])
            O.append(dict(m=m, n=len(P), stare=100 * st.mean(), spel=100 * ok.sum() / max(st.sum(), 1), r2=np.nanmedian(np.where(b[P] > 0, r2[P], 0)[st]), wzr=100 * np.nanmedian(np.exp(12 * b[P][st]) - 1), kor=pd.Series(B[g]).corr(pd.Series(zw[g]), method='spearman'), sr_sp=zw[g].mean(), sr_nie=zw[~g].mean() if (~g).any() else np.nan, top=zw[top].mean(), pula=zw.mean(), med_top=np.median(zw[top]), x2_sp=100 * (zw[g] >= 100).mean(), x2_nie=100 * (zw[~g] >= 100).mean() if (~g).any() else np.nan, mlode=zw[~st].mean() if (~st).any() else np.nan, sl=zw[st & ~ok].mean() if (st & ~ok).any() else np.nan))
    T = pd.DataFrame(O).set_index('m'); print(nazwa, T.mean().round(2).to_dict()); print('   od 2018:', T.loc['2018-01':][['kor', 'sr_sp', 'mlode', 'sl', 'top', 'pula', 'med_top']].mean().round(1).to_dict())
if __name__ == '__main__':
    if sys.argv[1] == 'gpw':
        import d259_gpw_na_lata as G
        W = G.W; H = np.log(W.values); sk = G.json_sklad(); ix = np.array([t[:-3] in sk for t in W.columns]); f = np.isfinite(H); opis('GPW dzisiejsze indeksy', H, G.RW[:len(W)], f, W.index, lambda m: np.nonzero(ix & f[W.index.get_loc(m)])[0]); opis('GPW 60 obrót', H, G.RW[:len(W)], f, W.index, lambda m: np.argsort(-np.nan_to_num(np.where(f[W.index.get_loc(m)], G.OB[W.index.get_loc(m)], 0)))[:60])
    else:
        H, d0 = historia(); u = pd.read_parquet('uniwersum178.parquet'); j_ = {t: j for j, t in enumerate(TK)}; PU = {}
        for y, g in u.groupby('rok'): g = g[g.t.isin(j_)].sort_values('kap', ascending=False); PU[y] = np.array([j_[t] for t in g.t[:100]])
        opis('USA 100', H, RW, FIN, IDX, lambda m: PU[max(m.year, min(PU))])
        opis('USA 100, historia od 2004-06', np.where(np.arange(H.shape[0])[:, None] >= d0 - 18, H, np.nan), RW, FIN, IDX, lambda m: PU[max(m.year, min(PU))])
