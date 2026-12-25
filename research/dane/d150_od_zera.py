"""Etap 182 A: panel surowych cech bez założeń i mapa zjawiska momentum -> panel182.pkl. Protokół: etap 182."""
from d144_momentum_cechy import *   # noqa: F403
RM = R; LR = np.log1p(R); MS = pd.period_range('2008-01', '2026-10', freq='M'); KO = {t: i for i, t in enumerate(TK)}; Gx = G.values; Lx = np.log(Gx); Rx = R.values; OBx = (DV / DV.rolling(12, min_periods=8).mean().shift(1)).values; SP = SPY.reindex(IDX); lsp = np.log(SP).values; CUM = np.log1p(R.fillna(0)).cumsum().values; MAJ = {y: np.array([KO[t] for t in l if t in KO]) for y, l in LIS.items()}
def ranga(v): return pd.DataFrame(v).rank(axis=0, pct=True).values   # wiersze = spółki, kolumny = cechy
def przod(i, L, h): return np.expm1(CUM[i + h, L] - CUM[i, L]) if i + h < len(IDX) else np.full(len(L), np.nan)
def zwrot(i, L, j, s=0): return Lx[i - s, L] - Lx[i - j - s, L] if i - j - s >= 0 else np.full(len(L), np.nan)
if __name__ == '__main__':
    w, mapa = [], []
    for m in MS:
        i = IDX.get_loc(m); L = MAJ[m.year]; L = L[np.isfinite(Gx[i, L]) & np.isfinite(Lx[i - 12, L])]; F = {h: przod(i, L, h) for h in (1, 3, 6, 12)}; sf = {h: np.exp(lsp[i + h] - lsp[i]) - 1 if i + h < len(IDX) else np.nan for h in F}
        X = np.column_stack([Rx[i - k, L] for k in range(24)] + [OBx[i - k, L] for k in range(12)] + [np.nanstd(Rx[i - 11:i + 1, L], axis=0)]).astype(float); X = ranga(X); sr = SR.values
        st_ = [np.exp(lsp[i] - lsp[i - k]) - 1 for k in (1, 3, 6, 12)] + [np.std(sr[i - 11:i + 1]), np.nanstd(Rx[i, L]), np.nanmean(Gx[i, L] > np.nanmean(Gx[i - 9:i + 1, L], 0))]
        d = pd.DataFrame(X, columns=[f'zw{k + 1}' for k in range(24)] + [f'ob{k + 1}' for k in range(12)] + ['zm']).astype('float32'); d[['spy1', 'spy3', 'spy6', 'spy12', 'spy_zm', 'rozrzut', 'szerokosc']] = np.float32(st_); d['m'] = m; d['t'] = L
        for h in F: d[f'f{h}'] = F[h]; d[f's{h}'] = sf[h]; d[f'q{h}'] = pd.Series(F[h]).rank(pct=True).values
        rk = pd.DataFrame({j: zwrot(i, L, j) for j in (3, 6, 9, 12)}).rank(pct=True); d['mom_sr'] = rk.mean(axis=1).values; d['mom12_1'] = zwrot(i, L, 11, 1); d['mom6'] = zwrot(i, L, 6); w.append(d)
        for j in [*range(1, 13), 15, 18, 24]:
            for s in (0, 1):
                z = zwrot(i, L, j, s); p = pd.Series(z).rank(pct=True).values
                for g in (.2, .1, .05, .02, .01):
                    u = p > 1 - g
                    for h in F:
                        if np.isfinite(F[h]).all() and u.sum() >= 3: q = d[f'q{h}'].values[u]; f = F[h][u]; mapa.append((m, j, s, g, h, (q > .8).mean(), (q <= .2).mean(), (f > sf[h]).mean(), f.mean() - F[h].mean(), f.mean() - sf[h]))
    P = pd.concat(w, ignore_index=True); P.to_pickle(f'{E}/panel182.pkl'); M = pd.DataFrame(mapa, columns=['m', 'okno', 'pomin', 'gora', 'h', 'top', 'dol', 'bije', 'ex', 'exs']); M.to_pickle(f'{E}/mapa182.pkl'); M['okr'] = np.where(M.m < pd.Period('2017-01', 'M'), 'wybór', 'test'); A_ = M.groupby(['okno', 'pomin', 'gora', 'h', 'okr'])[['top', 'dol', 'bije', 'ex', 'exs']].mean().unstack('okr') * 100
    print('panel', P.shape, 'baza bije SPY 6m:', round(100 * (P.f6 > P.s6)[P.f6.notna()].mean(), 1)); pd.set_option('display.width', 220)
    for g in (.1, .02): print(f'\nGÓRNE {g:.0%}, trzymanie 6 mies.: szansa na zwycięskiego konia (wybór | test), dolne 20 %, zwrot ponad średnią spółkę'); print(A_.xs((g, 6), level=('gora', 'h'))[[('top', 'wybór'), ('top', 'test'), ('dol', 'wybór'), ('dol', 'test'), ('ex', 'wybór'), ('ex', 'test'), ('bije', 'wybór'), ('bije', 'test')]].round(1).unstack('pomin').iloc[:, :12].to_string())
    print('\n10 najlepszych punktów mapy w okresie wyboru (6 mies., ex) i ich test:'); b = A_.xs(6, level='h').sort_values(('ex', 'wybór'), ascending=False).head(10); print(b.round(1).to_string()); c = A_.xs(6, level='h'); print('korelacja mapy wybór–test: szansa top %.2f, zwrot %.2f' % (c[('top', 'wybór')].corr(c[('top', 'test')]), c[('ex', 'wybór')].corr(c[('ex', 'test')]))); A_.round(2).to_csv('../wyniki/r232_mapa.csv')
