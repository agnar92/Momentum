"""Etap 122: wśród dobrych spółek — miary wypłat dla akcjonariuszy (SY, skup, dywidenda, rozwodnienie, FCF yield). Protokół: etap 122."""
import os, pickle
HERE = os.path.dirname(os.path.abspath(__file__))
_s113 = open(os.path.join(HERE, 'r138_etap113.py')).read()
exec(_s113[:_s113.index("print('z DCF")])
_a = _s113.index("def portfel_k"); exec(_s113[_a:_s113.index("return s, liczba, sklady", _a) + len("return s, liczba, sklady")])
exec(_s113[_s113.index("POL = {"):_s113.index("D10 = ")])
rng = np.random.default_rng(122)
nz = lambda A_, v: np.nan_to_num(A_, nan=v)
WSZ = [pd.Period(f'{y}-01', 'M') for y in range(2012, 2027)]
KON[60] = pd.Period('2021-09', 'M')
if 'CAP' not in dir(): CAP = pickle.load(open('/home/user/ndx/szer/cap.pkl', 'rb'))
Y_ = pd.Timedelta(days=365)
SY = np.full((NT, NS), np.nan); BB = np.full((NT, NS), np.nan); DV = np.full((NT, NS), np.nan); PF = np.full((NT, NS), np.nan)
for j in range(NS):
    k = kod[j]
    if k not in ROK or k not in cache or k not in CAP.columns: continue
    R_ = ROK[k]
    for m in WSZ:
        i = im_[m]
        if not UNI[i, j]: continue
        t = m.to_timestamp(how='end'); cp = CAP[k].get(m)
        if not (cp and np.isfinite(cp) and cp > 0): continue
        fa = [z for z in R_['fc'] if z[3] <= t]
        if not fa or (t - fa[-1][0]).days > 450: continue
        e0, ocf0, cx0, _ = fa[-1]
        sk, em, dv = przy_rok(R_['skup'], e0, t), przy_rok(R_['emis'], e0, t), przy_rok(R_['dyw'], e0, t)
        if sk is None and em is None and dv is None: continue
        net = (sk or 0) - (em or 0)
        BB[i, j] = net / cp; DV[i, j] = (dv or 0) / cp; SY[i, j] = (net + (dv or 0)) / cp
        fcf = ocf0 - cx0
        if fcf > 0: PF[i, j] = (net + (dv or 0)) / fcf
print('pokrycie SY w styczniu:', {m.year: int(np.isfinite(SY[im_[m]]).sum()) for m in WSZ}, flush=True)
AK3 = X['C3_akcje_3l']; AK1 = X['akcje_1r']; FY = X['fcf_yield']; G3 = X['rev_cagr3']
P1 = (np.nan_to_num(SILA, nan=0) >= 7) & UNI
P2 = np.isfinite(X['fcf_margin']) & (X['fcf_margin'] >= 0.10) & np.isfinite(X['net_cash_mc']) & (X['net_cash_mc'] > 0) & UNI
WS = np.isin(np.arange(NT), [im_[m] for m in WSZ])[:, None]
P1 &= WS; P2 &= WS
print('pula P1 / P2 w styczniu:', {m.year: (int(P1[im_[m]].sum()), int(P2[im_[m]].sum())) for m in WSZ}, flush=True)


def pc(v, ok, hi=True):
    P = np.full(NS, np.nan); idx = np.flatnonzero(ok & np.isfinite(v))
    if len(idx) >= 6:
        r = pd.Series(v[idx]).rank(method='average').to_numpy(); p = (r - 0.5) / len(idx); P[idx] = p if hi else 1 - p
    return P


def porown(A_, B_, nazwa, wiersze):
    for h in (12, 36, 60):
        na, nb, d0, lo, hi = test(A_, B_, h); p1, p2 = polowy(A_, B_, h)
        wiersze.append({'grupa': nazwa, 'horyzont': f'{h} mies.', 'n': f'{na}/{nb}', 'różnica (pp)': f'{d0:+.1f} [{lo:+.1f}; {hi:+.1f}]', 'połowy': f'{p1:+.1f} / {p2:+.1f}',
                        'działa': 'tak' if h >= 36 and lo > 0 and p1 > 0 and p2 > 0 else ''})
        print(wiersze[-1], flush=True)


