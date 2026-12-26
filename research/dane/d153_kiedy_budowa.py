"""Etap 182 C i D: kiedy momentum działa oraz budowa portfela (liczba spółek, czas trzymania, wagi)."""
from d150_od_zera import *   # noqa: F403
P = pd.read_pickle(f'{E}/panel182.pkl')[['m', 't', 'mom_sr', 'mom12_1', 'f6']]; pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40); MR = pd.period_range('2008-02', '2026-11', freq='M'); PI = {m: g for m, g in P.groupby('m')}; VOLx = R.rolling(12, min_periods=8).std().values; RZ = np.nan_to_num(Rx); sr = SR.reindex(MR).values
def portfel(kol, N, H, waga='równo', wl=None, dane=None, koszt=.001):
    """Co miesiąc nowa transza 1/H z N najlepszych, trzymana H miesięcy bez stopów; wl[m] = False -> transza w gotówce."""
    D_ = dane or PI; tr = {}; r = np.zeros(len(MR)); pop = np.zeros(len(TK)); ob = []
    for q, m in enumerate(MR):
        i = IDX.get_loc(m); d = m - 1; g = D_.get(d); w = np.zeros(len(TK))
        if g is not None and (wl is None or wl.get(d, True)):
            t = g.t.values[np.argsort(-g[kol].fillna(-9).values, kind='stable')[:N]]; v = np.ones(len(t)) if waga == 'równo' else 1 / np.clip(np.nan_to_num(VOLx[i - 1, t], nan=.1), .03, 1) if waga == 'odwr. zmienność' else np.array([KAP.get((d.year, TK[z]), 1e9) for z in t]); w[t] = v / v.sum()
        tr[q] = w / H; [tr.pop(z) for z in list(tr) if z <= q - H]
        if q < H - 1: s = sum(x.sum() for x in tr.values()); W_ = sum(tr.values()) * (1 / max(len(tr) / H, 1e-9)) if s else sum(tr.values())
        else: W_ = sum(tr.values())
        o = np.abs(W_ - pop).sum(); ob.append(o); r[q] = W_ @ RZ[i] - koszt * o; pop = W_ * (1 + RZ[i]); tr = {z: x * (1 + RZ[i]) for z, x in tr.items()}; sk = 1 + W_ @ RZ[i] if q >= H - 1 else 1; tr = {z: x / sk for z, x in tr.items()}
    return r, np.mean(ob) * 6
def st(r): e = np.cumprod(1 + r); return 100 * (e[-1] ** (12 / len(r)) - 1), 100 * (e / np.maximum(np.maximum.accumulate(e), 1) - 1).min(), r.mean() / r.std() * 12 ** .5
def okna(r, s, n): a, b = np.cumsum(np.log1p(r)), np.cumsum(np.log1p(s)); a, b = np.r_[0, a], np.r_[0, b]; return 100 * np.mean((a[n:] - a[:-n]) > (b[n:] - b[:-n]))
Z1 = MR < pd.Period('2017-02', 'M')
def w_(n, r, ob=0): a, d, h = st(r); a1, d1, h1 = st(r[Z1]); a2, d2, h2 = st(r[~Z1]); return dict(portfel=n, CAGR=a, DD=d, Sharpe=h, CAGR1=a1, Sh1=h1, CAGR2=a2, DD2=d2, Sh2=h2, okna12_1=okna(r[Z1], sr[Z1], 12), okna12_2=okna(r[~Z1], sr[~Z1], 12), okna36_2=okna(r[~Z1], sr[~Z1], 36), obrot=ob)
if __name__ == '__main__':
    w = [w_('SPY', sr)]
    for N in (5, 10, 20, 30, 50, 100):
        for H in (1, 3, 6, 12): r, o = portfel('mom_sr', N, H); w.append(w_(f'N={N} trzymanie {H}', r, o))
    for N in (10, 30):
        for v in ('odwr. zmienność', 'kapitalizacja'): r, o = portfel('mom_sr', N, 6, v); w.append(w_(f'N={N} trzymanie 6, {v}', r, o))
    T = pd.DataFrame(w).round(2); print('D: BUDOWA (okres 1 = 2008–2016, 2 = 2017–2026)'); print(T.to_string(index=False)); T.to_csv('../wyniki/r232_budowa.csv', index=False)
    mm = pd.DataFrame({m: dict(ex=g.f6[g.mom_sr >= g.mom_sr.quantile(.9)].mean() - g.f6.mean(), exs=g.f6[g.mom_sr >= g.mom_sr.quantile(.9)].mean() - (np.exp(lsp[IDX.get_loc(m) + 6] - lsp[IDX.get_loc(m)]) - 1)) for m, g in PI.items() if g.f6.notna().any()}).T; r10, _ = portfel('mom_sr', 100, 1); ew = np.array([PI[m - 1].t.values.size and np.nanmean(RZ[IDX.get_loc(m), PI[m - 1].t.values]) for m in MR]); fa = pd.Series(r10 - ew, MR); s = pd.Series(sr, MR); S_ = np.log(SP)
    X = pd.DataFrame({'SPY 12 mies. > 0': S_.diff(12) > 0, 'SPY 24 mies. > 0': S_.diff(24) > 0, 'SPY > średnia 12': SP > SP.rolling(12).mean(), 'zmienność SPY 12 mies. poniżej mediany': SR.rolling(12).std() < SR.rolling(12).std().expanding(24).median(), 'zmienność SPY 3 mies. poniżej mediany': SR.rolling(3).std() < SR.rolling(3).std().expanding(24).median()}); X = X.reindex(mm.index); X['momentum zarabiało 6 mies.'] = (fa.rolling(6).sum() > 0).reindex(mm.index); X['momentum zarabiało 12 mies.'] = (fa.rolling(12).sum() > 0).reindex(mm.index); X['momentum zarabiało 24 mies.'] = (fa.rolling(24).sum() > 0).reindex(mm.index); X['duży rozrzut spółek'] = pd.Series({m: np.nanstd(Rx[IDX.get_loc(m), g.t.values]) for m, g in PI.items()}).pipe(lambda z: z > z.expanding(24).median()).reindex(mm.index)
    print('\nC: KIEDY DZIAŁA (górne 10 %, następne 6 mies., pp ponad średnią spółkę)'); o = []
    for c in X: a = X[c].astype(bool); z = mm.index < pd.Period('2017-01', 'M'); o.append(dict(warunek=c, czas=100 * a.mean(), tak_1=100 * mm.ex[a & z].mean(), nie_1=100 * mm.ex[~a & z].mean(), tak_2=100 * mm.ex[a & ~z].mean(), nie_2=100 * mm.ex[~a & ~z].mean(), spy_tak_2=100 * mm.exs[a & ~z].mean(), spy_nie_2=100 * mm.exs[~a & ~z].mean()))
    print(pd.DataFrame(o).round(1).to_string(index=False)); pd.DataFrame(o).round(2).to_csv('../wyniki/r232_kiedy.csv', index=False); print('momentum − średnia spółka wg roku (pp):', {y: round(100 * v, 1) for y, v in fa.groupby(fa.index.year).sum().items()})
    w = [];
    for c in X: r, ob = portfel('mom_sr', 20, 6, wl=X[c].astype(bool).to_dict()); w.append(w_('N=20/6, tylko gdy ' + c, r, ob))
    print(pd.DataFrame(w).round(2).to_string(index=False))
