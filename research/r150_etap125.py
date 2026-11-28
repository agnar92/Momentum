"""Etap 125: FCF do wszystkich zobowiązań. Protokół: etap 125."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
_s113 = open(os.path.join(HERE, 'r138_etap113.py')).read()
exec(_s113[:_s113.index("print('z DCF")])
_a = _s113.index("def portfel_k"); exec(_s113[_a:_s113.index("return s, liczba, sklady", _a) + len("return s, liczba, sklady")])
exec(_s113[_s113.index("POL = {"):_s113.index("D10 = ")])
rng = np.random.default_rng(125)
nz = lambda A_, v: np.nan_to_num(A_, nan=v)
WSZ = [pd.Period(f'{y}-01', 'M') for y in range(2012, 2027)]
_s111 = open(os.path.join(HERE, 'r136_etap111.py')).read()
_ST0 = STARTY; STARTY = [m for m in WSZ if m.year <= 2023]
exec(_s111[_s111.index("S111 = json.load"):_s111.index("for n in N: print")])
STARTY = _ST0
f_ = np.isfinite
WS = np.isin(np.arange(NT), [im_[m] for m in WSZ]) [:, None] & UNI
LBM = np.full((NT, NS), np.nan); FCFA = np.full((NT, NS), np.nan); OCFA = np.full((NT, NS), np.nan)
for j in range(NS):
    k = kod[j]
    if k not in cache or k not in ROK: continue
    sq, R_, s1 = cache[k], ROK[k], S111.get(k) or {}
    zob, pas = inst(s1.get('zob')), inst(s1.get('pasywa'))
    for m in WSZ:
        i = im_[m]
        if not UNI[i, j]: continue
        t = m.to_timestamp(how='end')
        fa = [z for z in R_['fc'] if z[3] <= t]
        if not fa or (t - fa[-1][0]).days > 450: continue
        e0, ocf0, cx0, _ = fa[-1]
        eq = sq['eq'].przy(t, e0) if 'eq' in sq else None
        lb = zob.przy(t, e0) if zob else None
        if lb is None and pas and eq is not None:
            p_ = pas.przy(t, e0); lb = p_ - eq if p_ is not None else None
        if lb is None or lb <= 0: continue
        LBM[i, j] = lb; FCFA[i, j] = ocf0 - cx0; OCFA[i, j] = ocf0
FL = FCFA / LBM; OL = OCFA / LBM
G3 = X['rev_cagr3']; GR = f_(G3) & (G3 >= 0.05)
print('pokrycie FCF/LB w styczniu:', {m.year: int((WS[im_[m]] & f_(FL[im_[m]])).sum()) for m in WSZ}, flush=True)


def porown(A_, B_, nazwa, wiersze):
    for h in (12, 36, 60):
        na, nb, d0, lo, hi = test(A_, B_, h); p1, p2 = polowy(A_, B_, h)
        wiersze.append({'grupa': nazwa, 'horyzont': f'{h} mies.', 'n': f'{na}/{nb}', 'różnica (pp)': f'{d0:+.1f} [{lo:+.1f}; {hi:+.1f}]', 'połowy': f'{p1:+.1f} / {p2:+.1f}',
                        'działa': 'tak' if h >= 36 and lo > 0 and p1 > 0 and p2 > 0 else ''})
        print(wiersze[-1], flush=True)


rowsB = []
ok = WS & f_(FL)
for nm, W_ in (('FCF/LB ≤ 0', FL <= 0), ('FCF/LB (0; 10 %]', (FL > 0) & (FL <= 0.10)), ('FCF/LB (10; 20 %]', (FL > 0.10) & (FL <= 0.20)), ('FCF/LB (20; 40 %]', (FL > 0.20) & (FL <= 0.40)), ('FCF/LB > 40 %', FL > 0.40)):
    porown(ok & W_, ok & ~W_, nm + ' vs reszta', rowsB)
rowsP_ = []
ok2 = WS & f_(OL)
for nm, W_, o in (('FCF/LB ≥ 10 %', FL >= 0.10, ok), ('FCF/LB ≥ 20 %', FL >= 0.20, ok), ('FCF/LB ≥ 40 %', FL >= 0.40, ok), ('OCF/LB ≥ 20 %', OL >= 0.20, ok2),
                  ('FCF/LB ≥ 20 % i przychody 3 l ≥ 5 %/rok', (FL >= 0.20) & GR, ok & f_(G3)), ('FCF/LB ≥ 40 % i przychody 3 l ≥ 5 %/rok', (FL >= 0.40) & GR, ok & f_(G3))):
    porown(o & W_, o & ~W_, nm + ' vs reszta', rowsP_)
S0 = SPY.loc[pd.Period('2012-01', 'M'):DO]; S0 = S0 / S0.iloc[0]
cs, dds, s1_, s2_, rs = opis(S0)
rowsPf = [{'portfel': 'SPY (S&P 500)', 'rocznie': f'{100 * cs:.1f} %', 'obsunięcie': f'{100 * dds:.0f} %', '2012–18': f'{100 * s1_:.1f} %', '2019–26': f'{100 * s2_:.1f} %', 'bije SPY w obu połowach': '—', 'spółek': '—'}]
sU, lU, _ = portfel_k(WS, np.where(WS, 0.0, np.nan), None)
c, dd, h1, h2, ro = opis(sU)
rowsPf.append({'portfel': 'Równe wagi całego zbioru', 'rocznie': f'{100 * c:.1f} %', 'obsunięcie': f'{100 * dd:.0f} %', '2012–18': f'{100 * h1:.1f} %', '2019–26': f'{100 * h2:.1f} %', 'bije SPY w obu połowach': '—', 'spółek': f'{np.mean(lU):.0f}'})
for nm, M in (('FCF/LB ≥ 10 %', ok & (FL >= 0.10)), ('FCF/LB ≥ 20 %', ok & (FL >= 0.20)), ('FCF/LB ≥ 40 %', ok & (FL >= 0.40)), ('FCF/LB ≥ 20 % i przychody ≥ 5 %/rok', ok & f_(G3) & (FL >= 0.20) & GR)):
    s, lc, _ = portfel_k(M, np.where(M, 1.0, np.nan), None); c, dd, h1, h2, ro = opis(s)
    rowsPf.append({'portfel': nm, 'rocznie': f'{100 * c:.1f} %', 'obsunięcie': f'{100 * dd:.0f} %', '2012–18': f'{100 * h1:.1f} %', '2019–26': f'{100 * h2:.1f} %', 'bije SPY w obu połowach': 'tak' if h1 > s1_ and h2 > s2_ else 'nie', 'spółek': f'{np.mean(lc):.0f} (min {min(lc)})'})
    print(rowsPf[-1], flush=True)
out = ['# Etap 125: FCF do wszystkich zobowiązań', '', 'Top 500 USA PIT bez wykluczonych sektorów, starty w styczniu 2012–2023; różnica median zwrotu (pp) grupa vs reszta z danymi.', '',
       '## 1. Przedziały FCF/LB (dawka–efekt)', '', pd.DataFrame(rowsB).to_markdown(index=False), '', '## 2. Progi i warianty', '', pd.DataFrame(rowsP_).to_markdown(index=False), '',
       '## 3. Portfele (równe wagi, przegląd w styczniu, koszt 0,1 %), 2012-01 → 2026-09', '', pd.DataFrame(rowsPf).to_markdown(index=False)]
open(os.path.join(HERE, 'wyniki', 'r150_etap125.md'), 'w').write('\n'.join(out) + '\n'); print('\n'.join(out[-9:]))
