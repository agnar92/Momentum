"""Etap 137: część stabilna (podnoszące dywidendę 5 lat z rzędu) + część wzrostowa (🏰). Protokół: etap 137."""
import os, json, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.to_datetime(P['data']).dt.to_period('M')
U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & (U.wyk == 'OK')].copy(); U['rank2'] = U.groupby('rok')['kap'].rank(ascending=False, method='first'); U = U[U.rank2 <= 500]
DV = pd.read_parquet('dywidendy.parquet'); DV['data'] = pd.to_datetime(DV['data']); DV = DV[DV.wartosc > 0]
SP = pd.read_parquet('splity.parquet'); SP['data'] = pd.to_datetime(SP['data']); SPg = {t: g for t, g in SP.groupby('t')}
def wspolczynnik(t, d):
    g = SPg.get(t); return 1.0 if g is None else float(g[g.data > d]['mnoznik'].prod())
DV['adj'] = [w / wspolczynnik(t, d) for t, d, w in zip(DV.t, DV.data, DV.wartosc)]; DV['rok'] = DV.data.dt.year
DPS = DV.groupby(['t', 'rok'])['adj'].sum().to_dict(); DPSn = DV.groupby(['t', 'rok'])['wartosc'].sum().to_dict()
def rosnie(t, y, n=5):
    v = [DPS.get((t, y - k), 0.0) for k in range(1, n + 2)]   # y-1 ... y-n-1
    return v[-1] > 0 and all(v[i] >= v[i + 1] * 1.005 for i in range(n))
AP = P[P.t.isin(set(U.t))].drop_duplicates(['t', 'ym']).pivot(index='ym', columns='t', values='adj').sort_index(); CL = P[P.t.isin(set(U.t))].drop_duplicates(['t', 'ym']).pivot(index='ym', columns='t', values='close').sort_index(); DO = AP.index.max()
LATA = list(range(2012, 2027)); SK = {}
for y in LATA:
    u = U[U.rok == y].sort_values('rank2'); m0 = pd.Period(f'{y}-01', 'M'); u = u[u.t.isin(AP.columns)]; u = u[[pd.notna(AP.loc[m0, t]) for t in u.t]]
    st = [t for t in u.t if rosnie(t, y)]
    yld = {t: sum(w for (tt, d, w) in [] ) for t in st}
    trail = {}
    for t in st:
        px = CL.loc[m0, t] if t in CL.columns else np.nan; dv = DV[(DV.t == t) & (DV.data > pd.Timestamp(f'{y - 1}-01-31')) & (DV.data <= pd.Timestamp(f'{y}-01-31'))]['wartosc'].sum(); trail[t] = dv / px if pd.notna(px) and px > 0 else 0
    st20 = sorted(st, key=lambda t: -trail[t])[:20]
    SK[y] = {'ST': st, 'ST20': st20}
print('liczba spółek ST w kolejnych latach:', {y: len(SK[y]['ST']) for y in LATA}, flush=True)
# część wzrostowa: znacznik 🏰 z cechy.parquet
X = pd.read_parquet('cechy.parquet'); X['bf'] = (X.nm > 0.20) & (X.ltd_ni <= 4) & (X.sga_gp < 0.30)
for y in LATA:
    tk = [t for t in X[(X.rok == y) & X.bf].t if t in AP.columns and pd.notna(AP.loc[pd.Period(f'{y}-01', 'M'), t])]; SK[y]['GR'] = tk
print('liczba spółek 🏰:', {y: len(SK[y]['GR']) for y in LATA}, flush=True)
def sciezka(klucz):
    wart = [1.0]; pop = set(); ls = []
    for y in LATA:
        m0 = pd.Period(f'{y}-01', 'M'); tk = SK[y][klucz]; konc = min(pd.Period(f'{y + 1}-01', 'M'), DO); ls.append(len(tk))
        nowe = set(tk); obrot = 1.0 if not pop else (len(nowe - pop) / max(1, len(nowe)) if nowe else 1.0); pop = nowe; v = wart[-1] * (1 - 0.001 * 2 * obrot)
        if tk: seg = AP.loc[m0:konc, tk].ffill(); ser = (seg / seg.iloc[0]).mean(axis=1) * v
        else: ser = pd.Series(v, index=pd.period_range(m0, konc, freq='M'))
        wart += list(ser.iloc[1:].values)
        if konc >= DO: break
    return pd.Series(wart, index=pd.period_range('2012-01', periods=len(wart), freq='M')), ls
