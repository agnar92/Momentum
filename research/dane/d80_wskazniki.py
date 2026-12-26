"""Etap 163: ~150 wskaźników technicznych, miesięcznie, top 50. Protokół: etap 163."""
import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
NN = 50
O = pd.read_parquet('ohlc_top100.parquet'); O['ym'] = pd.PeriodIndex(O.ym, freq='M'); O = O.sort_values(['t', 'ym']).drop_duplicates(['t', 'ym'], keep='last')
H = O.pivot(index='ym', columns='t', values='High'); L = O.pivot(index='ym', columns='t', values='Low'); C = O.pivot(index='ym', columns='t', values='Close'); A = O.pivot(index='ym', columns='t', values='Adj Close'); Op = O.pivot(index='ym', columns='t', values='Open')
sma = lambda x, n: x.rolling(n).mean(); ema = lambda x, n: x.ewm(span=n, adjust=False, min_periods=n).mean()
wil = lambda x, n: x.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
def latch(en, ex):
    e = en.values; x = ex.values; s = np.zeros(e.shape, bool); cur = np.zeros(e.shape[1], bool)
    for i in range(e.shape[0]):
        cur = np.where(cur, ~x[i], e[i]); s[i] = cur
    return pd.DataFrame(s, index=en.index, columns=en.columns)
def rsi(n):
    d = C.diff(); u = wil(d.clip(lower=0), n); dn = wil((-d).clip(lower=0), n); return 100 - 100 / (1 + u / dn)
TR = pd.concat([(H - L), (H - C.shift()).abs(), (L - C.shift()).abs()]).groupby(level=0).max() if False else None
tr = np.maximum(H - L, np.maximum((H - C.shift()).abs(), (L - C.shift()).abs()))
atr = lambda n: wil(tr, n)
def adx(n):
    up = H.diff(); dn = -L.diff(); pdm = up.where((up > dn) & (up > 0), 0.); mdm = dn.where((dn > up) & (dn > 0), 0.)
    a = atr(n); pdi = 100 * wil(pdm, n) / a; mdi = 100 * wil(mdm, n) / a; dx = 100 * (pdi - mdi).abs() / (pdi + mdi); return wil(dx, n), pdi, mdi
def supertrend(n, m):
    a = atr(n).values; hl = ((H + L) / 2).values; c = C.values; out = np.zeros(c.shape, bool)
    for j in range(c.shape[1]):
        ub = hl[:, j] + m * a[:, j]; lb = hl[:, j] - m * a[:, j]; fu = ub.copy(); fl = lb.copy(); st = False
        for i in range(1, len(c)):
            if np.isnan(ub[i]) or np.isnan(c[i, j]) or np.isnan(fu[i - 1]): continue
            fu[i] = ub[i] if (ub[i] < fu[i - 1] or c[i - 1, j] > fu[i - 1]) else fu[i - 1]
            fl[i] = lb[i] if (lb[i] > fl[i - 1] or c[i - 1, j] < fl[i - 1]) else fl[i - 1]
            st = True if c[i, j] > fu[i - 1] else False if c[i, j] < fl[i - 1] else st; out[i, j] = st
    return pd.DataFrame(out, index=C.index, columns=C.columns)
def psar(af0, afm):
    h = H.values; l = L.values; out = np.zeros(h.shape, bool)
    for j in range(h.shape[1]):
        v = ~np.isnan(h[:, j]); idx = np.where(v)[0]
        if len(idx) < 5: continue
        hh = h[idx, j]; ll = l[idx, j]; up = True; sar = ll[0]; ep = hh[0]; af = af0; res = np.zeros(len(idx), bool)
        for i in range(1, len(idx)):
            sar = sar + af * (ep - sar)
            if up:
                sar = min(sar, ll[i - 1], ll[i - 2] if i > 1 else ll[i - 1])
                if ll[i] < sar: up = False; sar = ep; ep = ll[i]; af = af0
                elif hh[i] > ep: ep = hh[i]; af = min(af + af0, afm)
            else:
                sar = max(sar, hh[i - 1], hh[i - 2] if i > 1 else hh[i - 1])
                if hh[i] > sar: up = True; sar = ep; ep = hh[i]; af = af0
                elif ll[i] < ep: ep = ll[i]; af = min(af + af0, afm)
            res[i] = up
        out[idx, j] = res
    return pd.DataFrame(out, index=C.index, columns=C.columns)
