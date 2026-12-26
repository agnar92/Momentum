"""Etap 133: dywidenda 5 lat + top 10 po kapitalizacji. Protokół: etap 133."""
import os, pickle
HERE = os.path.dirname(os.path.abspath(__file__))
_s113 = open(os.path.join(HERE, 'r138_etap113.py')).read()
exec(_s113[:_s113.index("print('z DCF")])
_a = _s113.index("def portfel_k"); exec(_s113[_a:_s113.index("return s, liczba, sklady", _a) + len("return s, liczba, sklady")])
exec(_s113[_s113.index("POL = {"):_s113.index("D10 = ")])
rng = np.random.default_rng(133)
f_ = np.isfinite
if 'CAP' not in dir(): CAP = pickle.load(open('/home/user/ndx/szer/cap.pkl', 'rb'))
STARTY = [pd.Period(f'{y}-01', 'M') for y in range(2012, 2024)]
D5 = np.zeros((NT, NS), bool); D0 = np.zeros((NT, NS), bool); YLD = np.full((NT, NS), np.nan)
for j in range(NS):
    k = kod[j]
    if k not in ROK: continue
    R_ = ROK[k]
    for m in STARTY:
        i = im_[m]
        if not UNI[i, j]: continue
        t = m.to_timestamp(how='end')
        fa = [z for z in R_['fc'] if z[3] <= t]
        if not fa: continue
        e0 = fa[-1][0]
        dv = [przy_rok(R_['dyw'], e0 - n * Y, t) if R_.get('dyw') else None for n in range(5)]
        if all(v is not None and v > 0 for v in dv): D5[i, j] = True
        if dv[0] is None or dv[0] <= 0: D0[i, j] = True
        cp = CAP[k].get(m) if k in CAP.columns else None
        if cp and cp > 0: YLD[i, j] = (dv[0] or 0) / cp

KAPM = np.full((NT, NS), np.nan)
for j in range(NS):
    k = kod[j]
    if k not in CAP.columns: continue
    for m in WSZ:
        v = CAP[k].get(m)
        if v and f_(v) and v > 0: KAPM[im_[m], j] = v
WS = np.isin(np.arange(NT), [im_[m] for m in WSZ])[:, None] & UNI
D5k = D5 & WS & f_(KAPM); ALLk = WS & f_(KAPM)
print('D5 w styczniu:', {m.year: int((D5 & WS)[im_[m]].sum()) for m in WSZ}, flush=True)
print('z kapitalizacją:', {m.year: int(D5k[im_[m]].sum()) for m in WSZ}, flush=True)
def cagr(s, a, b=None):
    x = s.loc[a:b] if b else s.loc[a:]
    return (x.iloc[-1] / x.iloc[0]) ** (12 / (len(x) - 1)) - 1
def dd(s, a=None):
    x = s.loc[a:] if a else s; return float((x / x.cummax() - 1).min())
P0 = pd.Period('2012-01', 'M'); P1 = pd.Period('2019-01', 'M')
def linia(nazwa, s, lc=None):
    return {'portfel': nazwa, 'rocznie 2012–26': f'{100 * cagr(s, P0):.1f} %', '2012–18': f'{100 * cagr(s, P0, P1):.1f} %', '2019–26': f'{100 * cagr(s, P1):.1f} %', 'obsunięcie': f'{100 * dd(s):.0f} %', 'śr. spółek': '—' if lc is None else f'{np.mean(lc):.1f}'}
S0 = SPY.loc[P0:DO]; S0 = S0 / S0.iloc[0]
rowsP = [linia('SPY (S&P 500)', S0)]
sU, lU, _ = portfel_k(ALLk, np.where(ALLk, 0.0, np.nan), None); rowsP.append(linia('wszystkie z top 500, równe wagi', sU, lU))
sA, lA, skA = portfel_k(ALLk, np.where(ALLk, KAPM, np.nan), 10); rowsP.append(linia('top 10 po kapitalizacji (bez filtra dywidendy)', sA, lA))
sD, lD, _ = portfel_k(D5k, np.where(D5k, 0.0, np.nan), None); rowsP.append(linia('wszystkie z dywidendą 5 lat, równe wagi', sD, lD))
sB, lB, skB = portfel_k(D5k, np.where(D5k, KAPM, np.nan), 10); rowsP.append(linia('TOP 10 po kapitalizacji z dywidendą 5 lat (reguła użytkownika)', sB, lB))
sC, lC, _ = portfel_k(D5k, np.where(D5k, KAPM, np.nan), 20); rowsP.append(linia('top 20 po kapitalizacji z dywidendą 5 lat', sC, lC))
for r in rowsP: print(r, flush=True)
# test grupowy: nadwyżka mediany top 10 D5 po kapitalizacji vs reszta
def test_grupa(h):
    a, b, c = [], [], []
    for m in [m for m in STARTY if m <= KON[h]]:
        i = im_[m]; ok = D5k[i] & f_(EX[h][i])
        if ok.sum() < 12: continue
        idx = np.flatnonzero(ok); top = idx[np.argsort(-KAPM[i, idx])][:10]; rest = np.setdiff1d(idx, top)
        oth = np.flatnonzero(ALLk[i] & f_(EX[h][i]) & ~D5[i])
        a.append(np.median(EX[h][i, top])); b.append(np.median(EX[h][i, rest])); c.append(np.median(EX[h][i, oth]) if len(oth) else np.nan)
    d1 = 100 * (np.array(a) - np.array(b)); d2 = 100 * (np.array(a) - np.array(c))
    ci = lambda d: np.percentile([np.nanmean(rng.choice(d[np.isfinite(d)], len(d[np.isfinite(d)]))) for _ in range(3000)], [2.5, 97.5])
    return len(a), np.nanmean(d1), ci(d1), np.nanmean(d2), ci(d2), 100 * np.mean(np.array(a)), 100 * np.mean(np.array(c))
rowsT = []
for h in (12, 36, 60):
    n, d1, c1, d2, c2, ma, mc = test_grupa(h); rowsT.append({'horyzont': f'{h} mies.', 'starty': n, 'top 10 D5 − reszta D5 (pp)': f'{d1:+.1f} [{c1[0]:+.1f}; {c1[1]:+.1f}]', 'top 10 D5 − spółki bez dywidendy 5 l (pp)': f'{d2:+.1f} [{c2[0]:+.1f}; {c2[1]:+.1f}]', 'nadwyżka mediany top 10 D5 vs wszystkie (pp)': f'{ma:+.1f}'}); print(rowsT[-1], flush=True)
skl = lambda sk, r: ', '.join(f'{t}' for t, _ in sk.get(r, []))
out = ['# Etap 133: dywidenda 5 lat z rzędu + top 10 po kapitalizacji', '', 'Top 500 USA PIT bez wykluczonych sektorów; przegląd w styczniu 2012–2026, równe wagi, koszt 0,1 % obrotu.', '', '## Portfele', '', pd.DataFrame(rowsP).to_markdown(index=False), '',
       '## Test grupowy (starty w styczniu 2012–2023)', '', pd.DataFrame(rowsT).to_markdown(index=False), '', '## Składy top 10 z dywidendą 5 lat', ''] + [f'- {r}: {skl(skB, r)}' for r in (2012, 2016, 2020, 2024, 2026)] + ['', '## Składy top 10 po kapitalizacji bez filtra', ''] + [f'- {r}: {skl(skA, r)}' for r in (2012, 2016, 2020, 2024, 2026)]
open(os.path.join(HERE, 'wyniki', 'r158_etap133.md'), 'w').write('\n'.join(out) + '\n'); print('KONIEC')
