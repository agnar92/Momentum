"""Etap 138: momentum z opcjami (ceny opcji modelowane Black-Scholesem ze zmiennością realizowaną × mnożnik, koszt s). Protokół: etap 138."""
import os
from scipy.stats import norm
HERE = os.path.dirname(os.path.abspath(__file__))
_s = open(os.path.join(HERE, 'd21_reverse_ttm.py')).read()
exec(_s[:_s.index("_c = pd.read_csv")])   # K, PE, G1, G3, G5, INU, RET, AD, MIES, TK, TI, UT, U ...
_c = pd.read_csv('spy_miesieczne.csv', index_col=0); SPY = pd.Series(_c.iloc[:, 0].values, index=[pd.Period(x, 'M') for x in _c.index])
rng = np.random.default_rng(138)
# macierz cen skorygowanych [ticker, miesiąc]
PXd = AD.reindex(columns=TK).reindex(MIES)
PX = PXd.values.T                      # (tickers, NM)
NM = PX.shape[1]
LR = np.log(PX[:, 1:] / PX[:, :-1]); LR = np.concatenate([np.full((len(TK), 1), np.nan), LR], axis=1)   # log-zwrot miesiąca mi względem mi-1
VOL = np.full(PX.shape, np.nan)
for mi in range(12, NM):
    seg = LR[:, mi - 11:mi + 1]; ok = np.isfinite(seg).sum(1) >= 10; VOL[ok, mi] = np.nanstd(seg[ok], axis=1, ddof=1) * np.sqrt(12)
MOM = np.full(PX.shape, np.nan)
for mi in range(12, NM): MOM[:, mi] = PX[:, mi - 1] / PX[:, mi - 12] - 1
# jakość Q (z cech rocznych): górne 40 % w danym roku
X = pd.read_parquet('cechy.parquet'); CE = {'sga_gp': -1, 'fcf_m': 1, 'nm': 1, 'gm': 1, 'nc_mc': 1, 'capex_ni': -1}
for c, k in CE.items(): X['p_' + c] = X.groupby('rok')[c].rank(pct=True) if k == 1 else 1 - X.groupby('rok')[c].rank(pct=True)
pc = ['p_' + c for c in CE]; X['n'] = X[pc].notna().sum(1); X['Q'] = np.where(X['n'] >= 3, (X[pc].sum(1) + 0.5 * (len(pc) - X['n'])) / len(pc), np.nan)
QOK = np.zeros(PX.shape, bool)
for y, g in X.groupby('rok'):
    thr = g.Q.quantile(0.6); good = set(g[g.Q >= thr].t)
    for mi, m in enumerate(MIES):
        if m.year == y:
            for t in good:
                if t in TI: QOK[TI[t], mi] = True
PEG = np.full(PX.shape, np.nan); okp = np.isfinite(PE) & np.isfinite(G5) & (G5 > 0); PEG[okp] = PE[okp] / (100 * G5[okp])
def bs_call(sig, T, k, r=0.02):
    d1 = (np.log(1 / k) + (r + 0.5 * sig ** 2) * T) / (sig * np.sqrt(T)); d2 = d1 - sig * np.sqrt(T)
    return norm.cdf(d1) - k * np.exp(-r * T) * norm.cdf(d2)
def kandydaci(mi, wariant):
    base = INU[:, mi] & np.isfinite(MOM[:, mi]) & np.isfinite(VOL[:, mi]) & np.isfinite(PX[:, mi])
    if wariant == 'B': base &= QOK[:, mi]
    if wariant == 'C': base &= np.isfinite(PEG[:, mi]) & (PEG[:, mi] < 2) & (PEG[:, mi] > 0)
    return base
def wybor(mi, wariant, n=10):
    base = kandydaci(mi, wariant); idx = np.flatnonzero(base)
    if len(idx) < n: return np.array([], int)
    if wariant in ('A', 'B', 'C'): return idx[np.argsort(-MOM[idx, mi])[:n]]
    if wariant == 'D': return rng.choice(idx, n, replace=False)
    return idx   # E: wszystkie
def wyniki_opcji(wariant, h, k, m, s):
    out = []; liczby = []
    for mi in range(12, NM - h):
        ids = wybor(mi, wariant)
        if len(ids) == 0: continue
        T = h / 12; sig = VOL[ids, mi] * m; prem = bs_call(sig, T, k) * (1 + s); R = PX[ids, mi + h] / PX[ids, mi] - 1
        ok = np.isfinite(R) & np.isfinite(prem) & (prem > 1e-4)
        if ok.sum() == 0: continue
        pay = np.maximum(R[ok] - (k - 1), 0); out.append((mi, float(np.mean(pay / prem[ok] - 1)), float(np.mean(pay <= 0)), float(np.mean(prem[ok] / (1 + s)))))
    return out
def akcje(wariant, h):
    out = []
    for mi in range(12, NM - h):
        ids = wybor(mi, wariant)
        if len(ids) == 0: continue
        R = PX[ids, mi + h] / PX[ids, mi] - 1; R = R[np.isfinite(R)]
        if len(R): out.append((mi, float(np.mean(R))))
    return out
