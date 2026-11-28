"""Etap 123: test prostego widoku (3 światła). Protokół: etap 123."""
import os, pickle
HERE = os.path.dirname(os.path.abspath(__file__))
_s113 = open(os.path.join(HERE, 'r138_etap113.py')).read()
exec(_s113[:_s113.index("print('z DCF")])
_a = _s113.index("def portfel_k"); exec(_s113[_a:_s113.index("return s, liczba, sklady", _a) + len("return s, liczba, sklady")])
exec(_s113[_s113.index("POL = {"):_s113.index("D10 = ")])
rng = np.random.default_rng(123)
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
AK3 = X['C3_akcje_3l']; Z5 = X['zwrot_5l']; G3 = X['rev_cagr3']
fm = X['fcf_margin']; nm_ = X['nm']; nc = X['net_cash_mc']; de = X['de']
WS = np.isin(np.arange(NT), [im_[m] for m in WSZ])[:, None] & UNI
f_ = np.isfinite
S1 = f_(nm_) & f_(fm) & (nm_ > 0) & (fm >= 0.10); S1k = f_(nm_) & f_(fm)
S2 = (f_(nc) & (nc > 0)) | (f_(de) & (de >= 0) & (de <= 0.5)); S2k = f_(nc) | f_(de)
T1 = np.where(f_(SY), SY > 0, np.nan); T2 = np.where(f_(AK3), AK3 <= 0.01, np.nan); T3 = np.where(f_(Z5), Z5 > 0, np.nan)
known = f_(T1).astype(int) + f_(T2).astype(int) + f_(T3).astype(int)
tru = np.nan_to_num(T1, nan=0) + np.nan_to_num(T2, nan=0) + np.nan_to_num(T3, nan=0)
S3 = (known >= 2) & (tru >= known); S3k = known >= 2
GR = f_(G3) & (G3 >= 0.05); GRk = f_(G3)
GRUPY = {'A: 3 zielone (zarabia + bezpieczna + akcjonariusz)': (S1 & S2 & S3, S1k & S2k & S3k),
         'B: A + przychody 3 l ≥ 5 %/rok': (S1 & S2 & S3 & GR, S1k & S2k & S3k & GRk),
         'C: tylko zarabia + bezpieczna': (S1 & S2, S1k & S2k),
         'D: tylko światło akcjonariusza': (S3, S3k),
         'E: zarabia + bezpieczna + przychody ≥ 5 %/rok': (S1 & S2 & GR, S1k & S2k & GRk)}
print('liczebność w styczniu:', {k: [int((w & k_ & WS)[im_[pd.Period(f"{r}-01", "M")]].sum()) for r in range(2012, 2027)] for k, (w, k_) in GRUPY.items()}, flush=True)


def porown(A_, B_, nazwa, wiersze):
    for h in (12, 36, 60):
        na, nb, d0, lo, hi = test(A_, B_, h); p1, p2 = polowy(A_, B_, h)
        wiersze.append({'grupa': nazwa, 'horyzont': f'{h} mies.', 'n': f'{na}/{nb}', 'różnica (pp)': f'{d0:+.1f} [{lo:+.1f}; {hi:+.1f}]', 'połowy': f'{p1:+.1f} / {p2:+.1f}',
                        'działa': 'tak' if h >= 36 and lo > 0 and p1 > 0 and p2 > 0 else ''})
        print(wiersze[-1], flush=True)


rowsT = []
for nm, (W_, K_) in GRUPY.items():
    ok = WS & K_
    porown(ok & W_, ok & ~W_, nm + ' vs reszta z danymi', rowsT)
S0 = SPY.loc[pd.Period('2012-01', 'M'):DO]; S0 = S0 / S0.iloc[0]
cs, dds, s1, s2, rs = opis(S0)
rowsP = [{'portfel': 'SPY (S&P 500)', 'rocznie': f'{100 * cs:.1f} %', 'obsunięcie': f'{100 * dds:.0f} %', '2012–18': f'{100 * s1:.1f} %', '2019–26': f'{100 * s2:.1f} %', 'bije SPY w obu połowach': '—', 'spółek': '—'}]
sU, lU, _ = portfel_k(UNI & WS, np.where(UNI & WS, 0.0, np.nan), None)
c, dd, h1, h2, ro = opis(sU)
rowsP.append({'portfel': 'Równe wagi całego zbioru', 'rocznie': f'{100 * c:.1f} %', 'obsunięcie': f'{100 * dd:.0f} %', '2012–18': f'{100 * h1:.1f} %', '2019–26': f'{100 * h2:.1f} %', 'bije SPY w obu połowach': 'tak' if h1 > s1 and h2 > s2 else 'nie', 'spółek': f'{np.mean(lU):.0f}'})
for nm, (W_, K_) in GRUPY.items():
    M = W_ & K_ & WS
    s, lc, _ = portfel_k(M, np.where(M, 1.0, np.nan), None); c, dd, h1, h2, ro = opis(s)
    rowsP.append({'portfel': nm, 'rocznie': f'{100 * c:.1f} %', 'obsunięcie': f'{100 * dd:.0f} %', '2012–18': f'{100 * h1:.1f} %', '2019–26': f'{100 * h2:.1f} %', 'bije SPY w obu połowach': 'tak' if h1 > s1 and h2 > s2 else 'nie', 'spółek': f'{np.mean(lc):.0f} (min {min(lc)})'})
    print(rowsP[-1], flush=True)
out = ['# Etap 123: test prostego widoku (3 światła)', '', 'Top 500 USA PIT bez wykluczonych sektorów, starty w styczniu 2012–2023; różnica median zwrotu (pp) grupa vs reszta z danymi.', '',
       '## 1. Testy grup', '', pd.DataFrame(rowsT).to_markdown(index=False), '', '## 2. Portfele (równe wagi, przegląd w styczniu, koszt 0,1 %), 2012-01 → 2026-09', '', pd.DataFrame(rowsP).to_markdown(index=False)]
open(os.path.join(HERE, 'wyniki', 'r148_etap123.md'), 'w').write('\n'.join(out) + '\n'); print('\n'.join(out[-10:]))
