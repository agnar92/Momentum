"""Etap 127: wartość + jakość + wzrost + momentum (opis InvestingPro). Protokół: etap 127."""
import os, pickle
HERE = os.path.dirname(os.path.abspath(__file__))
_s113 = open(os.path.join(HERE, 'r138_etap113.py')).read()
exec(_s113[:_s113.index("print('z DCF")])
_a = _s113.index("def portfel_k"); exec(_s113[_a:_s113.index("return s, liczba, sklady", _a) + len("return s, liczba, sklady")])
exec(_s113[_s113.index("POL = {"):_s113.index("D10 = ")])
rng = np.random.default_rng(127)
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


def pc(v, ok, hi=True):
    P = np.full(NS, np.nan); idx = np.flatnonzero(ok & f_(v))
    if len(idx) >= 6:
        r = pd.Series(v[idx]).rank(method='average').to_numpy(); p = (r - 0.5) / len(idx); P[idx] = p if hi else 1 - p
    return P


def pc_sek(v, ok, hi=True):
    P = pc(v, ok, hi)
    for s_ in set(SEKt[ok]):
        msk = ok & (SEKt == s_)
        if msk.sum() >= 6:
            Q = pc(v, msk, hi); P[msk & f_(Q)] = Q[msk & f_(Q)]
    return P


def sr(lst, n_min=1):
    A = np.vstack(lst); k = f_(A).sum(0); out = np.nanmean(np.where(f_(A), A, np.nan), 0)
    return np.where(k >= n_min, out, np.nan)


FAKT = {n: np.full((NT, NS), np.nan) for n in ('V', 'Q', 'G', 'M', 'R', 'W', 'J')}
for m in WSZ:
    i = im_[m]; ok = ELIG[i]
    if ok.sum() < 20: continue
    V = sr([pc_sek(X['pe'][i], ok, False), pc_sek(X['ps'][i], ok, False), pc_sek(X['fcf_yield'][i], ok), pc_sek(X['ksiegowa_rynkowa'][i], ok, False), pc_sek(X['ev_przych'][i], ok, False)], 2)
    Q = sr([pc(X['roce'][i], ok), pc(X['roe'][i], ok), pc(X['fcf_margin'][i], ok), pc(X['de'][i], ok, False), pc(X['qr'][i], ok)], 3)
    G = sr([pc(X['rev_cagr3'][i], ok), pc(X['rev_1y'][i], ok), pc(X['ni_1y'][i], ok)], 2)
    M_ = sr([pc(X['C6_mom12_1'][i], ok), pc(X['C6_mom6'][i], ok)], 1)
    R = sr([pc(X['zmiennosc_12m'][i], ok, False), pc(X['de'][i], ok, False)], 1)
    F = {'V': V, 'Q': Q, 'G': G, 'M': M_, 'R': R}
    for k_, v_ in F.items(): FAKT[k_][i] = v_
    W_ = np.vstack([V, Q, G, M_, R]); w = np.array([0.35, 0.25, 0.20, 0.15, 0.05])[:, None]
    k = f_(W_).sum(0); FAKT['W'][i] = np.where(k >= 3, np.nansum(np.where(f_(W_), W_ * w, 0), 0) / np.nansum(np.where(f_(W_), w, 0), 0), np.nan)
    J_ = np.vstack([Q, G, M_]); wj = np.array([0.6, 0.2, 0.2])[:, None]
    kj = f_(J_).sum(0); FAKT['J'][i] = np.where(kj >= 2, np.nansum(np.where(f_(J_), J_ * wj, 0), 0) / np.nansum(np.where(f_(J_), wj, 0), 0), np.nan)


def porown(A_, B_, nazwa, wiersze):
    for h in (12, 36, 60):
        na, nb, d0, lo, hi = test(A_, B_, h); p1, p2 = polowy(A_, B_, h)
        wiersze.append({'grupa': nazwa, 'horyzont': f'{h} mies.', 'n': f'{na}/{nb}', 'różnica (pp)': f'{d0:+.1f} [{lo:+.1f}; {hi:+.1f}]', 'połowy': f'{p1:+.1f} / {p2:+.1f}',
                        'działa': 'tak' if h >= 36 and lo > 0 and p1 > 0 and p2 > 0 else ''})
        print(wiersze[-1], flush=True)