def kama(n=10, f=2, s=30):
    c = C.values; out = np.full(c.shape, np.nan)
    for j in range(c.shape[1]):
        x = c[:, j]; v = np.where(~np.isnan(x))[0]
        if len(v) < n + 2: continue
        x = x[v]; k = np.full(len(x), np.nan); k[n] = x[n]
        for i in range(n + 1, len(x)):
            er = abs(x[i] - x[i - n]) / max(np.abs(np.diff(x[i - n:i + 1])).sum(), 1e-12); sc = (er * (2 / (f + 1) - 2 / (s + 1)) + 2 / (s + 1)) ** 2; k[i] = k[i - 1] + sc * (x[i] - k[i - 1])
        out[v, j] = k
    return pd.DataFrame(out, index=C.index, columns=C.columns)
def wma(x, n): w = np.arange(1, n + 1); return x.rolling(n).apply(lambda a: (a * w).sum() / w.sum(), raw=True)
def slope(n): t = np.arange(n); return C.rolling(n).apply(lambda a: np.polyfit(t, a, 1)[0] / a.mean(), raw=True)
S = {}; F = {}
def add(name, fam, sig): S[name] = sig.fillna(False).astype(bool); F[name] = fam
for n in (3, 4, 5, 6, 8, 10, 12, 15, 20): add(f'Cena > SMA{n}', 'SMA', C > sma(C, n)); add(f'Cena > EMA{n}', 'EMA', C > ema(C, n))
for a, b in ((3, 6), (5, 10), (6, 12), (8, 21), (9, 18), (10, 20), (12, 24), (6, 20)): add(f'SMA{a} > SMA{b}', 'SMA cross', sma(C, a) > sma(C, b)); add(f'EMA{a} > EMA{b}', 'EMA cross', ema(C, a) > ema(C, b))
for f, s, g in ((12, 26, 9), (6, 13, 5), (8, 17, 9), (5, 35, 5)):
    m = ema(C, f) - ema(C, s); sg = ema(m.fillna(0), g).where(m.notna()); add(f'MACD({f},{s},{g}) hist>0', 'MACD', m > sg); add(f'MACD({f},{s}) > 0', 'MACD zero', m > 0)
for n in (6, 9, 14, 21): r = rsi(n); add(f'RSI{n} > 50', 'RSI50', r > 50); add(f'RSI{n} > 60', 'RSI60', r > 60); add(f'RSI{n}: wejście >60, wyjście <45', 'RSI latch', latch(r > 60, r < 45)); add(f'RSI{n}: wejście >50, wyjście <40', 'RSI latch2', latch(r > 50, r < 40))
add('RSI14 < 30 (kup dołek, wyjście >50)', 'RSI dołek', latch(rsi(14) < 30, rsi(14) > 50)); add('RSI9 < 30 (kup dołek, wyjście >50)', 'RSI dołek', latch(rsi(9) < 30, rsi(9) > 50))
for n, d in ((9, 3), (14, 3), (5, 3), (21, 5)):
    k = 100 * (C - L.rolling(n).min()) / (H.rolling(n).max() - L.rolling(n).min()); dd = k.rolling(d).mean(); add(f'Stoch({n}) %K>%D', 'Stoch cross', k > dd); add(f'Stoch({n}) %K>50', 'Stoch 50', k > 50)
for n in (1, 2, 3, 4, 6, 9, 12, 18): add(f'ROC{n} > 0', 'ROC', C / C.shift(n) > 1)
add('Momentum 12−1 > 0', 'ROC 12-1', C.shift(1) / C.shift(12) > 1); add('Momentum 6−1 > 0', 'ROC 6-1', C.shift(1) / C.shift(6) > 1); add('ROC12 > 20 %', 'ROC prog', C / C.shift(12) > 1.2); add('ROC6 > 15 %', 'ROC prog', C / C.shift(6) > 1.15)
for en, ex in ((12, 6), (10, 5), (6, 3), (9, 4), (20, 10), (4, 2), (3, 3)):
    add(f'Donchian wybicie {en} / wyjście {ex}', 'Donchian', latch(C > H.rolling(en).max().shift(1), C < L.rolling(ex).min().shift(1)))
for n, k in ((10, 2), (20, 2), (12, 1.5), (6, 2)):
    mid = sma(C, n); sd = C.rolling(n).std(); add(f'Bollinger({n},{k}) cena > środek', 'Boll mid', C > mid); add(f'Bollinger({n},{k}) wybicie górnej, wyjście środek', 'Boll breakout', latch(C > mid + k * sd, C < mid)); add(f'Bollinger({n},{k}) %b > 0,5 i rośnie', 'Boll %b', ((C - (mid - k * sd)) / (2 * k * sd) > .5) & (C > C.shift()))
