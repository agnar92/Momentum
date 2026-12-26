"""Etap 154: Betting Against Beta (Frazzini–Pedersen 2014) na uniwersum PIT top 500. Protokół: etap 154."""
import numpy as np, pandas as pd
try:
    import statsmodels.api as sm
except Exception:
    sm = None
P = pd.read_parquet('ceny_m.parquet'); P['data'] = pd.to_datetime(P['data']); P['ym'] = P['data'].dt.to_period('M')
P = P.sort_values(['t', 'ym']).drop_duplicates(['t', 'ym'], keep='last')
A = P.pivot(index='ym', columns='t', values='adj'); A = A.where(A > 0)
R = A.pct_change(fill_method=None); R = R.where(R.abs() < 5)           # odrzucenie błędów danych (> +500 %)
spy = pd.read_csv('spy_miesieczne_2004.csv'); spy.index = pd.PeriodIndex(spy.Date, freq='M'); S = spy.SPY.pct_change().reindex(R.index)
irx = pd.read_csv('irx_miesieczne.csv'); irx.index = pd.PeriodIndex(irx.Date, freq='M'); irx = irx.Close; rf = (irx / 100 / 12).reindex(R.index).ffill().fillna(0)
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['rank2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); U = U[U.rank2 <= 500]
univ = {y: set(g.t) for y, g in U.groupby('rok')}
months = [m for m in R.index if pd.Period('2012-01', 'M') <= m <= pd.Period('2026-10', 'M')]
def betas(m):
    i = R.index.get_loc(m); y = m.year
    cand = [t for t in univ.get(y, ()) if t in R.columns]
    r36 = R.iloc[i - 35:i + 1]; r60 = R.iloc[i - 59:i + 1]; s36 = S.iloc[i - 35:i + 1]; s60 = S.iloc[i - 59:i + 1]
    out = {}
    for t in cand:
        a = r36[t]; b = r60[t]
        if a.notna().sum() < 24 or b.notna().sum() < 36: continue
        sig = a.std(); sm_ = s36[a.notna()].std()
        ok = b.notna(); rho = np.corrcoef(b[ok], s60[ok])[0, 1]
        out[t] = (0.6 * rho * sig / sm_ + 0.4, sig * np.sqrt(12))
    return pd.DataFrame(out, index=['beta', 'vol']).T
rows = []; bab = []; alld = {}
for m in months:
    i = R.index.get_loc(m)
    if i + 1 >= len(R.index): break
    nxt = R.index[i + 1]; B = betas(m)
    if len(B) < 50: continue
    B = B.replace([np.inf, -np.inf], np.nan).dropna(); rn = R.loc[nxt, B.index]; B['r'] = rn; B = B.dropna(subset=['r']);
    if len(B) < 50: continue
    for nm in ['beta', 'vol']:
        q = pd.qcut(B[nm].rank(method='first'), 5, labels=False)
        for k in range(5): rows.append((nxt, nm, k + 1, B.r[q == k].mean(), B.beta[q == k].mean()))
    rows.append((nxt, 'all', 0, B.r.mean(), B.beta.mean()))
    # 20 najniższych bet
    low = B.nsmallest(20, 'beta'); rows.append((nxt, 'low20', 0, low.r.mean(), low.beta.mean()))
    # BAB wg FP
    z = B.beta.rank(); zc = z - z.mean(); k = 2 / zc.abs().sum()
    wH = k * zc.clip(lower=0); wL = k * (-zc).clip(lower=0)
    bL = (wL * B.beta).sum(); bH = (wH * B.beta).sum()
    rL = (wL * B.r).sum(); rH = (wH * B.r).sum(); f = rf[nxt]
    bab.append((nxt, (rL - f) / bL - (rH - f) / bH, bL, bH))
D = pd.DataFrame(rows, columns=['m', 'typ', 'k', 'r', 'b']); BAB = pd.DataFrame(bab, columns=['m', 'bab', 'bL', 'bH']).set_index('m')
Sx = S - rf
def ols(y, x):
    X = sm.add_constant(x.values) if sm else None
    res = sm.OLS(y.values, X).fit(cov_type='HAC', cov_kwds={'maxlags': 6})
    return res.params[0] * 12, res.tvalues[0], res.params[1]
def cagr(r): return (1 + r).prod() ** (12 / len(r)) - 1
def blok(r, nm):
    ex = r - rf.reindex(r.index); vol = r.std() * np.sqrt(12); eq = (1 + r).cumprod()
    a, t, b = ols(ex, Sx.reindex(r.index))
    h1 = r[r.index < pd.Period('2019-01', 'M')]; h2 = r[r.index >= pd.Period('2019-01', 'M')]
    return dict(portfel=nm, CAGR=cagr(r), zm=vol, Sharpe=ex.mean() * 12 / vol, DD=(eq / eq.cummax() - 1).min(), beta=b, alfa=a, t_alfa=t, CAGR_1=cagr(h1), CAGR_2=cagr(h2))
res = []
for nm in ['beta', 'vol']:
    for k in range(1, 6):
        r = D[(D.typ == nm) & (D.k == k)].set_index('m').r; r.index = pd.PeriodIndex(r.index, freq='M')
        res.append(blok(r, f'kwintyl {nm} {k}' + (' (najniższy)' if k == 1 else ' (najwyższy)' if k == 5 else '')))
for nm in ['all', 'low20']:
    r = D[D.typ == nm].set_index('m').r; res.append(blok(r, nm))
r = Sx.reindex(res and D[D.typ == 'all'].m.unique()); sp = S.reindex(D[D.typ == 'all'].m.unique()); res.append(blok(sp, 'SPY'))
T = pd.DataFrame(res); pd.set_option('display.width', 250)
fmt = {c: '{:.1%}'.format for c in ['CAGR', 'zm', 'DD', 'CAGR_1', 'CAGR_2']}; fmt.update({'Sharpe': '{:.2f}'.format, 'beta': '{:.2f}'.format, 'alfa': '{:.1%}'.format, 't_alfa': '{:.2f}'.format})
print('## Portfele po becie / zmienności (równe wagi, rebalans miesięczny, 2012-02…2026-11)'); print(T.to_string(index=False, formatters=fmt))
bb = BAB.bab; ex = bb  # BAB jest już nadwyżkowy (samofinansujący)
a, t, b = ols(ex, Sx.reindex(bb.index)); h1 = bb[bb.index < pd.Period('2019-01', 'M')]; h2 = bb[bb.index >= pd.Period('2019-01', 'M')]
print(f'\n## BAB (FP): średnio {bb.mean()*12:.1%}/rok, zm. {bb.std()*np.sqrt(12):.1%}, Sharpe {bb.mean()*12/(bb.std()*np.sqrt(12)):.2f}, alfa vs SPY {a:.1%} (t={t:.2f}), beta {b:.2f}; 2012–18 {h1.mean()*12:.1%}, 2019–26 {h2.mean()*12:.1%}; śr. beta L {BAB.bL.mean():.2f}, H {BAB.bH.mean():.2f}; najgorszy miesiąc {bb.min():.1%}')
print('\nOstatnie 5 lat BAB:', f'{bb[-60:].mean()*12:.1%}', ' ostatnie 3:', f'{bb[-36:].mean()*12:.1%}')
mm = sorted(D[D.typ == 'all'].m.unique()); print('\nmiesiące:', len(mm), mm[0], mm[-1]); print('brakujące:', [m for m in months if R.index[R.index.get_loc(m)+1] not in mm][:30])
