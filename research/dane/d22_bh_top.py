"""Etap 136i (b): najlepsze reguły z d21 w wersji kup-i-trzymaj bez rebalansowania (zakup = konto ÷ liczba pozycji, brakujące środki z przycięcia tylko przy zakupach)."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
_s = open(os.path.join(HERE, 'd21_reverse_ttm.py')).read()
exec(_s[:_s.index("wyn = []")])
PX = np.full((len(TK), NM), np.nan)
for t in TK:
    if t in AD.columns:
        for mi, m in enumerate(MIES):
            if m in AD.index: PX[TI[t], mi] = AD.loc[m, t]
PX = pd.DataFrame(PX).ffill(axis=1).values
def bh(S, thr, basis, slack, koszt=0.001):
    n = np.zeros(K[0].shape, int)
    for i in S: n += (K[i] if i < 6 else k7(thr, basis)).astype(int)
    tot = len(S); cash = 1.0; q = np.zeros(len(TK)); A_hist = np.zeros(NM); npoz = np.zeros(NM, int); hold = np.zeros(len(TK), bool)
    for mi in range(NM):
        px = np.nan_to_num(PX[:, mi], nan=0.0); A = cash + (q * px).sum()
        nxt = ((n[:, mi] >= tot) | (hold & (n[:, mi] >= tot - slack))) & INU[:, mi] & (px > 0)
        for i in np.flatnonzero(hold & ~nxt): cash += q[i] * px[i] * (1 - koszt); q[i] = 0
        A = cash + (q * px).sum(); wej = np.flatnonzero(nxt & ~hold)
        if len(wej):
            n_po = int(nxt.sum()); cel = A / n_po; potrzeba = cel * len(wej)
            if potrzeba > cash:
                wart = (q * px).sum()
                if wart > 0:
                    f = min(1.0, (potrzeba - cash) / wart); sprz = q * f; cash += (sprz * px).sum() * (1 - koszt); q = q - sprz
            kw = min(cel, cash / len(wej))
            for i in wej: q[i] = kw * (1 - koszt) / px[i]; cash -= kw
        hold = nxt; A_hist[mi] = cash + (q * px).sum(); npoz[mi] = int(hold.sum())
    return A_hist, npoz
spy_lvl = np.array([SPY.get(m, np.nan) for m in MIES]); 
def opis(nazwa, S, thr, basis, slack):
    A, npz = bh(S, thr, basis, slack); a = A / A[0]
    r24 = (a[idx_dec24] ** (12 / idx_dec24) - 1) * 100; od = (a[-1] / a[idx_dec24] - 1) * 100; dd = (A / np.maximum.accumulate(A) - 1).min() * 100
    return dict(reguła=nazwa, od_XII2024=round(od, 1), rocznie_2012_24=round(r24, 1), obsunięcie=round(dd), śr_pozycji_2025_26=round(float(npz[idx_dec24:].mean()), 1), śr_pozycji_2012_24=round(float(npz[:idx_dec24].mean()), 1))
wiersze = []
for Dr, thr, basis, slack in (((), 1, 'g5', 0), ((), 1, 'g5', 1), ((2, 5), 1, 'g5', 0), ((2, 6), 1, 'g5', 0), ((5,), 1.5, 'g5', 0), ((5, 6), 1.5, 'g5', 0), ((2,), 1, 'g5', 0), ((5,), 1, 'g5', 0), ((), 1.5, 'g5', 0), ((), 2, 'g5', 0), ((), 2, 'g5', 1),
                              ((), 3, 'g5', 1), ((), 1, 'max(g1,g3,g5)', 1), ((5,), 2, 'g5', 1), ((5,), 3, 'g5', 1), ((4, 5), 1.5, 'g5', 1)):
    S = [i - 1 for i in range(1, 8) if i not in Dr]; nm = f'odrzucone {Dr or "–"}; PEG<{thr} ({basis}); trzymanie −{slack}'
    wiersze.append(opis(nm, S, thr, basis, slack)); print(wiersze[-1], flush=True)
T = pd.DataFrame(wiersze).sort_values('od_XII2024', ascending=False)
out = ['# Etap 136i (b): reguły w wersji kup-i-trzymaj bez rebalansowania (kryteria TTM)', '', f'SPY od XII 2024: {spy25:.1f} %; SPY 2012–24 rocznie: {spy24:.1f} %.', '', T.to_markdown(index=False)]
open('../wyniki/r171_etap136i_bh.md', 'w').write('\n'.join(out) + '\n'); print('KONIEC')