def krzywa(seria, f, h):
    """udział f konta w koszyku opcji kupowanych co miesiąc (przy h > 1 okna nakładają się: udział f/h na okno), reszta w gotówce 0 %"""
    w = 1.0; wart = {}; r = {mi: x for mi, x, *_ in seria}
    kap = np.ones(NM)
    for mi in range(13, NM):
        dz = (f / h) * np.sum([r.get(mi - h + j - j, 0) for j in [0]])  # uproszczenie poniżej
    return None
def metr(seria, h, f):
    """wynik miesięczny konta: udział f w koszyku wygasającym w danym miesiącu (zakupiony h miesięcy wcześniej), przy h=3 zakupy co miesiąc po f/3"""
    r = {mi + h: x for mi, x, *_ in seria}; mm = sorted(r)
    rm = np.array([f / h * r[k] if h > 1 else f * r[k] for k in mm]); rm = np.maximum(rm, -1.0)
    s = np.cumprod(1 + rm); n = len(rm); cagr = s[-1] ** (12 / n) - 1; dd = (s / np.maximum.accumulate(s) - 1).min(); return cagr, dd
rows = []
for wariant, nm in (('A', 'momentum top 10'), ('B', 'momentum top 10 w górnych 40 % jakości'), ('C', 'momentum top 10 z PEG < 2'), ('D', 'kontrola: 10 losowych'), ('E', 'kontrola: wszystkie spółki')):
    for h in (1, 3):
        for k, kn in ((1.0, 'ATM'), (1.05, 'OTM +5 %')):
            ser = wyniki_opcji(wariant, h, k, 1.15, 0.05)
            if not ser: continue
            sr = np.array([x for _, x, *_ in ser]); wygasa = np.mean([w for *_, w, _ in ser]); prem = np.mean([p for *_, p in ser])
            c5, d5 = metr(ser, h, 0.05); c10, d10 = metr(ser, h, 0.10)
            rows.append({'wybór': nm, 'termin (mies.)': h, 'strike': kn, 'średnia premia (% ceny)': round(100 * prem, 1), 'średni wynik na 1 zł premii': f'{100 * sr.mean():+.0f} %', 'miesięcy z zyskiem': f'{100 * (sr > 0).mean():.0f} %', 'wygasa bez wartości': f'{100 * wygasa:.0f} %',
                         'najgorszy miesiąc': f'{100 * sr.min():+.0f} %', 'konto 5 % w opcjach: rocznie / DD': f'{100 * c5:+.1f} % / {100 * d5:.0f} %', 'konto 10 %: rocznie / DD': f'{100 * c10:+.1f} % / {100 * d10:.0f} %'}); print(rows[-1], flush=True)
T = pd.DataFrame(rows)
ak = []
for wariant, nm in (('A', 'momentum top 10'), ('B', 'momentum top 10 w górnych 40 % jakości'), ('C', 'momentum top 10 z PEG < 2'), ('E', 'wszystkie spółki')):
    s_ = akcje(wariant, 1); r_ = np.array([x for _, x in s_]); c = np.prod(1 + r_) ** (12 / len(r_)) - 1; dd = (np.cumprod(1 + r_) / np.maximum.accumulate(np.cumprod(1 + r_)) - 1).min()
    ak.append({'akcje (przestawianie co miesiąc)': nm, 'rocznie': f'{100 * c:.1f} %', 'obsunięcie': f'{100 * dd:.0f} %', 'średni miesiąc': f'{100 * r_.mean():+.2f} %', 'miesięcy z zyskiem': f'{100 * (r_ > 0).mean():.0f} %'})
Ak = pd.DataFrame(ak); print(Ak.to_string(), flush=True)
# wrażliwość: wariant A, call ATM 1 mies., m i s
sens = []
for m in (1.0, 1.15, 1.3):
    for s in (0.0, 0.03, 0.08):
        ser = wyniki_opcji('A', 1, 1.0, m, s); sr = np.array([x for _, x, *_ in ser]); sens.append({'mnożnik zmienności implikowanej': m, 'narzut kosztu s': f'{100 * s:.0f} %', 'średni wynik na 1 zł premii': f'{100 * sr.mean():+.0f} %', 'miesięcy z zyskiem': f'{100 * (sr > 0).mean():.0f} %'})
Se = pd.DataFrame(sens); print(Se.to_string(), flush=True)
sp = SPY.reindex(MIES).dropna(); sp_r = sp.pct_change().dropna(); sp_cagr = (1 + sp_r).prod() ** (12 / len(sp_r)) - 1
out = ['# Etap 138: momentum z użyciem opcji (ceny opcji modelowane)', '', f'Top 500 spółek 10-K bez wykluczonych sektorów, sygnał na koniec miesiąca 2013-01 … 2026-10, opcje kupione po modelowanej cenie (Black-Scholes, zmienność realizowana 12 mies. × 1,15, narzut kosztu 5 %), wypłata z cen miesięcznych. SPY w tym okresie: {100 * sp_cagr:.1f} % rocznie.', '',
       '## Opcje call (kupno)', '', T.to_markdown(index=False), '', '## Te same wybory, ale kupno samych akcji', '', Ak.to_markdown(index=False), '', '## Wrażliwość (momentum top 10, call ATM 1 mies.)', '', Se.to_markdown(index=False)]
open('../wyniki/r174_etap138.md', 'w').write('\n'.join(out) + '\n'); print('KONIEC')
