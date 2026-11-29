"""Etap 128: 100-punktowa skala z progami (opis InvestingPro). Protokół: etap 128."""
import os, pickle
HERE = os.path.dirname(os.path.abspath(__file__))
_s113 = open(os.path.join(HERE, 'r138_etap113.py')).read()
exec(_s113[:_s113.index("print('z DCF")])
_a = _s113.index("def portfel_k"); exec(_s113[_a:_s113.index("return s, liczba, sklady", _a) + len("return s, liczba, sklady")])
exec(_s113[_s113.index("POL = {"):_s113.index("D10 = ")])
rng = np.random.default_rng(128)
nz = lambda A_, v: np.nan_to_num(A_, nan=v)
WSZ = [pd.Period(f'{y}-01', 'M') for y in range(2012, 2027)]
KON[60] = pd.Period('2021-09', 'M')
if 'CAP' not in dir(): CAP = pickle.load(open('/home/user/ndx/szer/cap.pkl', 'rb'))
f_ = np.isfinite
WS = np.isin(np.arange(NT), [im_[m] for m in WSZ])[:, None] & UNI
SEKt = np.asarray(SEK)
PE = X['pe']; DE = X['de']; FM = X['fcf_margin']
ELIG = WS & f_(PE) & (PE > 0) & f_(FM) & (FM > 0) & f_(DE) & (DE >= 0) & (DE < 2)
print('kwalifikowane w styczniu:', {m.year: int(ELIG[im_[m]].sum()) for m in WSZ}, flush=True)
# FCF dodatni w 4 ostatnich latach obrotowych i FCF / zysk netto — z rocznych przepływów (ROK) i zysku netto (cache)
FCF4 = np.full((NT, NS), np.nan); FCFNI = np.full((NT, NS), np.nan)
for j in range(NS):
    k = kod[j]
    if k not in ROK or k not in cache: continue
    sq = cache[k]
    for m in WSZ:
        i = im_[m]
        if not ELIG[i, j]: continue
        t = m.to_timestamp(how='end')
        fa = [z for z in ROK[k]['fc'] if z[3] <= t]
        if len(fa) < 4: continue
        ost = fa[-4:]
        FCF4[i, j] = float(all((z[1] - z[2]) > 0 for z in ost))
        zn = [z for z in (sq.get('ni_a') or []) if z[2] <= t]
        if zn and (t - zn[-1][0]).days <= 450 and zn[-1][1] and zn[-1][1] > 0:
            e0 = fa[-1][0]
            if abs((e0 - zn[-1][0]).days) <= 60: FCFNI[i, j] = (fa[-1][1] - fa[-1][2]) / zn[-1][1]
# momentum: miesięczne zamknięcia
SMA10 = np.full((NT, NS), np.nan); SMA3 = np.full((NT, NS), np.nan)
for i in range(10, NT):
    SMA10[i] = np.nanmean(Cv[i - 9:i + 1], 0); SMA3[i] = np.nanmean(Cv[i - 2:i + 1], 0)
