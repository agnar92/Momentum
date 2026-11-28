"""Etap 126: ranking wewnątrz puli 3 świateł. Protokół: etap 126."""
import os, pickle
HERE = os.path.dirname(os.path.abspath(__file__))
_s113 = open(os.path.join(HERE, 'r138_etap113.py')).read()
exec(_s113[:_s113.index("print('z DCF")])
_a = _s113.index("def portfel_k"); exec(_s113[_a:_s113.index("return s, liczba, sklady", _a) + len("return s, liczba, sklady")])
exec(_s113[_s113.index("POL = {"):_s113.index("D10 = ")])
rng = np.random.default_rng(126)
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
f_ = np.isfinite
WS = np.isin(np.arange(NT), [im_[m] for m in WSZ]) [:, None] & UNI
fm = X['fcf_margin']; nm_ = X['nm']; nc = X['net_cash_mc']; de = X['de']; G3 = X['rev_cagr3']
S1 = f_(nm_) & f_(fm) & (nm_ > 0) & (fm >= 0.10); S2 = (f_(nc) & (nc > 0)) | (f_(de) & (de >= 0) & (de <= 0.5)); GR = f_(G3) & (G3 >= 0.05)
PC = WS & S1 & S2; PE = PC & GR
# FCF / zobowiązania ogółem (jak etap 125) z ROK / S111 — wymaga bloku r136: wczytujemy skrótowo
_s111 = open(os.path.join(HERE, 'r136_etap111.py')).read()
exec(_s111[_s111.index("def inst(d):"):_s111.index("N = ('gm2'")])
S111 = json.load(open(f'{SZ}/sec111.json'))
FL = np.full((NT, NS), np.nan)
for j in range(NS):
    k = kod[j]
    if k not in cache or k not in ROK: continue
    sq, R_, s1 = cache[k], ROK[k], S111.get(k) or {}
    zob, pas = inst(s1.get('zob')), inst(s1.get('pasywa'))
    for m in WSZ:
        i = im_[m]
        if not PC[i, j]: continue
        t = m.to_timestamp(how='end')
        fa = [z for z in R_['fc'] if z[3] <= t]
        if not fa or (t - fa[-1][0]).days > 450: continue
        e0, ocf0, cx0, _ = fa[-1]
        eq = sq['eq'].przy(t, e0) if 'eq' in sq else None
        lb = zob.przy(t, e0) if zob else None
        if lb is None and pas and eq is not None:
            p_ = pas.przy(t, e0); lb = p_ - eq if p_ is not None else None
        if lb and lb > 0: FL[i, j] = (ocf0 - cx0) / lb
print('pule w styczniu PC / PE:', {m.year: (int(PC[im_[m]].sum()), int(PE[im_[m]].sum())) for m in WSZ}, flush=True)


def pc(v, ok, hi=True):
    P = np.full(NS, np.nan); idx = np.flatnonzero(ok & f_(v))
    if len(idx) >= 6:
        r = pd.Series(v[idx]).rank(method='average').to_numpy(); p = (r - 0.5) / len(idx); P[idx] = p if hi else 1 - p
    return P


def skory(POOL):
    S = {n: np.full((NT, NS), np.nan) for n in ('FM', 'FL', 'G3', 'ROCE', 'SILA', 'NM', 'DE', 'NI1', 'Q', 'Q2')}
    for m in WSZ:
        i = im_[m]; ok = POOL[i]
        if ok.sum() < 10: continue
        p = {'FM': pc(fm[i], ok), 'FL': pc(FL[i], ok), 'G3': pc(G3[i], ok), 'ROCE': pc(X['roce'][i], ok), 'SILA': pc(SILA[i], ok), 'NM': pc(nm_[i], ok), 'DE': pc(de[i], ok, False), 'NI1': pc(X['ni_1y'][i], ok)}
        for n in p: S[n][i] = p[n]
        Qs = np.vstack([p['FM'], p['FL'], p['G3'], p['ROCE']]); nq = f_(Qs).sum(0)
        S['Q'][i] = np.where(nq >= 3, np.nanmean(Qs, 0), np.nan)
        Q2s = np.vstack([S['Q'][i], p['SILA']]); S['Q2'][i] = np.where(f_(Q2s).sum(0) == 2, np.nanmean(Q2s, 0), np.nan)
    return S