def skory(POOL):
    S = {n: np.full((NT, NS), np.nan) for n in ('SY', 'BB', 'DV', 'AK3', 'AK1', 'FY', 'PF', 'C1', 'C2')}
    for m in WSZ:
        i = im_[m]; ok = POOL[i]
        if ok.sum() < 8: continue
        p = {'SY': pc(SY[i], ok), 'BB': pc(BB[i], ok), 'DV': pc(DV[i], ok), 'AK3': pc(AK3[i], ok, False), 'AK1': pc(AK1[i], ok, False), 'FY': pc(FY[i], ok), 'PF': pc(PF[i], ok), 'G3': pc(G3[i], ok)}
        for n in ('SY', 'BB', 'DV', 'AK3', 'AK1', 'FY', 'PF'): S[n][i] = p[n]
        S['C1'][i] = np.nanmean(np.vstack([p['SY'], p['AK3'], p['FY']]), 0) if True else None
        S['C2'][i] = np.nanmean(np.vstack([p['SY'], p['AK3'], p['FY'], p['G3']]), 0)
        for n in ('C1', 'C2'):
            n_ok = np.isfinite(np.vstack([p['SY'], p['AK3'], p['FY']])).sum(0) if n == 'C1' else np.isfinite(np.vstack([p['SY'], p['AK3'], p['FY'], p['G3']])).sum(0)
            S[n][i] = np.where(n_ok >= 2, S[n][i], np.nan)
    return S


NAZ = {'SY': 'wypłaty (dywidendy + skup netto) ÷ kapitalizacja', 'BB': 'skup netto ÷ kapitalizacja', 'DV': 'dywidenda ÷ kapitalizacja', 'AK3': 'mniej akcji w 3 lata',
       'AK1': 'mniej akcji w 1 rok', 'FY': 'FCF ÷ kapitalizacja', 'PF': 'wypłaty ÷ FCF', 'C1': 'złożone C1 (wypłaty, rozwodnienie, FCF)', 'C2': 'złożone C2 (C1 + wzrost przychodów)'}
rowsT = []
SK = {}
for pn, POOL in (('P1 Siła ≥ 7', P1), ('P2 FCF ≥ 10 % i gotówka netto', P2)):
    S = skory(POOL); SK[pn] = S
    for n, nz_ in NAZ.items():
        v = S[n]; ok = POOL & np.isfinite(v)
        porown(ok & (v >= 2 / 3), ok & (v < 2 / 3), f'{pn}: {nz_} — górna 1/3 vs reszta', rowsT)
    ok = POOL & np.isfinite(SY) & np.isfinite(AK3)
    porown(ok & (SY > 0) & (AK3 <= 0), ok & ~((SY > 0) & (AK3 <= 0)), f'{pn}: wypłaca i nie rozwadnia vs reszta', rowsT)
# portfele
S0 = SPY.loc[pd.Period('2012-01', 'M'):DO]; S0 = S0 / S0.iloc[0]
cs, dds, s1, s2, rs = opis(S0)
rowsP = [{'portfel': 'SPY (S&P 500)', 'rocznie': f'{100 * cs:.1f} %', 'obsunięcie': f'{100 * dds:.0f} %', '2012–18': f'{100 * s1:.1f} %', '2019–26': f'{100 * s2:.1f} %', 'spółek': '—'}]


def dodaj(nm, M, klucz, n):
    s, lc, _ = portfel_k(M, klucz, n); c, dd, h1, h2, ro = opis(s)
    rowsP.append({'portfel': nm, 'rocznie': f'{100 * c:.1f} %', 'obsunięcie': f'{100 * dd:.0f} %', '2012–18': f'{100 * h1:.1f} %', '2019–26': f'{100 * h2:.1f} %',
                  'spółek': f'{np.mean(lc):.0f} (min {min(lc)})'}); print(rowsP[-1], flush=True)


for pn, POOL in (('P1', P1), ('P2', P2)):
    dodaj(f'{pn}: cała pula, równe wagi', POOL, np.where(POOL, 1.0, np.nan), None)
    S = SK['P1 Siła ≥ 7' if pn == 'P1' else 'P2 FCF ≥ 10 % i gotówka netto']
    for n in ('SY', 'C1', 'C2'):
        dodaj(f'{pn}: top 10 wg {n}', POOL & np.isfinite(S[n]), S[n], 10)
out = ['# Etap 122: wśród dobrych spółek — miary wypłat dla akcjonariuszy', '', 'Top 500 USA PIT bez wykluczonych sektorów, starty w styczniu 2012–2023; różnica median zwrotu (pp) grupa vs reszta puli.', '',
       '## 1. Testy miar (górna 1/3 w puli vs reszta)', '', pd.DataFrame(rowsT).to_markdown(index=False), '', '## 2. Portfele (równe wagi, przegląd w styczniu, koszt 0,1 %), 2012-01 → 2026-09', '', pd.DataFrame(rowsP).to_markdown(index=False)]
open(os.path.join(HERE, 'wyniki', 'r147_etap122.md'), 'w').write('\n'.join(out) + '\n'); print('\n'.join(out[-14:]))
