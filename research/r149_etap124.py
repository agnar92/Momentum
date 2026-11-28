"""Etap 124: firmy z największą sprzedażą i FCF. Protokół: etap 124."""
import os, pickle
HERE = os.path.dirname(os.path.abspath(__file__))
_s113 = open(os.path.join(HERE, 'r138_etap113.py')).read()
exec(_s113[:_s113.index("print('z DCF")])
_a = _s113.index("def portfel_k"); exec(_s113[_a:_s113.index("return s, liczba, sklady", _a) + len("return s, liczba, sklady")])
exec(_s113[_s113.index("POL = {"):_s113.index("D10 = ")])
rng = np.random.default_rng(124)
nz = lambda A_, v: np.nan_to_num(A_, nan=v)
WSZ = [pd.Period(f'{y}-01', 'M') for y in range(2012, 2027)]
KON[60] = pd.Period('2021-09', 'M')
if 'CAP' not in dir(): CAP = pickle.load(open('/home/user/ndx/szer/cap.pkl', 'rb'))
WS = np.isin(np.arange(NT), [im_[m] for m in WSZ])[:, None] & UNI
f_ = np.isfinite
CAPM = np.full((NT, NS), np.nan)
for j in range(NS):
    k = kod[j]
    if k not in CAP.columns: continue
    for m in WSZ:
        v = CAP[k].get(m)
        if v is not None and np.isfinite(v) and v > 0: CAPM[im_[m], j] = v
PS = X['ps']; FM = X['fcf_margin']
REV = np.where(f_(PS) & (PS > 0), CAPM / PS, np.nan)
FCF = np.where(f_(REV) & f_(FM), FM * REV, np.nan)
FCFp = np.where(f_(FCF) & (FCF > 0), FCF, np.nan)
FMp = np.where(f_(FM) & f_(FCFp), FM, np.nan)
SF = np.full((NT, NS), np.nan)
for m in WSZ:
    i = im_[m]; ok = WS[i] & f_(REV[i]) & f_(FCFp[i])
    if ok.sum() < 20: continue
    r1 = pd.Series(REV[i, ok]).rank().to_numpy() / ok.sum(); r2 = pd.Series(FCFp[i, ok]).rank().to_numpy() / ok.sum()
    SF[i, ok] = (r1 + r2) / 2
print('pokrycie REV / FCF+:', {m.year: (int((WS[im_[m]] & f_(REV[im_[m]])).sum()), int((WS[im_[m]] & f_(FCFp[im_[m]])).sum())) for m in WSZ}, flush=True)


def porown(A_, B_, nazwa, wiersze):
    for h in (12, 36, 60):
        na, nb, d0, lo, hi = test(A_, B_, h); p1, p2 = polowy(A_, B_, h)
        wiersze.append({'grupa': nazwa, 'horyzont': f'{h} mies.', 'n': f'{na}/{nb}', 'różnica (pp)': f'{d0:+.1f} [{lo:+.1f}; {hi:+.1f}]', 'połowy': f'{p1:+.1f} / {p2:+.1f}',
                        'działa': 'tak' if h >= 36 and lo > 0 and p1 > 0 and p2 > 0 else ''})
        print(wiersze[-1], flush=True)


def gora(V, q):
    G = np.zeros((NT, NS), bool)
    for m in WSZ:
        i = im_[m]; ok = WS[i] & f_(V[i])
        if ok.sum() < 20: continue
        G[i] = ok & (V[i] >= np.nanquantile(V[i, ok], 1 - q))
    return G


rowsT = []
CECHY = {'sprzedaż': REV, 'FCF (kwota)': FCFp, 'sprzedaż + FCF (SF)': SF, 'marża FCF (porównawczo)': FMp}
for nm, V in CECHY.items():
    for q, qn in ((0.10, 'górny decyl'), (0.20, 'górna 1/5')):
        G = gora(V, q); ok = WS & f_(V)
        porown(G & ok, ok & ~G, f'{nm}: {qn} vs reszta', rowsT)
S0 = SPY.loc[pd.Period('2012-01', 'M'):DO]; S0 = S0 / S0.iloc[0]
cs, dds, s1, s2, rs = opis(S0)
rowsP = [{'portfel': 'SPY (S&P 500)', 'rocznie': f'{100 * cs:.1f} %', 'obsunięcie': f'{100 * dds:.0f} %', '2012–18': f'{100 * s1:.1f} %', '2019–26': f'{100 * s2:.1f} %', 'bije SPY i zbiór w obu połowach': '—', 'spółek': '—'}]
sU, lU, _ = portfel_k(WS, np.where(WS, 0.0, np.nan), None)
cu, ddu, u1, u2, rou = opis(sU)
rowsP.append({'portfel': 'Równe wagi całego zbioru', 'rocznie': f'{100 * cu:.1f} %', 'obsunięcie': f'{100 * ddu:.0f} %', '2012–18': f'{100 * u1:.1f} %', '2019–26': f'{100 * u2:.1f} %', 'bije SPY i zbiór w obu połowach': '—', 'spółek': f'{np.mean(lU):.0f}'})


def dodaj(nm, M, klucz, n):
    s, lc, _ = portfel_k(M, klucz, n); c, dd, h1, h2, ro = opis(s)
    rowsP.append({'portfel': nm, 'rocznie': f'{100 * c:.1f} %', 'obsunięcie': f'{100 * dd:.0f} %', '2012–18': f'{100 * h1:.1f} %', '2019–26': f'{100 * h2:.1f} %',
                  'bije SPY i zbiór w obu połowach': 'tak' if (h1 > s1 and h2 > s2 and h1 > u1 and h2 > u2) else 'nie', 'spółek': f'{np.mean(lc):.0f} (min {min(lc)})'}); print(rowsP[-1], flush=True)


NC = np.where(f_(X['net_cash_mc']) & (X['net_cash_mc'] > 0), FCFp, np.nan)
for n in (10, 20):
    for nm, V in (('sprzedaż', REV), ('FCF (kwota)', FCFp), ('sprzedaż + FCF (SF)', SF), ('marża FCF', FMp), ('kapitalizacja (etap 106)', CAPM), ('FCF (kwota) wśród spółek z gotówką netto', NC)):
        M = WS & f_(V); dodaj(f'top {n} wg: {nm}', M, np.where(M, V, np.nan), n)
out = ['# Etap 124: firmy z największą sprzedażą i FCF', '', 'Top 500 USA PIT bez wykluczonych sektorów, starty w styczniu 2012–2023; różnica median zwrotu (pp) grupa vs reszta z danymi.', '',
       '## 1. Testy grup', '', pd.DataFrame(rowsT).to_markdown(index=False), '', '## 2. Portfele (równe wagi, przegląd w styczniu, koszt 0,1 %), 2012-01 → 2026-09', '', pd.DataFrame(rowsP).to_markdown(index=False)]
open(os.path.join(HERE, 'wyniki', 'r149_etap124.md'), 'w').write('\n'.join(out) + '\n'); print('\n'.join(out[-16:]))