def porown(A_, B_, nazwa, wiersze):
    for h in (12, 36, 60):
        na, nb, d0, lo, hi = test(A_, B_, h); p1, p2 = polowy(A_, B_, h)
        wiersze.append({'grupa': nazwa, 'horyzont': f'{h} mies.', 'n': f'{na}/{nb}', 'różnica (pp)': f'{d0:+.1f} [{lo:+.1f}; {hi:+.1f}]', 'połowy': f'{p1:+.1f} / {p2:+.1f}',
                        'działa': 'tak' if h >= 36 and lo > 0 and p1 > 0 and p2 > 0 else ''})
        print(wiersze[-1], flush=True)


NAZ = {'FM': 'marża FCF', 'FL': 'FCF ÷ zobowiązania ogółem', 'G3': 'wzrost przychodów 3 l', 'ROCE': 'ROCE', 'SILA': 'Siła finansowa', 'NM': 'marża netto', 'DE': 'niskie D/E', 'NI1': 'wzrost zysku netto 1 r', 'Q': 'złożone Q (marża FCF, FCF/zobowiązania, wzrost, ROCE)', 'Q2': 'złożone Q2 (Q + Siła)'}
rowsT = []; SK = {}
for pn, POOL in (('PE (3 światła)', PE), ('PC (zarabia + bezpieczna)', PC)):
    S = skory(POOL); SK[pn] = S
    for n, nz_ in NAZ.items():
        v = S[n]; ok = POOL & f_(v)
        porown(ok & (v >= 2 / 3), ok & (v < 2 / 3), f'{pn}: {nz_} — górna 1/3 vs reszta', rowsT)
S0 = SPY.loc[pd.Period('2012-01', 'M'):DO]; S0 = S0 / S0.iloc[0]
cs, dds, s1_, s2_, rs = opis(S0)
rowsP = [{'portfel': 'SPY (S&P 500)', 'rocznie': f'{100 * cs:.1f} %', 'obsunięcie': f'{100 * dds:.0f} %', '2012–18': f'{100 * s1_:.1f} %', '2019–26': f'{100 * s2_:.1f} %', 'spółek': '—'}]


def dodaj(nm, M, klucz, n):
    s, lc, _ = portfel_k(M, klucz, n); c, dd, h1, h2, ro = opis(s)
    rowsP.append({'portfel': nm, 'rocznie': f'{100 * c:.1f} %', 'obsunięcie': f'{100 * dd:.0f} %', '2012–18': f'{100 * h1:.1f} %', '2019–26': f'{100 * h2:.1f} %', 'spółek': f'{np.mean(lc):.0f} (min {min(lc)})'}); print(rowsP[-1], flush=True)


dodaj('PC: cała pula, równe wagi', PC, np.where(PC, 1.0, np.nan), None)
S = SK['PC (zarabia + bezpieczna)']
for n in (5, 10):
    for q in ('Q', 'Q2', 'FM'):
        M = PC & f_(S[q]); dodaj(f'PC: top {n} wg {q}', M, np.where(M, S[q], np.nan), n)
dodaj('PE (3 światła): cała pula, równe wagi', PE, np.where(PE, 1.0, np.nan), None)
S = SK['PE (3 światła)']
for n in (5, 10):
    for q in ('Q', 'Q2'):
        M = PE & f_(S[q]); dodaj(f'PE: top {n} wg {q}', M, np.where(M, S[q], np.nan), n)
out = ['# Etap 126: ranking wewnątrz puli 3 świateł', '', 'Top 500 USA PIT bez wykluczonych sektorów, starty w styczniu 2012–2023; różnica median zwrotu (pp) górna 1/3 vs reszta puli.', '',
       '## 1. Testy miar rankingu', '', pd.DataFrame(rowsT).to_markdown(index=False), '', '## 2. Portfele (równe wagi, przegląd w styczniu, koszt 0,1 %), 2012-01 → 2026-09', '', pd.DataFrame(rowsP).to_markdown(index=False)]
open(os.path.join(HERE, 'wyniki', 'r151_etap126.md'), 'w').write('\n'.join(out) + '\n'); print('\n'.join(out[-14:]))