MOM6 = X['C6_mom6']; MOM3 = X['C6_mom3']
band = lambda v, edges, pts: np.select([v < edges[0], v < edges[1], v < edges[2], v < edges[3]], pts[:4], default=pts[4])
PTS = np.full((NT, NS), np.nan); PV = np.full((NT, NS), np.nan); PQ = np.full((NT, NS), np.nan); PG = np.full((NT, NS), np.nan); PM = np.full((NT, NS), np.nan)
for m in WSZ:
    i = im_[m]; ok = ELIG[i]
    if ok.sum() < 20: continue
    pe = PE[i]; fy = X['fcf_yield'][i]; pb = np.where(f_(X['ksiegowa_rynkowa'][i]) & (X['ksiegowa_rynkowa'][i] > 0), 1 / X['ksiegowa_rynkowa'][i], np.nan)   # P/B = kapitalizacja / kapitał własny
    pv_pe = np.where(f_(pe), band(pe, [8, 12, 16, 22], [10, 8, 6, 3, 0]), np.nan)
    pv_fy = np.where(f_(fy), np.select([fy > 0.10, fy > 0.075, fy > 0.05, fy > 0.025], [10, 8, 6, 3], default=0), np.nan)
    pv_pb = np.where(f_(pb), np.select([pb < 1, pb < 2, pb < 3], [5, 4, 2], default=0), np.nan)
    V = np.where(f_(pv_pe) & f_(pv_fy) & f_(pv_pb), (pv_pe + pv_fy + pv_pb) * 35 / 25, np.nan)
    de = DE[i]
    q_de = np.where(f_(de), np.select([de < 0.25, de < 0.5, de < 1, de < 2], [8, 6, 4, 2], default=0), np.nan)
    q_f4 = np.where(f_(FCF4[i]), 6 * FCF4[i], 0); q_cv = np.where(f_(FCFNI[i]), 5 * (FCFNI[i] >= 0.8), 0)
    q_roc = np.where(f_(X['roce'][i]), 4 * (X['roce'][i] > 0.10), 0); q_cr = np.where(f_(X['current_ratio'][i]), 2 * (X['current_ratio'][i] > 1), 0)
    Q = np.where(f_(q_de), q_de + q_f4 + q_cv + q_roc + q_cr, np.nan)
    rg = X['rev_cagr3'][i]; eg = X['ni_1y'][i]
    gb = lambda v: np.where(f_(v), np.select([v > 0.15, v > 0.05, v >= 0], [8, 6, 3], default=0), np.nan)
    G = np.where(f_(gb(rg)) & f_(gb(eg)), (gb(rg) + gb(eg)) * 20 / 16, np.nan)
    c = Cv[i]
    sk6 = np.array([np.nanmedian(MOM6[i, ok & (SEKt == s_)]) if (ok & (SEKt == s_)).sum() >= 3 else np.nan for s_ in SEKt]); sk3 = np.array([np.nanmedian(MOM3[i, ok & (SEKt == s_)]) if (ok & (SEKt == s_)).sum() >= 3 else np.nan for s_ in SEKt])
    Mo = 4 * (c > SMA10[i]) + 3 * (c > SMA3[i]) + 3 * (MOM6[i] > 0) + 3 * (MOM6[i] > sk6) + 2 * (MOM3[i] > sk3)
    Mo = np.where(f_(SMA10[i]) & f_(MOM6[i]), Mo, np.nan)
    PV[i], PQ[i], PG[i], PM[i] = V, Q, G, Mo
    PTS[i] = np.where(f_(V) & f_(Q) & f_(G) & f_(Mo), V + Q + G + Mo + 3, np.nan)
print('z punktacją w styczniu:', {m.year: int((ELIG & f_(PTS))[im_[m]].sum()) for m in WSZ}, flush=True)
print('rozkład punktów (mediana, p90) w styczniu:', {m.year: (round(float(np.nanmedian(PTS[im_[m]][ELIG[im_[m]]])), 1), round(float(np.nanquantile(PTS[im_[m]][ELIG[im_[m]] & f_(PTS[im_[m]])], 0.9)), 1)) for m in WSZ if (ELIG & f_(PTS))[im_[m]].sum() > 5}, flush=True)


def porown(A_, B_, nazwa, wiersze):
    for h in (12, 36, 60):
        na, nb, d0, lo, hi = test(A_, B_, h); p1, p2 = polowy(A_, B_, h)
        wiersze.append({'grupa': nazwa, 'horyzont': f'{h} mies.', 'n': f'{na}/{nb}', 'różnica (pp)': f'{d0:+.1f} [{lo:+.1f}; {hi:+.1f}]', 'połowy': f'{p1:+.1f} / {p2:+.1f}',
                        'działa': 'tak' if h >= 36 and lo > 0 and p1 > 0 and p2 > 0 else ''})
        print(wiersze[-1], flush=True)


OKP = ELIG & f_(PTS)
PB = np.where(f_(X['ksiegowa_rynkowa']) & (X['ksiegowa_rynkowa'] > 0), 1 / X['ksiegowa_rynkowa'], np.nan)
FILTR1 = ELIG & f_(PE) & (PE < 15) & f_(PB) & (PB < 3) & f_(X['fcf_yield']) & (X['fcf_yield'] > 0.05) & f_(X['rev_1y']) & (X['rev_1y'] > 0) & (DE < 1)
GR = {'wynik ≥ 80': OKP & (PTS >= 80), 'wynik ≥ 70 (wejście)': OKP & (PTS >= 70), 'wynik 60–69 (obserwacja)': OKP & (PTS >= 60) & (PTS < 70), 'wynik < 60 (wyjście)': OKP & (PTS < 60),
      'pierwszy filtr artykułu (P/E < 15, P/B < 3, FCF > 5 %, przychody rosną, D/E < 1)': FILTR1 & OKP}