_c = pd.read_csv('spy_miesieczne.csv', index_col=0); SPY = pd.Series(_c.iloc[:, 0].values, index=[pd.Period(x, 'M') for x in _c.index]); SPY = SPY.loc[pd.Period('2012-01', 'M'):DO]; SPY = SPY / SPY.iloc[0]
S = {}; LS = {}
for k in ('GR', 'ST', 'ST20'): S[k], LS[k] = sciezka(k)
def mies(s): return s.pct_change().dropna()
def metryki(r):
    s = (1 + r).cumprod(); n = len(r); P1 = 84
    rocz = (1 + r).groupby(r.index.year).apply(lambda x: x.prod() - 1)
    return dict(rocznie=100 * (s.iloc[-1] ** (12 / n) - 1), h1=100 * ((1 + r.iloc[:P1]).prod() ** (12 / P1) - 1), h2=100 * ((1 + r.iloc[P1:]).prod() ** (12 / (n - P1)) - 1), obs=100 * (s / s.cummax() - 1).min(), zmienn=100 * r.std() * np.sqrt(12), najgorszy_rok=100 * rocz.iloc[:-1].min())
rows = []
rS = mies(SPY); rows.append({'portfel': 'SPY (S&P 500)', **metryki(rS), 'śr. spółek': '—'})
for k, nm in (('GR', 'część wzrostowa 🏰'), ('ST', 'część stabilna: dywidenda rośnie 5 lat (wszystkie)'), ('ST20', 'część stabilna: 20 o najwyższej stopie')):
    rows.append({'portfel': nm, **metryki(mies(S[k])), 'śr. spółek': f'{np.mean(LS[k]):.0f}'})
for kst, nst in (('ST', 'wszystkie'), ('ST20', 'top 20 stopy')):
    for w in (0.7, 0.5, 0.3):
        r = w * mies(S['GR']) + (1 - w) * mies(S[kst]); rows.append({'portfel': f'mieszanka {int(100 * w)} % wzrostowa / {int(100 * (1 - w))} % stabilna ({nst})', **metryki(r), 'śr. spółek': '—'})
T = pd.DataFrame(rows).round(1); print(T.to_string(), flush=True)
# stopa dywidendy z kolejnych 12 mies. i stopa na koszt kosza z I 2012
def fwd_yield(k):
    w = []
    for y in LATA[:-1]:
        v = []
        for t in SK[y][k]:
            px = CL.loc[pd.Period(f'{y}-01', 'M'), t] if t in CL.columns else np.nan
            if pd.notna(px) and px > 0: v.append(DV[(DV.t == t) & (DV.data > pd.Timestamp(f'{y}-01-31')) & (DV.data <= pd.Timestamp(f'{y + 1}-01-31'))]['wartosc'].sum() / px)
        w.append(100 * np.mean(v) if v else np.nan)
    return w
Y = pd.DataFrame({k: fwd_yield(k) for k in ('GR', 'ST', 'ST20')}, index=LATA[:-1]).round(2); print('stopa dywidendy z kolejnych 12 mies. (%):'); print(Y.T.to_string(), flush=True)
kosz = SK[2012]['ST']; yoc = {}
for y in range(2012, 2026):
    v = []
    for t in kosz:
        p0 = CL.loc[pd.Period('2012-01', 'M'), t] / wspolczynnik(t, pd.Timestamp('2012-01-31')) if t in CL.columns and pd.notna(CL.loc[pd.Period('2012-01', 'M'), t]) else np.nan
        if pd.notna(p0) and p0 > 0: v.append(DPS.get((t, y), 0.0) / p0)
    yoc[y] = 100 * np.mean(v) if v else np.nan
print('stopa na koszt kosza z I 2012 (spółki ST, n =', len(kosz), ') w kolejnych latach (%):', {y: round(v, 1) for y, v in yoc.items()}, flush=True)
skl = lambda y, k: ', '.join(SK[y][k][:25])
out = ['# Etap 137: część stabilna (dywidenda rośnie 5 lat z rzędu) + część wzrostowa', '', 'Top 500 spółek 10-K bez wykluczonych sektorów (bez banków, naftowych, energetyki, REIT-ów), styczeń 2012–2026, ceny skorygowane (zwrot całkowity), równe wagi w częściach, koszt 0,1 %.', '', '## Wyniki', '', T.to_markdown(index=False), '',
       '## Stopa dywidendy z kolejnych 12 mies. (%)', '', Y.T.to_markdown(), '', f'## Stopa na koszt kosza z I 2012 (spółki części stabilnej, n = {len(kosz)})', '', str({y: round(v, 1) for y, v in yoc.items()}), '', '## Składy części stabilnej', ''] + [f'- {y} ({len(SK[y]["ST"])}): {skl(y, "ST")}' for y in (2012, 2016, 2020, 2024, 2026)]
open('../wyniki/r172_etap137.md', 'w').write('\n'.join(out) + '\n'); print('KONIEC')