for n, m in ((10, 2), (20, 2), (10, 1.5), (6, 2)): mid = ema(C, n); add(f'Keltner({n},{m}) wybicie, wyjście środek', 'Keltner', latch(C > mid + m * atr(n), C < mid))
for n, m in ((10, 3), (7, 3), (5, 2), (10, 2), (14, 3), (6, 1.5)): add(f'Supertrend({n},{m})', 'Supertrend', supertrend(n, m))
for a, m in ((0.02, 0.2), (0.01, 0.1), (0.03, 0.3)): add(f'Parabolic SAR({a},{m})', 'PSAR', psar(a, m))
for n in (10, 14, 20):
    ad, pdi, mdi = adx(n); add(f'+DI > −DI ({n})', 'DI', pdi > mdi); add(f'ADX({n})>20 i +DI>−DI', 'ADX', (ad > 20) & (pdi > mdi)); add(f'ADX({n})>25 i +DI>−DI', 'ADX25', (ad > 25) & (pdi > mdi)); add(f'ADX({n}) rośnie i +DI>−DI', 'ADX rośnie', (ad > ad.shift()) & (pdi > mdi))
for n in (10, 14, 25):
    au = 100 * (n - H.rolling(n + 1).apply(lambda a: n - np.argmax(a), raw=True)) / n if False else 100 * H.rolling(n + 1).apply(lambda a: np.argmax(a), raw=True) / n; ad_ = 100 * L.rolling(n + 1).apply(lambda a: np.argmin(a), raw=True) / n
    add(f'Aroon({n}) up > down', 'Aroon', au > ad_); add(f'Aroon({n}) up > 70', 'Aroon70', au > 70)
