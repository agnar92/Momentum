"""Etap 129: czynniki w ostatnich 10 latach. Protokół: etap 129."""
import os, pickle
HERE = os.path.dirname(os.path.abspath(__file__))
_s113 = open(os.path.join(HERE, 'r138_etap113.py')).read()
exec(_s113[:_s113.index("print('z DCF")])
_a = _s113.index("def portfel_k"); exec(_s113[_a:_s113.index("return s, liczba, sklady", _a) + len("return s, liczba, sklady")])
exec(_s113[_s113.index("POL = {"):_s113.index("D10 = ")])
rng = np.random.default_rng(129)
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
    V = sr([pc_sek(X['pe'][i], ok, False), pc_sek(X['ps'][i], ok, False), pc_sek(X['fcf_yield'][i], ok), pc_sek(X['ksiegowa_rynkowa'][i], ok), pc_sek(X['ev_przych'][i], ok, False)], 2)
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


STARTY = [pd.Period(f'{y}-01', 'M') for y in range(2016, 2024)]
for h_ in (12, 36):
    pass
POCZ = pd.Period('2016-01', 'M')
EXTRA = {'marża FCF': X['fcf_margin'], 'wzrost przychodów 3 l': X['rev_cagr3'], 'ROCE': X['roce'], 'niska zmienność': -X['zmiennosc_12m']}
CAPX = X['log_kap']
for n_, v_ in EXTRA.items():
    FAKT[n_] = np.full((NT, NS), np.nan)
    for m in WSZ:
        i = im_[m]; ok = ELIG[i]
        if ok.sum() >= 20: FAKT[n_][i] = pc(v_[i], ok)
FAKT['mała kapitalizacja'] = np.full((NT, NS), np.nan)
for m in WSZ:
    i = im_[m]; ok = ELIG[i]
    if ok.sum() >= 20: FAKT['mała kapitalizacja'][i] = pc(CAPX[i], ok, False)
NAZ = {'V': 'wartość', 'Q': 'jakość', 'G': 'wzrost', 'M': 'momentum', 'R': 'ryzyko (niska zmienność + niski dług)', 'marża FCF': 'marża FCF', 'wzrost przychodów 3 l': 'wzrost przychodów 3 l', 'ROCE': 'ROCE', 'niska zmienność': 'niska zmienność', 'mała kapitalizacja': 'mała kapitalizacja'}
rowsF = []
for n, nz_ in NAZ.items():
    v = FAKT[n]; ok = ELIG & f_(v)
    G_ = np.zeros((NT, NS), bool)
    for m in WSZ:
        i = im_[m]; o = ok[i]
        if o.sum() >= 20: G_[i] = o & (v[i] >= np.nanquantile(v[i, o], 0.8))
    for h in (12, 36):
        na, nb, d0, lo, hi = test(G_ & ok, ok & ~G_, h)
        rowsF.append({'czynnik': nz_, 'horyzont': f'{h} mies.', 'n': f'{na}/{nb}', 'różnica (pp)': f'{d0:+.1f} [{lo:+.1f}; {hi:+.1f}]', 'istotna': 'tak' if lo > 0 else ('ujemna' if hi < 0 else '')})
        print(rowsF[-1], flush=True)
def cagr(s, a, b=None):
    x = s.loc[a:b] if b else s.loc[a:]
    return (x.iloc[-1] / x.iloc[0]) ** (12 / (len(x) - 1)) - 1
def dd(s, a):
    x = s.loc[a:]; return float((x / x.cummax() - 1).min())
S0 = SPY.loc[pd.Period('2012-01', 'M'):DO]; S0 = S0 / S0.iloc[0]
rowsP = [{'portfel': 'SPY (S&P 500)', 'rocznie 2016–26': f'{100 * cagr(S0, POCZ):.1f} %', '2016–20': f'{100 * cagr(S0, POCZ, pd.Period("2021-01", "M")):.1f} %', '2021–26': f'{100 * cagr(S0, pd.Period("2021-01", "M")):.1f} %', 'obsunięcie': f'{100 * dd(S0, POCZ):.0f} %', 'spółek': '—'}]
sU, lU, _ = portfel_k(ELIG, np.where(ELIG, 0.0, np.nan), None)
rowsP.append({'portfel': 'Równe wagi kwalifikowanych', 'rocznie 2016–26': f'{100 * cagr(sU, POCZ):.1f} %', '2016–20': f'{100 * cagr(sU, POCZ, pd.Period("2021-01", "M")):.1f} %', '2021–26': f'{100 * cagr(sU, pd.Period("2021-01", "M")):.1f} %', 'obsunięcie': f'{100 * dd(sU, POCZ):.0f} %', 'spółek': f'{np.mean(lU):.0f}'})
for n, nz_ in NAZ.items():
    M_ = ELIG & f_(FAKT[n]); s, lc, _ = portfel_k(M_, np.where(M_, FAKT[n], np.nan), 20)
    rowsP.append({'portfel': f'top 20: {nz_}', 'rocznie 2016–26': f'{100 * cagr(s, POCZ):.1f} %', '2016–20': f'{100 * cagr(s, POCZ, pd.Period("2021-01", "M")):.1f} %', '2021–26': f'{100 * cagr(s, pd.Period("2021-01", "M")):.1f} %', 'obsunięcie': f'{100 * dd(s, POCZ):.0f} %', 'spółek': f'{np.mean(lc):.0f}'})
    print(rowsP[-1], flush=True)
out = ['# Etap 129: który czynnik działał w ostatnich 10 latach', '', 'Top 500 USA PIT bez wykluczonych sektorów; kwalifikacja: P/E > 0, marża FCF > 0, D/E < 2.', '',
       '## 1. Testy czynników: górna 1/5 vs reszta (starty w styczniu 2016–2023)', '', pd.DataFrame(rowsF).to_markdown(index=False), '', '## 2. Portfele top 20 równych wag (przegląd w styczniu), 2016-01 → 2026-09', '', pd.DataFrame(rowsP).to_markdown(index=False)]
open(os.path.join(HERE, 'wyniki', 'r154_etap129.md'), 'w').write('\n'.join(out) + '\n'); print('\n'.join(out[-14:]))
