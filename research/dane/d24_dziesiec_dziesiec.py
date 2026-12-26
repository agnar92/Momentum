"""Etap 137b: 10 wzrostowych + 10 dywidendowych stabilnych. Protokół: etap 137b."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
_s = open(os.path.join(HERE, 'd23_dywidendowa.py')).read()
exec(_s[:_s.index("def mies(s)")])
# wynik jakości Q jak w etapie 134
CE = {'sga_gp': -1, 'fcf_m': 1, 'nm': 1, 'gm': 1, 'nc_mc': 1, 'capex_ni': -1}
for c, k in CE.items(): X['p_' + c] = X.groupby('rok')[c].rank(pct=True) if k == 1 else 1 - X.groupby('rok')[c].rank(pct=True)
pc = ['p_' + c for c in CE]; X['n'] = X[pc].notna().sum(1); X['Q'] = np.where(X['n'] >= 3, (X[pc].sum(1) + 0.5 * (len(pc) - X['n'])) / len(pc), np.nan)
KAP = {(r.rok, r.t): r.kap for r in U.itertuples()}
for y in LATA:
    m0 = pd.Period(f'{y}-01', 'M'); gr = SK[y]['GR']; Qd = dict(zip(X[X.rok == y].t, X[X.rok == y].Q))
    SK[y]['GR_kap'] = sorted(gr, key=lambda t: -KAP.get((y, t), 0))[:10]; SK[y]['GR_Q'] = sorted(gr, key=lambda t: -(Qd.get(t) if pd.notna(Qd.get(t)) else 0))[:10]
    tr = {}
    for t in SK[y]['ST']:
        px = CL.loc[m0, t]; dv = DV[(DV.t == t) & (DV.data > pd.Timestamp(f'{y - 1}-01-31')) & (DV.data <= pd.Timestamp(f'{y}-01-31'))]['wartosc'].sum(); tr[t] = 100 * dv / px if pd.notna(px) and px > 0 else 0
    SK[y]['ST_stopa'] = sorted(SK[y]['ST'], key=lambda t: -tr[t])[:10]; SK[y]['ST_kap'] = sorted(SK[y]['ST'], key=lambda t: -KAP.get((y, t), 0))[:10]
    SK[y]['ST_stopa8'] = sorted([t for t in SK[y]['ST'] if tr[t] <= 8], key=lambda t: -tr[t])[:10]
S = {}; LS = {}
for k in ('GR_kap', 'GR_Q', 'ST_stopa', 'ST_kap', 'ST_stopa8'): S[k], LS[k] = sciezka(k)
mies = lambda s: s.pct_change().dropna()
def metryki(r):
    s = (1 + r).cumprod(); n = len(r); rocz = (1 + r).groupby(r.index.year).apply(lambda x: x.prod() - 1)
    return dict(rocznie=100 * (s.iloc[-1] ** (12 / n) - 1), h1=100 * ((1 + r.iloc[:84]).prod() ** (12 / 84) - 1), h2=100 * ((1 + r.iloc[84:]).prod() ** (12 / (n - 84)) - 1), obs=100 * (s / s.cummax() - 1).min(), zmienn=100 * r.std() * np.sqrt(12), najgorszy_rok=100 * rocz.iloc[:-1].min())
def fy(keys, w):
    out = []
    for y in LATA[:-1]:
        v = []
        for k, ww in zip(keys, w):
            for t in SK[y][k]:
                px = CL.loc[pd.Period(f'{y}-01', 'M'), t] if t in CL.columns else np.nan
                if pd.notna(px) and px > 0: v.append(ww / len(SK[y][k]) * DV[(DV.t == t) & (DV.data > pd.Timestamp(f'{y}-01-31')) & (DV.data <= pd.Timestamp(f'{y + 1}-01-31'))]['wartosc'].sum() / px)
        out.append(100 * sum(v))
    return np.mean(out)
rows = [{'portfel': 'SPY (S&P 500)', **metryki(mies(SPY)), 'stopa dyw.': '—'}]
nm = {'GR_kap': '10 wzrostowych (największe z 🏰)', 'GR_Q': '10 wzrostowych (najwyższe Q z 🏰)', 'ST_stopa': '10 stabilnych (najwyższa stopa)', 'ST_kap': '10 stabilnych (największe)', 'ST_stopa8': '10 stabilnych (najwyższa stopa ≤ 8 %)'}
for k in S: rows.append({'portfel': nm[k], **metryki(mies(S[k])), 'stopa dyw.': f'{fy([k], [1.0]):.1f} %'})
for g in ('GR_kap', 'GR_Q'):
    for s_ in ('ST_stopa', 'ST_kap', 'ST_stopa8'):
        r = 0.5 * mies(S[g]) + 0.5 * mies(S[s_]); rows.append({'portfel': f'20 spółek: {nm[g]} + {nm[s_]}', **metryki(r), 'stopa dyw.': f'{fy([g, s_], [0.5, 0.5]):.1f} %'})
T = pd.DataFrame(rows).round(1); print(T.to_string(), flush=True)
skl = lambda y, k: ', '.join(SK[y][k])
out = ['# Etap 137b: 10 wzrostowych + 10 dywidendowych stabilnych (po 5 % każda)', '', 'Top 500 spółek 10-K bez wykluczonych sektorów (bez banków, naftowych, energetyki, REIT-ów), styczeń 2012–2026, koszt 0,1 %, przegląd co styczeń.', '', T.to_markdown(index=False), '', '## Składy w styczniu 2026', ''] + [f'- {nm[k]}: {skl(2026, k)}' for k in nm]
open('../wyniki/r173_etap137b.md', 'w').write('\n'.join(out) + '\n'); print('KONIEC')