for n in (10, 14, 20): tp = (H + L + C) / 3; cci = (tp - sma(tp, n)) / (0.015 * tp.rolling(n).apply(lambda a: np.abs(a - a.mean()).mean(), raw=True)); add(f'CCI({n}) > 0', 'CCI0', cci > 0); add(f'CCI({n}) wejście >100, wyjście <0', 'CCI latch', latch(cci > 100, cci < 0))
for n in (10, 14, 20): w = -100 * (H.rolling(n).max() - C) / (H.rolling(n).max() - L.rolling(n).min()); add(f'Williams %R({n}) > −50', 'Williams', w > -50); add(f'Williams %R({n}): wejście > −20, wyjście < −50', 'Williams latch', latch(w > -20, w < -50))
for n in (9, 12, 15): t = ema(ema(ema(np.log(C), n), n), n); tx = t.diff() * 100; add(f'TRIX({n}) > 0', 'TRIX', tx > 0)
for a, b in ((5, 34), (3, 12), (4, 20)): md = (H + L) / 2; add(f'Awesome Osc({a},{b}) > 0', 'AO', sma(md, a) - sma(md, b) > 0)
for a, b, w in ((14, 11, 10), (10, 8, 6)): roc = (C / C.shift(a) - 1) + (C / C.shift(b) - 1); cop = wma(roc, w); add(f'Coppock({a},{b},{w}) > 0 i rośnie', 'Coppock', (cop > 0) & (cop > cop.shift())); add(f'Coppock({a},{b},{w}) rośnie', 'Coppock rośnie', cop > cop.shift())
for n in (6, 12, 24): sl = slope(n); add(f'Nachylenie regresji({n}) > 0', 'Regresja', sl > 0); add(f'Nachylenie regresji({n}) > 1 %/mies.', 'Regresja prog', sl > 0.01)
for n in (10, 14): k = kama(n); add(f'KAMA({n}): cena > KAMA', 'KAMA', C > k); add(f'KAMA({n}) rośnie', 'KAMA rośnie', k > k.shift())
for n in (6, 9, 12): hm = wma(2 * wma(C, n // 2) - wma(C, n), int(np.sqrt(n))); add(f'HMA({n}) rośnie', 'HMA', hm > hm.shift()); add(f'Cena > HMA({n})', 'HMA cena', C > hm)
hac = (Op + H + L + C) / 4; hao = ((Op + C) / 2).shift(); add('Heikin-Ashi zielona', 'HA', hac > hao); add('Heikin-Ashi 2 zielone', 'HA2', (hac > hao) & (hac.shift() > hao.shift()))
for p in (0.05, 0.1, 0.2): add(f'Cena w {int(p*100)} % od maks. 12 mies.', 'Blisko maks.', C >= H.rolling(12).max() * (1 - p))
add('Nowe maksimum 12 mies. (wejście), wyjście −15 % od szczytu', 'Maks. + trailing', latch(C >= H.rolling(12).max().shift(), C < H.rolling(12).max() * 0.85)); add('Nowe maksimum 6 mies., wyjście SMA10', 'Maks. + SMA', latch(C >= H.rolling(6).max().shift(), C < sma(C, 10)))
add('Cena > SMA10 i SMA10 rośnie', 'SMA+nachylenie', (C > sma(C, 10)) & (sma(C, 10) > sma(C, 10).shift())); add('Cena > SMA12 i > SMA6 i SMA6 > SMA12', 'Trend 3', (C > sma(C, 6)) & (sma(C, 6) > sma(C, 12))); add('Cena > SMA10 i ROC6 > 0', 'SMA+ROC', (C > sma(C, 10)) & (C / C.shift(6) > 1))
add('Zamknięcie > otwarcie (świeca wzrostowa)', 'Świeca', C > Op); add('Zamknięcie w górnej połowie zakresu', 'Świeca zakres', (C - L) / (H - L) > .5); add('Wyższy dołek i wyższy szczyt', 'Struktura', (L > L.shift()) & (H > H.shift()))
for n in (10, 20): add(f'Zakres ATR: cena > SMA{n} + 0 ATR i ATR spada', 'ATR', (C > sma(C, n)) & (atr(14) < atr(14).shift()))
mid9 = lambda k: (H.rolling(k).max() + L.rolling(k).min()) / 2; ten, kij, b52 = mid9(9), mid9(26), mid9(52); sa = (ten + kij) / 2
add('Ichimoku: cena > chmura (wysunięta)', 'Ichimoku chmura', (C > sa.shift(26)) & (C > b52.shift(26))); add('Ichimoku: Tenkan > Kijun i cena > Kijun', 'Ichimoku TK', (ten > kij) & (C > kij)); add('Ichimoku san\'yaku', 'Ichimoku san', (C > sa.shift(26)) & (C > b52.shift(26)) & (ten > kij) & (C > C.shift(26)))
print('sygnałów:', len(S), 'rodzin:', len(set(F.values())))
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['r2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); U = U[U.r2 <= NN]
lista = {int(y): [t for t in g.t if t in A.columns] for y, g in U.groupby('rok')}
R = A.pct_change(fill_method=None); months = [m for m in A.index if pd.Period('2012-01', 'M') <= m <= pd.Period('2026-10', 'M')]
def run(sg, var, bh=False, cost=0.001):
    wp = pd.Series(dtype=float); out = {}
    for m in months:
        lst = lista[m.year]; s = pd.Series(1.0, index=lst) if bh else (sg.loc[m - 1, lst] & A.loc[m - 1, lst].notna()).astype(float)
        w = s / len(lst) if (bh or var == 'A') else (s / s.sum() if s.sum() > 0 else s)
        ret = float((w * R.loc[m, lst].fillna(0)).sum()); idx = wp.index.union(w.index)
        turn = float((w.reindex(idx).fillna(0) - wp.reindex(idx).fillna(0)).abs().sum()); out[m] = (ret - cost * turn, w.sum()); wp = w
    return pd.DataFrame(out, index=['r', 'exp']).T
def st(r):
    e = (1 + r).cumprod(); y = len(r) / 12; return dict(CAGR=(e.iloc[-1] ** (1 / y) - 1) * 100, DD=(e / e.cummax() - 1).min() * 100, Sh=r.mean() / r.std() * 12 ** .5)
h1 = lambda r: r[[m.year <= 2018 for m in r.index]]; h2 = lambda r: r[[m.year >= 2019 for m in r.index]]
bh = run(None, 'A', bh=True); b = {'all': st(bh.r), 'h1': st(h1(bh.r)), 'h2': st(h2(bh.r))}; print('koszyk', {k: {a: round(v, 2) for a, v in d.items()} for k, d in b.items()})
res = {}; rows = []
for k, sg in S.items():
    for v in 'AB':
        d = run(sg, v); res[(k, v)] = d; a, x1, x2 = st(d.r), st(h1(d.r)), st(h2(d.r))
        rows.append(dict(sygnal=k, rodzina=F[k], wariant=v, CAGR=a['CAGR'], DD=a['DD'], Sharpe=a['Sh'], w_rynku=d.exp.mean() * 100,
            dS1=x1['Sh'] - b['h1']['Sh'], dS2=x2['Sh'] - b['h2']['Sh'], dC1=x1['CAGR'] - b['h1']['CAGR'], dC2=x2['CAGR'] - b['h2']['CAGR'], S1=x1['Sh'], S2=x2['Sh'], C1=x1['CAGR'], C2=x2['CAGR']))
T = pd.DataFrame(rows); T['wynik'] = T[['dS1', 'dS2']].min(axis=1); T['dziala'] = (T[['dS1', 'dS2', 'dC1', 'dC2']] > 0).all(axis=1)
T.round(3).sort_values('wynik', ascending=False).to_csv('/home/user/Momentum/research/wyniki/r212_wskazniki.csv', index=False)
print('konfiguracji:', len(T), '; spełnia kryterium (CAGR i Sharpe > koszyka w obu połowach):', int(T.dziala.sum()))
print('Sharpe > koszyka w obu połowach:', int(((T.dS1 > 0) & (T.dS2 > 0)).sum()), '; CAGR > koszyka w obu połowach:', int(((T.dC1 > 0) & (T.dC2 > 0)).sum()))
top = T.sort_values('wynik', ascending=False).drop_duplicates('rodzina').head(5); pd.set_option('display.width', 250)
print(top[['sygnal', 'wariant', 'CAGR', 'DD', 'Sharpe', 'w_rynku', 'C1', 'C2', 'S1', 'S2', 'wynik', 'dziala']].round(2).to_string())
print('koszyk h1 CAGR %.1f Sh %.2f; h2 CAGR %.1f Sh %.2f' % (b['h1']['CAGR'], b['h1']['Sh'], b['h2']['CAGR'], b['h2']['Sh']))
# poza próbą: wybór wg 2012-18
sel = T.sort_values('S1', ascending=False).drop_duplicates('rodzina').head(5); print('WYBÓR wg 2012–18 (Sharpe), wynik 2019–26:'); print(sel[['sygnal', 'wariant', 'S1', 'S2', 'C1', 'C2']].round(2).to_string())
print('mediana dS2 wśród 20 najlepszych wg dS1:', round(T.sort_values('dS1', ascending=False).head(20).dS2.median(), 3), '; korelacja dS1-dS2 wszystkich:', round(T.dS1.corr(T.dS2), 2))
print('mediana konfiguracji: CAGR %.1f DD %.1f Sh %.2f (koszyk %.1f/%.1f/%.2f)' % (T.CAGR.median(), T.DD.median(), T.Sharpe.median(), b['all']['CAGR'], b['all']['DD'], b['all']['Sh']))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
sp = pd.read_csv('spy_miesieczne_2004.csv'); sp['Date'] = pd.to_datetime(sp.Date); sp = sp.set_index(sp.Date.dt.to_period('M')).SPY; spr = sp.pct_change().reindex(months).fillna(0)
fig, ax = plt.subplots(2, 1, figsize=(10, 8), sharex=True)
curves = {'Koszyk top 50 (kup i trzymaj)': bh.r, 'SPY': spr}
for _, r in top.iterrows(): curves[f"{r.sygnal} [{r.wariant}]"] = res[(r.sygnal, r.wariant)].r
for k, r in curves.items():
    e = (1 + r).cumprod(); x = e.index.to_timestamp(); kw = dict(lw=2.4, color='k') if k == 'SPY' else dict(lw=2.2, color='k', ls='--') if 'Koszyk' in k else dict(lw=1.4)
    ax[0].plot(x, e, label=k, **kw); ax[1].plot(x, (e / e.cummax() - 1) * 100, **kw)
ax[0].set_yscale('log'); ax[0].legend(fontsize=7); ax[0].set_title('Krzywa kapitału (log) — 5 najlepszych wskaźników z testu ~%d konfiguracji, top 50' % len(T)); ax[1].set_title('Obsunięcie, %'); ax[0].grid(alpha=.3); ax[1].grid(alpha=.3)
plt.tight_layout(); plt.savefig('/home/user/Momentum/research/wyniki/r212_wskazniki.png', dpi=110)
# statystyki transakcji dla top 5
for _, r in top.iterrows():
    sg = S[r.sygnal]; tr = []
    for t in sorted(set(sum(lista.values(), []))):
        on = False
        for m in months:
            if t not in lista[m.year]: on = False; continue
            s_ = bool(sg.at[m - 1, t]) if t in sg.columns else False
            if s_ and not on: on = True; p0 = m - 1
            elif not s_ and on: on = False; tr.append((A.at[m - 1, t] / A.at[p0, t] - 1, (m - 1 - p0).n))
    tr = pd.DataFrame(tr, columns=['z', 'mies']).dropna(); print(r.sygnal, 'transakcji', len(tr), 'śr. %.1f%%' % (tr.z.mean() * 100), 'wygr. %.0f%%' % ((tr.z > 0).mean() * 100), 'czas %.1f mies.' % tr.mies.mean())
