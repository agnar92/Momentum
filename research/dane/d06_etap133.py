"""Etap 133 (na odbudowanych danych): dywidenda 5 lat z rzędu + top 10 po kapitalizacji. Protokół: etap 133. Dane: ceny_m / uniwersum / dywidendy / splity (research/dane)."""
import os, json, time, urllib.request, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
rng = np.random.default_rng(133)
P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.to_datetime(P['data']).dt.to_period('M')
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['rank2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first')
DV = pd.read_parquet('dywidendy.parquet'); DV['rok'] = pd.to_datetime(DV['data']).dt.year; DV = DV[DV['wartosc'] > 0]
dyw_lata = DV.groupby('t')['rok'].apply(lambda s: set(s)).to_dict()
# SPY
K = os.environ['EODHD_API_KEY']
spy = json.loads(urllib.request.urlopen(f"https://eodhd.com/api/eod/SPY.US?period=m&from=2011-12-01&api_token={K}&fmt=json", timeout=60).read())
SPY = pd.Series({pd.Period(r['date'][:7], 'M'): r['adjusted_close'] for r in spy})
tick = sorted(U[U.rank2 <= 500]['t'].unique())
AP = P[P.t.isin(tick)].drop_duplicates(['t', 'ym']).pivot(index='ym', columns='t', values='adj').sort_index()
DO = AP.index.max(); LATA = list(range(2012, 2027))
def D5(t, y): return all(((y - n) in dyw_lata.get(t, set())) for n in range(1, 6))
SK = {}
for y in LATA:
    u = U[(U.rok == y) & (U.rank2 <= 500)].sort_values('rank2'); u = u[u.t.isin(AP.columns)]
    u = u[[pd.notna(AP.loc[pd.Period(f'{y}-01', 'M'), t]) if pd.Period(f'{y}-01', 'M') in AP.index else False for t in u.t]]
    SK[y] = {'wszystkie': list(u.t), 'top10': list(u.t[:10]), 'D5': [t for t in u.t if D5(t, y)]}
    SK[y]['top10D5'] = SK[y]['D5'][:10]; SK[y]['top20D5'] = SK[y]['D5'][:20]
print('D5 w top 500:', {y: len(SK[y]['D5']) for y in LATA}, flush=True)
KOSZT = 0.001
def portfel(klucz):
    wart = [1.0]; idx = [pd.Period('2012-01', 'M')]; pop = set(); lc = []
    for y in LATA:
        m0 = pd.Period(f'{y}-01', 'M'); tk = SK[y][klucz]; lc.append(len(tk)); konc = min(pd.Period(f'{y + 1}-01', 'M'), DO)
        nowe = set(tk); obrot = 1.0 if not pop else (len(nowe - pop) / max(1, len(nowe)) if nowe else 1.0); pop = nowe
        v = wart[-1] * (1 - KOSZT * 2 * obrot)
        per = pd.period_range(m0 + 1, konc, freq='M')
        if tk:
            seg = AP.loc[m0:konc, tk].ffill(); seg = seg / seg.iloc[0]; ser = (seg.mean(axis=1) * v).iloc[1:]
        else:
            ser = (SPY.loc[m0:konc] / SPY[m0] * v).iloc[1:]
        wart += list(ser.values); idx += list(ser.index)
        if konc >= DO: break
    return pd.Series(wart, index=idx), lc
def cagr(s, a, b=None):
    x = s.loc[a:b] if b else s.loc[a:]; return (x.iloc[-1] / x.iloc[0]) ** (12 / (len(x) - 1)) - 1