rowsF = []
NAZ = {'V': 'wartość', 'Q': 'jakość', 'G': 'wzrost', 'M': 'momentum', 'R': 'ryzyko (niska zmienność, niski dług)', 'W': 'wynik łączny W (35/25/20/15/5)', 'J': 'wynik J (60 % jakość, 20 % wzrost, 20 % momentum)'}
for n, nz_ in NAZ.items():
    v = FAKT[n]; ok = ELIG & f_(v)
    G_ = np.zeros((NT, NS), bool)
    for m in WSZ:
        i = im_[m]; o = ok[i]
        if o.sum() >= 20: G_[i] = o & (v[i] >= np.nanquantile(v[i, o], 0.8))
    porown(G_ & ok, ok & ~G_, f'{nz_}: górna 1/5 vs reszta', rowsF)
S0 = SPY.loc[pd.Period('2012-01', 'M'):DO]; S0 = S0 / S0.iloc[0]
cs, dds, s1, s2, rs = opis(S0)
rowsP = [{'portfel': 'SPY (S&P 500)', 'rocznie': f'{100 * cs:.1f} %', 'obsunięcie': f'{100 * dds:.0f} %', '2012–18': f'{100 * s1:.1f} %', '2019–26': f'{100 * s2:.1f} %', 'bije SPY i zbiór w obu połowach': '—', 'spółek': '—'}]
sU, lU, _ = portfel_k(ELIG, np.where(ELIG, 0.0, np.nan), None)
cu, ddu, u1, u2, rou = opis(sU)
rowsP.append({'portfel': 'Równe wagi kwalifikowanych', 'rocznie': f'{100 * cu:.1f} %', 'obsunięcie': f'{100 * ddu:.0f} %', '2012–18': f'{100 * u1:.1f} %', '2019–26': f'{100 * u2:.1f} %', 'bije SPY i zbiór w obu połowach': '—', 'spółek': f'{np.mean(lU):.0f}'})


def dodaj(nm, M, klucz, n=20):
    s, lc, _ = portfel_k(M, klucz, n); c, dd, h1, h2, ro = opis(s)
    rowsP.append({'portfel': nm, 'rocznie': f'{100 * c:.1f} %', 'obsunięcie': f'{100 * dd:.0f} %', '2012–18': f'{100 * h1:.1f} %', '2019–26': f'{100 * h2:.1f} %',
                  'bije SPY i zbiór w obu połowach': 'tak' if (h1 > s1 and h2 > s2 and h1 > u1 and h2 > u2) else 'nie', 'spółek': f'{np.mean(lc):.0f} (min {min(lc)})'}); print(rowsP[-1], flush=True)


MED = np.full((NT, NS), np.nan)
for m in WSZ:
    i = im_[m]
    for s_ in set(SEKt[ELIG[i]]):
        msk = ELIG[i] & (SEKt == s_)
        if msk.sum() >= 3: MED[i, msk] = np.nanmedian(PE[i, msk])
HF = ELIG & f_(MED) & (PE < MED) & f_(X['fcf_yield']) & (X['fcf_yield'] > 0.05) & ((f_(X['rev_1y']) & (X['rev_1y'] > 0)) | (f_(X['ni_1y']) & (X['ni_1y'] > 0))) & (DE < 1) & f_(X['C6_mom12_1']) & (X['C6_mom12_1'] > 0)
print('HF w styczniu:', {m.year: int(HF[im_[m]].sum()) for m in WSZ}, flush=True)
for nm, M_, K_ in (('W: cały model (wartość 35 %, jakość 25 %, wzrost 20 %, momentum 15 %, ryzyko 5 %), top 20', ELIG & f_(FAKT['W']), FAKT['W']),
                   ('HF: prosta replika (filtry z artykułu), ranking wg W, do 20', HF & f_(FAKT['W']), FAKT['W']),
                   ('J: 60 % jakość + 20 % wzrost + 20 % momentum, top 20', ELIG & f_(FAKT['J']), FAKT['J']),
                   ('tylko jakość, top 20', ELIG & f_(FAKT['Q']), FAKT['Q']),
                   ('tylko wartość, top 20', ELIG & f_(FAKT['V']), FAKT['V'])):
    dodaj(nm, M_, np.where(M_, K_, np.nan))
out = ['# Etap 127: wartość + jakość + wzrost + momentum (opis InvestingPro)', '', 'Top 500 USA PIT bez wykluczonych sektorów, starty w styczniu 2012–2026; kwalifikacja: P/E > 0, marża FCF > 0, D/E < 2.', '',
       '## 1. Testy czynników (górna 1/5 vs reszta kwalifikowanych)', '', pd.DataFrame(rowsF).to_markdown(index=False), '', '## 2. Portfele równych wag (przegląd w styczniu, koszt 0,1 %), 2012-01 → 2026-09', '', pd.DataFrame(rowsP).to_markdown(index=False)]
open(os.path.join(HERE, 'wyniki', 'r152_etap127.md'), 'w').write('\n'.join(out) + '\n'); print('\n'.join(out[-9:]))