print('liczebność grup w styczniu:', {k: [int(g[im_[m]].sum()) for m in WSZ] for k, g in GR.items()}, flush=True)
rowsG = []
for nm, g in GR.items(): porown(g, OKP & ~g, nm + ' vs reszta', rowsG)
for nm, K_, prog in (('tylko wartość (≥ 25 pkt z 35)', PV, 25), ('tylko jakość (≥ 18 pkt z 25)', PQ, 18), ('tylko wzrost (≥ 14 pkt z 20)', PG, 14), ('tylko momentum (≥ 10 pkt z 15)', PM, 10)):
    g = OKP & f_(K_) & (K_ >= prog); porown(g, OKP & ~g, nm + ' vs reszta', rowsG)
S0 = SPY.loc[pd.Period('2012-01', 'M'):DO]; S0 = S0 / S0.iloc[0]
cs, dds, s1, s2, rs = opis(S0)
rowsP = [{'portfel': 'SPY (S&P 500)', 'rocznie': f'{100 * cs:.1f} %', 'obsunięcie': f'{100 * dds:.0f} %', '2012–18': f'{100 * s1:.1f} %', '2019–26': f'{100 * s2:.1f} %', 'bije SPY i zbiór w obu połowach': '—', 'spółek': '—'}]
sU, lU, _ = portfel_k(OKP, np.where(OKP, 0.0, np.nan), None)
cu, ddu, u1, u2, rou = opis(sU)
rowsP.append({'portfel': 'Równe wagi kwalifikowanych z punktacją', 'rocznie': f'{100 * cu:.1f} %', 'obsunięcie': f'{100 * ddu:.0f} %', '2012–18': f'{100 * u1:.1f} %', '2019–26': f'{100 * u2:.1f} %', 'bije SPY i zbiór w obu połowach': '—', 'spółek': f'{np.mean(lU):.0f}'})


def dodaj(nm, M, klucz, n=20):
    s, lc, _ = portfel_k(M, klucz, n); c, dd, h1, h2, ro = opis(s)
    rowsP.append({'portfel': nm, 'rocznie': f'{100 * c:.1f} %', 'obsunięcie': f'{100 * dd:.0f} %', '2012–18': f'{100 * h1:.1f} %', '2019–26': f'{100 * h2:.1f} %',
                  'bije SPY i zbiór w obu połowach': 'tak' if (h1 > s1 and h2 > s2 and h1 > u1 and h2 > u2) else 'nie', 'spółek': f'{np.mean(lc):.0f} (min {min(lc)})'}); print(rowsP[-1], flush=True)


for nm, g in (('wynik ≥ 70, do 20 najlepszych', GR['wynik ≥ 70 (wejście)']), ('wynik ≥ 80, do 20 najlepszych', GR['wynik ≥ 80']), ('pierwszy filtr artykułu, do 20 wg wyniku', GR['pierwszy filtr artykułu (P/E < 15, P/B < 3, FCF > 5 %, przychody rosną, D/E < 1)']),
              ('top 20 wg samej wartości', OKP & f_(PV))):
    K_ = PV if 'wartości' in nm else PTS
    dodaj(nm, g, np.where(g, K_, np.nan))
out = ['# Etap 128: 100-punktowa skala z progami (opis InvestingPro)', '', 'Top 500 USA PIT bez wykluczonych sektorów, starty w styczniu 2012–2026; kwalifikacja: P/E > 0, marża FCF > 0, D/E < 2.', '',
       '## 1. Testy grup (nadwyżka mediany zwrotu vs reszta kwalifikowanych)', '', pd.DataFrame(rowsG).to_markdown(index=False), '', '## 2. Portfele równych wag (przegląd w styczniu, koszt 0,1 %), 2012-01 → 2026-09', '', pd.DataFrame(rowsP).to_markdown(index=False)]
open(os.path.join(HERE, 'wyniki', 'r153_etap128.md'), 'w').write('\n'.join(out) + '\n'); print('\n'.join(out[-9:]))