def dd(s): return float((s / s.cummax() - 1).min())
P0, P1 = pd.Period('2012-01', 'M'), pd.Period('2019-01', 'M')
def linia(n, s, lc=None): return {'portfel': n, 'rocznie 2012–26': f'{100 * cagr(s, P0):.1f} %', '2012–18': f'{100 * cagr(s, P0, P1):.1f} %', '2019–26': f'{100 * cagr(s, P1):.1f} %', 'obsunięcie': f'{100 * dd(s):.0f} %', 'śr. spółek': '—' if lc is None else f'{np.mean(lc):.1f}'}
S0 = SPY.loc[P0:DO]; S0 = S0 / S0.iloc[0]; rows = [linia('SPY (S&P 500)', S0)]
res = {}
for k, n in (('wszystkie', 'wszystkie z top 500, równe wagi'), ('top10', 'top 10 po kapitalizacji (bez filtra dywidendy)'), ('D5', 'wszystkie z dywidendą 5 lat, równe wagi'), ('top10D5', 'TOP 10 po kapitalizacji z dywidendą 5 lat (reguła użytkownika)'), ('top20D5', 'top 20 po kapitalizacji z dywidendą 5 lat')):
    s, lc = portfel(k); res[k] = s; rows.append(linia(n, s, lc)); print(rows[-1], flush=True)
# test grupowy: zwrot po h miesiącach (adj), nadwyżka mediany względem mediany top 500
def zw(t, y, h):
    m0 = pd.Period(f'{y}-01', 'M'); m1 = m0 + h
    if m1 > DO or t not in AP.columns: return np.nan
    a, b = AP.loc[m0, t], AP.loc[:m1, t].dropna()
    return b.iloc[-1] / a - 1 if pd.notna(a) and len(b) else np.nan
rowsT = []
for h in (12, 36, 60):
    d1, d2, ex = [], [], []
    for y in LATA:
        if pd.Period(f'{y}-01', 'M') + h > DO: continue
        zall = {t: zw(t, y, h) for t in SK[y]['wszystkie']}; med = np.nanmedian(list(zall.values()))
        top = [zall[t] for t in SK[y]['top10D5']]; rest = [zall[t] for t in SK[y]['D5'][10:]]; oth = [zall[t] for t in SK[y]['wszystkie'] if t not in set(SK[y]['D5'])]
        if len(top) < 5: continue
        ex.append(100 * (np.nanmedian(top) - med))
        if len(rest) >= 3: d1.append(100 * (np.nanmedian(top) - np.nanmedian(rest)))
        d2.append(100 * (np.nanmedian(top) - np.nanmedian(oth)))
    ci = lambda d: np.percentile([np.mean(rng.choice(d, len(d))) for _ in range(3000)], [2.5, 97.5]) if len(d) >= 4 else (np.nan, np.nan)
    rowsT.append({'horyzont': f'{h} mies.', 'starty': len(ex), 'top 10 D5 − reszta D5 (pp)': f'{np.mean(d1):+.1f} [{ci(d1)[0]:+.1f}; {ci(d1)[1]:+.1f}]' if d1 else '–', 'top 10 D5 − spółki bez dywidendy 5 l (pp)': f'{np.mean(d2):+.1f} [{ci(d2)[0]:+.1f}; {ci(d2)[1]:+.1f}]', 'nadwyżka mediany vs top 500 (pp)': f'{np.mean(ex):+.1f} [{ci(ex)[0]:+.1f}; {ci(ex)[1]:+.1f}]'}); print(rowsT[-1], flush=True)
skl = lambda k, y: ', '.join(SK[y][k])
out = ['# Etap 133: dywidenda 5 lat z rzędu + top 10 po kapitalizacji (dane odbudowane 2026-11-29)', '', 'Top 500 USA (spółki raportujące 10-K) wg kapitalizacji = cena × liczba akcji z SEC, bez wykluczonych sektorów (SIC); przegląd w styczniu 2012–2026, równe wagi, koszt 0,1 % obrotu; spółki wycofane liczone do ostatniego notowania.', '', '## Portfele', '', pd.DataFrame(rows).to_markdown(index=False), '',
       '## Test grupowy (starty w styczniu 2012–2026, zwrot po h mies., nadwyżka mediany)', '', pd.DataFrame(rowsT).to_markdown(index=False), '', '## Składy top 10 z dywidendą 5 lat', ''] + [f'- {y}: {skl("top10D5", y)}' for y in (2012, 2015, 2018, 2021, 2024, 2026)] + ['', '## Składy top 10 bez filtra', ''] + [f'- {y}: {skl("top10", y)}' for y in (2012, 2015, 2018, 2021, 2024, 2026)]
open('../wyniki/r158_etap133.md', 'w').write('\n'.join(out) + '\n'); print('KONIEC')
