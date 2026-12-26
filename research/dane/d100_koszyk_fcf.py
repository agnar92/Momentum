"""Etap 173: koszyk marża FCF + mały dług + wzrost, sprzedaż po 2 słabych latach. Protokół: etap 173."""
import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['r2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); U = U[(U.r2 <= 500) & (U.rok >= 2012)]
S = pd.read_parquet('sec_pelne.parquet'); S = S[S.cik.isin(set(U.cik)) & S.form.isin(['10-K', '10-K/A', '10-KT'])]
F = pd.read_parquet('fundamenty.parquet'); F = F[F.cik.isin(set(U.cik)) & F.k.isin(['cash'])].assign(start=None)
K = pd.read_parquet('sec_capex.parquet'); F = pd.concat([F, K[K.cik.isin(set(U.cik))]])   # capex ze wszystkimi tagami (d101)
O = pd.read_parquet('sec_ocf_cont.parquet'); O = O[O.cik.isin(set(U.cik))].assign(k='ocf', tag='NetCashProvidedByUsedInOperatingActivitiesContinuingOperations')
C = ['cik', 'k', 'tag', 'start', 'end', 'val', 'filed']; S = pd.concat([S[C], F[C], O[C]])
for c in ('start', 'end', 'filed'): S[c] = pd.to_datetime(S[c], errors='coerce')
dl = (S.end - S.start).dt.days; S = S[~S.k.isin(['ni', 'ocf', 'rev']) | dl.between(340, 390)]
TAGS = dict(capex=['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquirePropertyPlantAndEquipmentAndIntangibleAssets', 'PaymentsForCapitalImprovements', 'PaymentsForProceedsFromProductiveAssets', 'PaymentsToAcquireOtherPropertyPlantAndEquipment', 'PaymentsToAcquireMachineryAndEquipment', 'PaymentsToAcquireOtherProductiveAssets'], ni=['NetIncomeLoss', 'ProfitLoss'], rev=['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'SalesRevenueNet', 'SalesRevenueGoodsNet', 'SalesRevenueServicesNet'],
            ocf=['NetCashProvidedByUsedInOperatingActivities', 'NetCashProvidedByUsedInOperatingActivitiesContinuingOperations'], dlt=['LongTermDebtNoncurrent', 'LongTermDebt', 'LongTermNotesPayable'],
            dlc=['LongTermDebtCurrent', 'DebtCurrent'], cash=['CashAndCashEquivalentsAtCarryingValue', 'CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents'])
pr = {(k, t): i for k, l in TAGS.items() for i, t in enumerate(l)}; S['pr'] = [pr.get(x, 9) for x in zip(S.k, S.tag)]
byc = {c: g.sort_values('filed') for c, g in S.groupby('cik')}
def dane(c, D):
    g = byc.get(c)
    if g is None: return None
    g = g[g.filed <= D]; V = {}
    for k, gk in g.groupby('k'):
        last = gk.drop_duplicates(['end', 'pr'], keep='last').sort_values(['end', 'pr']).drop_duplicates('end', keep='first'); V[k] = last.set_index('end').val
    if 'ni' not in V or 'rev' not in V: return None
    e = V['ni'].index[V['ni'].index <= D]
    if not len(e) or (D - e.max()).days > 480: return None
    e0 = e.max()
    def at(k, back=0):
        s = V.get(k)
        if s is None: return np.nan
        diff = np.abs((s.index - (e0 - pd.DateOffset(years=back))).days); return float(s.iloc[diff.argmin()]) if diff.min() <= 20 else np.nan
    z = lambda x: 0.0 if np.isnan(x) else x
    ni = [at('ni', i) for i in range(3)]; rv = [at('rev', i) for i in range(4)]
    fcf = at('ocf') - at('capex'); m = fcf / rv[0] if rv[0] > 0 else np.nan
    debt = z(at('dkr') if np.isfinite(at('dkr')) and not np.isfinite(at('dlc')) else at('dlc')) + z(at('dlt')); cash = at('cash'); eq = at('eq')
    low = (cash >= debt) or (eq > 0 and debt / eq <= 0.5)
    g3 = (rv[0] / rv[3]) ** (1 / 3) - 1 if rv[0] > 0 and rv[3] > 0 else np.nan
    slab = [(rv[i] < rv[i + 1]) or (ni[i] < ni[i + 1]) for i in (0, 1)]
    brak = not all(np.isfinite(x) for x in ni[:3] + rv[:3])
    return dict(m=m if 0 < abs(m) < 1.5 else np.nan, ok=bool(ni[0] > 0 and m >= 0.10 and m < 1.5 and low and g3 >= 0.05), sell=bool(brak or all(slab)))
def sektor(s):
    s = int(s) if pd.notna(s) else 0; a = s // 100
    if a == 28 and s // 10 == 283 or s // 10 == 384 or a in (80,) or s // 10 == 873: return 'zdrowie'
    if s // 10 in (357, 366, 367, 737): return 'technologia'
    if a in (20, 21, 54) or s // 10 == 284: return 'podstawowe'
    if a in (48, 27, 78): return 'komunikacja'
    if 50 <= a <= 59 or a in (23, 31, 37, 70, 79): return 'uznaniowe'
    return 'przemysł i reszta'
SEK = {(r.t): sektor(r.sic) for r in U.itertuples()}; CIK = {(r.rok, r.t): r.cik for r in U.itertuples()}; CIKT = {r.t: r.cik for r in U.sort_values('rok').itertuples()}
P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.PeriodIndex(pd.to_datetime(P.data), freq='M'); P = P.sort_values(['t', 'ym']).drop_duplicates(['t', 'ym'], keep='last')
A = P.pivot(index='ym', columns='t', values='adj'); A = A.where(A > 0); A = A.where(~(A.pct_change() > 4)); A = A.loc[A.index >= pd.Period('2011-12', 'M')]
sp = pd.read_csv('spy_miesieczne_2004.csv'); SPY = sp.set_index(pd.to_datetime(sp.Date).dt.to_period('M')).SPY.reindex(A.index)
months = [m for m in A.index if pd.Period('2012-02', 'M') <= m <= pd.Period('2026-11', 'M')]; R = A.pct_change(fill_method=None)
T = {}; DC = {}
def D_(t, y):
    c = CIK.get((y, t), CIKT.get(t)); 
    if (c, y) not in DC: DC[(c, y)] = dane(c, pd.Timestamp(y, 1, 31))
    return DC[(c, y)]
for y in range(2012, 2027):
    g = U[(U.rok == y)]; jan = pd.Period(f'{y}-01', 'M'); rows = []
    for r in g.itertuples():
        if r.t not in A.columns or pd.isna(A.at[jan, r.t]): continue
        d = D_(r.t, y); rows.append(dict(t=r.t, m=np.nan if d is None else d['m'], ok=False if d is None else d['ok']))
    T[y] = pd.DataFrame(rows)
print('pula wg lat:', {y: int(T[y].ok.sum()) for y in T}); print('spółek z marżą FCF:', {y: int(T[y].m.notna().sum()) for y in T})
def wybierz(y, have, N, lim, excl):
    pick = []; cnt = {}
    for t in have: cnt[SEK[t]] = cnt.get(SEK[t], 0) + 1
    for t in T[y][T[y].ok].sort_values('m', ascending=False).t:
        if len(have) + len(pick) >= N: break
        if t in have or t in excl or (lim and cnt.get(SEK[t], 0) >= int(N * 0.25)): continue
        pick.append(t); cnt[SEK[t]] = cnt.get(SEK[t], 0) + 1
    return pick
LOG = {}
def kosz(f):   # równe wagi całej grupy, przegląd w styczniu
    w = pd.Series(dtype=float); out = []
    for m in months:
        s = m - 1; c = 0.0
        if s.month == 1:
            names = f(s.year); new = pd.Series(1.0 / len(names), index=names); ix = w.index.union(new.index); c = 0.001 * float((new.reindex(ix).fillna(0) - w.reindex(ix).fillna(0)).abs().sum()); w = new
        r = R.loc[m, w.index].fillna(0); ret = float((w * r).sum()); out.append(ret - c); w = w * (1 + r) / (1 + ret)
    return pd.Series(out, index=months)
def portA(N, lim, excl=()):   # wybór od nowa co styczeń, koszt od faktycznej zmiany wag
    w = pd.Series(dtype=float); out = []
    for m in months:
        s = m - 1; c = 0.0
        if s.month == 1:
            pick = wybierz(s.year, [], N, lim, excl); new = pd.Series(1.0 / N, index=pick); ix = w.index.union(new.index); c = 0.001 * float((new.reindex(ix).fillna(0) - w.reindex(ix).fillna(0)).abs().sum()); w = new
        r = R.loc[m, w.index].fillna(0); ret = float((w * r).sum()); out.append(ret - c); w = w * (1 + r) / (1 + ret)
    return pd.Series(out, index=months)
def B_(N, lim, excl=()):   # zasada użytkownika: sprzedaż po 2 słabych latach (koszt 0,1 % od kupna i sprzedaży)
    w = {}; cash = 1.0; out = []
    for m in months:
        s = m - 1; p0 = cash + sum(w.values())
        if s.month == 1:
            y = s.year
            for t in list(w):
                d = D_(t, y)
                if d is None or d['sell']: cash += w.pop(t) * 0.999; LOG['sprzedaze'] = LOG.get('sprzedaze', 0) + 1
            pick = wybierz(y, list(w), N, lim, excl)
            if pick:
                amt = cash / (N - len(w)) / 1.001
                for t in pick: w[t] = amt; cash -= amt * 1.001; LOG['kupna'] = LOG.get('kupna', 0) + 1
            LOG.setdefault((N, lim), {})[y] = dict(w=dict(w), cash=cash)
        for t in list(w):
            r = R.at[m, t]
            if np.isnan(r): cash += w.pop(t) * 0.999
            else: w[t] *= 1 + r
        out.append((cash + sum(w.values())) / p0 - 1)
    return pd.Series(out, index=months)
CUR = {}
for N in (15, 20, 25):
    for lim in (True, False):
        for kind in ('B', 'A'):
            nm = f"{'B: sprzedaż po 2 słabych latach' if kind == 'B' else 'A: co rok od nowa'}, N={N}, {'limit sektora' if lim else 'bez limitu'}"
            CUR[nm] = B_(N, lim) if kind == 'B' else portA(N, lim)
MAIN = 'B: sprzedaż po 2 słabych latach, N=20, limit sektora'
CUR['główny bez NVDA'] = B_(20, True, ('NVDA',))
CUR['cała pula spełniająca wejście'] = kosz(lambda y: list(T[y][T[y].ok].t)); CUR['wszystkie 500 równe wagi'] = kosz(lambda y: list(T[y].t)); CUR['SPY'] = SPY.pct_change().reindex(months)
def stat(r):
    e = (1 + r).cumprod(); return (e.iloc[-1] ** (12 / len(r)) - 1) * 100, min(0, (e / np.maximum(e.cummax(), 1) - 1).min()) * 100, r.mean() / r.std() * 12 ** .5
rows = []
for k, r in CUR.items():
    a = stat(r); h = [stat(r[[m.year <= 2018 for m in r.index]]), stat(r[[m.year >= 2019 for m in r.index]])]; yr = (1 + r).groupby([m.year for m in r.index]).prod() - 1
    rows.append((k, a[0], a[1], a[2], h[0][0], h[1][0], h[0][2], h[1][2], yr.min() * 100, (1 + r).prod()))
X = pd.DataFrame(rows, columns=['portfel', 'CAGR', 'DD', 'Sharpe', 'CAGR_12_18', 'CAGR_19_26', 'Sh_12_18', 'Sh_19_26', 'najgorszy_rok', 'mnoznik'])
s = X.set_index('portfel').loc['SPY']; X['bije_SPY'] = (X.CAGR_12_18 > s.CAGR_12_18) & (X.CAGR_19_26 > s.CAGR_19_26) & (X.Sh_12_18 > s.Sh_12_18) & (X.Sh_19_26 > s.Sh_19_26)
pd.set_option('display.width', 250); print(X.round(2).to_string(index=False)); X.round(3).to_csv('../wyniki/r223_koszyk_fcf.csv', index=False)
pd.DataFrame(CUR).to_csv('../wyniki/r223_krzywe.csv')
last = LOG[(20, True)][2026]['w']; tot = sum(last.values()); print('portfel główny, przegląd I 2026:', {t: round(v / tot * 100, 1) for t, v in sorted(last.items(), key=lambda x: -x[1])}, 'sprzedaże/kupna (wszystkie warianty B):', LOG.get('sprzedaze'), LOG.get('kupna'))
# testy grupowe
AF = A.ffill(); rng = np.random.default_rng(1); G = {k: [] for k in ['q36', 'q60', 'p36', 'p60']}; H = {1: [], 2: [], 3: []}
for y in range(2012, 2026):
    jan = pd.Period(f'{y}-01', 'M'); g = T[y]
    for k in (1, 2, 3, 5):
        end = jan + 12 * k
        if end > months[-1]: continue
        ret = (AF.loc[end, g.t] / A.loc[jan, g.t] - 1).values; q = (g.m >= g.m.quantile(0.8)).values; ok = g.ok.values; known = g.m.notna().values
        if k in (3, 5):
            G[f'q{12 * k}'].append((np.nanmedian(ret[q]) - np.nanmedian(ret[known & ~q])) * 100); G[f'p{12 * k}'].append((np.nanmedian(ret[ok]) - np.nanmedian(ret[~ok])) * 100)
        if k in H:
            rq = ret[q]; rq = rq[np.isfinite(rq)]; H[k].append((y, np.mean([rng.choice(rq, 20, replace=False).mean() > np.nanmean(ret) for _ in range(1000)]) * 100))
print('nadwyżka mediany, pp (średnia po latach startu):', {k: (round(float(np.mean(v)), 1), f'{sum(x > 0 for x in v)}/{len(v)} lat >0') for k, v in G.items()})
for k, v in H.items(): print(f'koszyk 20 z górnej 1/5 marży FCF bije średnią po {k} l.: wszystkie starty {np.mean([x for _, x in v]):.0f} %, starty 2021+ {np.mean([x for y, x in v if y >= 2021]):.0f} %')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(2, 1, figsize=(11, 8.5), sharex=True, gridspec_kw=dict(height_ratios=[2, 1]))
for k, lab, kw in [(MAIN, 'Koszyk 20 (Twoje zasady)', dict(color='tab:green', lw=2.4)), ('główny bez NVDA', 'To samo bez NVIDII', dict(color='tab:green', ls='--', lw=1.2)), ('A: co rok od nowa, N=20, limit sektora', 'Koszyk 20, co rok od nowa', dict(color='tab:orange', lw=1.2)), ('cała pula spełniająca wejście', 'Cała pula spełniająca wejście', dict(color='tab:blue', lw=1.4)), ('SPY', 'SPY', dict(color='gray', lw=2.2))]:
    r = CUR[k]; e = pd.concat([pd.Series([1.0]), (1 + r).cumprod().reset_index(drop=True)]); x = pd.PeriodIndex([months[0] - 1] + months).to_timestamp(how='end'); ax[0].plot(x, e.values, label=f'{lab}: {stat(r)[0]:.1f} % rocznie', **kw); ax[1].plot(x, (e / e.cummax() - 1).values * 100, **kw)
ax[0].set_yscale('log'); ax[0].set_yticks([1, 2, 3, 5, 8, 12, 16]); ax[0].get_yaxis().set_major_formatter(matplotlib.ticker.FormatStrFormatter('%g×')); ax[0].minorticks_off(); ax[0].legend(fontsize=9)
ax[0].set_title('Marża FCF ≥ 10 %, mały dług, przychody ≥ 5 % rocznie (II 2012 – XI 2026)'); ax[1].set_title('Obsunięcie od szczytu, %'); [a.grid(alpha=.3) for a in ax]; plt.tight_layout(); plt.savefig('../wyniki/r223_koszyk_fcf.png', dpi=130)
