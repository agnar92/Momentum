"""Etap 148 (uzupełnienie): A + Ohlson (B6 < 10 %). Uruchom: python3 d43_a_ohlson.py"""
import os
src = open('d41_etap148.py').read().split("out = []\nVI = ")[0]
exec(src)
VI = panel[panel.kind == 'VI']; dates = sorted(VI.D.unique())
G = grupy(VI); c, b = warunki(VI)
GA6 = grupy(VI, a6=False)
Gs = {'A': G['A'], 'A + Ohlson': G['A'] & b['B6'], 'A bez A6 + Ohlson': GA6['A'] & b['B6'], 'Ohlson sam': b['B6'] & G['baza'], 'B': G['B'], 'baza': G['baza']}
M = {}
rows = []
for g, mk in Gs.items():
    for h in HS:
        d = metr(VI, mk, h, dates); M[(g, h)] = d
        m, lo, hi = boot(d.exc); p1, p2 = polowy(d.exc.values)
        rows.append([g, h, len(d), f'{d.n.mean():.0f}', fm(m), f'[{fm(lo)}; {fm(hi)}]', fm(d.med.mean()), fm(d.beat.mean(), 0), fm(d.loss.mean(), 0), fm(d.dbl.mean(), 0) if h == 60 else '–', fm(d.p10.mean()), potw(lo, hi, p1, p2)])
T = pd.DataFrame(rows, columns=['grupa', 'h', 'n dat', 'n śr.', 'nadwyżka pp', 'CI', 'mediana pp', '% pokonało', '% strata', '% podwojenie', 'p10 %', 'potw. vs SPY'])
def rz(g1, g2, h):
    a, b2 = M[(g1, h)], M[(g2, h)]; j = a.index.intersection(b2.index); d = a.exc[j] - b2.exc[j]
    m, lo, hi = boot(d); p1, p2 = polowy(d.values); return [f'{g1} − {g2}', h, fm(m), f'[{fm(lo)}; {fm(hi)}]', potw(lo, hi, p1, p2)]
R = pd.DataFrame([rz(a, bb, h) for a, bb in [('A + Ohlson', 'A'), ('A + Ohlson', 'baza'), ('A + Ohlson', 'B')] for h in HS], columns=['różnica', 'h', 'pp', 'CI', 'potw.'])
# bez 2019+
rows3 = []
for g in ['A', 'A + Ohlson']:
    for h in HS:
        d = M[(g, h)]; x = d[pd.to_datetime(d.index).year <= 2018]
        m, lo, hi = boot(x.exc); rows3.append([g, h, len(x), f'{fm(m)} [{fm(lo)}; {fm(hi)}]'])
T3 = pd.DataFrame(rows3, columns=['grupa', 'h', 'n dat', 'bez 2019–2026: nadwyżka [CI]'])
# portfel
def stat2(r):
    w = np.cumprod(1 + r); yrs = len(r) / 12; sd = r.std(ddof=1) * 12 ** .5
    return [fm(w[-1] ** (1 / yrs) - 1), fm(sd), fm((w / np.maximum.accumulate(np.r_[1, w])[1:] - 1).min(), 0), f'{r.mean() * 12 / sd:.2f}']
def sciezka2(mask):
    vals = []
    for D in dates:
        sub = VI[mask & (VI.D == D)]; m0 = pd.Period(pd.Timestamp(D), 'M') + 1; i0 = pos[m0]
        if i0 + 12 >= len(idx): break
        ps = []
        for t, bk in zip(sub.t, sub.bank):
            j = tick.get(t)
            if j is None: continue
            cc = pd.Series(arr[i0:i0 + 13, j])
            if not np.isfinite(cc.iloc[0]): continue
            cc = cc.ffill() / cc.iloc[0]
            if bk: cc.iloc[-1] = 0.0
            ps.append(cc.values)
        v = np.nanmean(ps, 0) if ps else np.ones(13); r = v[1:] / v[:-1] - 1; r = r.copy()
        if ps: r[0] -= 0.004
        vals.extend(r)
    return np.array(vals)
P4 = [[g] + stat2(sciezka2(Gs[g])) for g in ['A', 'A + Ohlson', 'B', 'baza']]
Tp = pd.DataFrame(P4, columns=['portfel', 'CAGR %', 'std %', 'max DD %', 'Sharpe'])
md = ('## 11. A + Ohlson (B6 < 10 %)\n\n' + T.to_markdown(index=False) + '\n\n' + R.to_markdown(index=False) + '\n\n' + T3.to_markdown(index=False) + '\n\nPortfele (coroczny rebalans, 0,4 %/rok):\n\n' + Tp.to_markdown(index=False) + '\n')
open('../wyniki/r186_etap148.md', 'a').write('\n' + md); print(md)
