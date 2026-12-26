"""Etap 130: wszystkie wskaźniki jakości vs zwrot 5-letni. Protokół: etap 130."""
import os, pickle
HERE = os.path.dirname(os.path.abspath(__file__))
_s113 = open(os.path.join(HERE, 'r138_etap113.py')).read()
exec(_s113[:_s113.index("print('z DCF")])                        # dane, SILA, J7, POT, EX[12/36/60], test, opis
exec(_s113[_s113.index("def portfel_k("):_s113.index("nz = lambda")])
rng = np.random.default_rng(130)
nz = lambda A_, v: np.nan_to_num(A_, nan=v)
WSZ = [pd.Period(f'{y}-01', 'M') for y in range(2012, 2027)]
ODK = [m for m in WSZ if m.year <= 2017]
SPR = {36: [m for m in WSZ if 2018 <= m.year <= 2023], 60: [m for m in WSZ if 2018 <= m.year <= 2021]}
# reguły Buffetta (etap 111) dla wszystkich styczni 2012–2026
_s111 = open(os.path.join(HERE, 'r136_etap111.py')).read()
_STARTY0 = STARTY; STARTY = WSZ
exec(_s111[_s111.index("S111 = json.load"):_s111.index("for n in N: print")])
STARTY = _STARTY0
f_ = np.isfinite
if 'CAP' not in dir(): CAP = pickle.load(open('/home/user/ndx/szer/cap.pkl', 'rb'))
# --- dodatkowe cechy z rocznych przepływów i bilansu ---
FCF4 = np.full((NT, NS), np.nan); FCFNI = np.full((NT, NS), np.nan); FL = np.full((NT, NS), np.nan); DA = np.full((NT, NS), np.nan); CFD = np.full((NT, NS), np.nan)
ICV = np.full((NT, NS), np.nan); CAPOCF = np.full((NT, NS), np.nan); SKUP = np.full((NT, NS), np.nan); DYWF = np.full((NT, NS), np.nan); ODS = np.full((NT, NS), np.nan)
for j in range(NS):
    k = kod[j]
    if k not in cache or k not in ROK: continue
    sq, R_, s1 = cache[k], ROK[k], S111.get(k) or {}
    zob, pas = inst(s1.get('zob')), inst(s1.get('pasywa')); ods_r = rocz(s1.get('ods'))
    for m in WSZ:
        i = im_[m]
        if not UNI[i, j]: continue
        t = m.to_timestamp(how='end')
        fa = [z for z in R_['fc'] if z[3] <= t]
        if not fa or (t - fa[-1][0]).days > 450: continue
        e0, ocf0, cx0, _ = fa[-1]
        if len(fa) >= 4: FCF4[i, j] = float(all((z[1] - z[2]) > 0 for z in fa[-4:]))
        zn = [z for z in (sq.get('ni_a') or []) if z[2] <= t]
        if zn and (t - zn[-1][0]).days <= 450 and zn[-1][1] and zn[-1][1] > 0 and abs((e0 - zn[-1][0]).days) <= 60: FCFNI[i, j] = (ocf0 - cx0) / zn[-1][1]
        db = dlug(sq['b'], t, e0, k) if sq.get('b') else None
        av = sq['as'].przy(t, e0) if 'as' in sq else None
        eq = sq['eq'].przy(t, e0) if 'eq' in sq else None
        lb = zob.przy(t, e0) if zob else None
        if lb is None and pas and eq is not None:
            p_ = pas.przy(t, e0); lb = p_ - eq if p_ is not None else None
        if lb and lb > 0: FL[i, j] = (ocf0 - cx0) / lb
        if db is not None and av and av > 0: DA[i, j] = db / av
        if db is not None: CFD[i, j] = (ocf0 / db if ocf0 > 0 else 0.0) if db > 0 else (99.0 if ocf0 > 0 else 0.0)
        if ocf0 > 0: CAPOCF[i, j] = cx0 / ocf0
        op = sq['opinc'].przy(t, e0) if 'opinc' in sq else None
        iv = przy_rok(ods_r, e0, t)
        if iv is None and db is not None and db <= 0: iv = 0.0
        if op is not None and iv is not None: ICV[i, j] = 99.0 if iv == 0 else op / abs(iv); ODS[i, j] = (abs(iv) / op) if op > 0 else np.nan
        cp = CAP[k].get(m) if k in CAP.columns else None
        sk, em, dv = przy_rok(R_['skup'], e0, t), przy_rok(R_['emis'], e0, t), przy_rok(R_['dyw'], e0, t)
        if cp and f_(cp) and cp > 0 and (sk is not None or em is not None) and R_['skup']: SKUP[i, j] = ((sk or 0) - (em or 0)) / cp
        DYWF[i, j] = 1.0 if dv and dv > 0 else 0.0
DEp = np.where(nz(X['de'], -1) >= 0, X['de'], np.nan)
CAPNI = F['capex_ni']; SGAGP = F['sga_gp']
BUF8 = nz(F['gm2'], 0) + nz(F['nm2'], 0) + nz(F['eps9'], 0) + nz(F['de_adj'], 0) + nz(F['ods'], 0) + nz(F['dlug_ni'], 0) + (nz(CAPNI, 9) < 0.25) + (nz(SGAGP, 9) < 0.3)
BUF8 = np.where(f_(F['nm2']) | f_(F['gm2']), BUF8.astype(float), np.nan)
PIO = np.full((NT, NS), np.nan)
tests = [X['roa'] > 0, FCFNI >= 0, X['d_roe_3l'] > 0, FCFNI >= 1, X['akcje_1r'] <= 0.01, X['d_gm_3l'] > 0, X['d_om_3l'] > 0, X['current_ratio'] >= 1.0]
znane = [f_(X['roa']), f_(FCFNI), f_(X['d_roe_3l']), f_(FCFNI), f_(X['akcje_1r']), f_(X['d_gm_3l']), f_(X['d_om_3l']), f_(X['current_ratio'])]
zn = sum(z.astype(int) for z in znane); PIO = np.where(zn >= 5, sum(np.where(z, t_, False).astype(int) for z, t_ in zip(znane, tests)) / np.maximum(zn, 1) * 8, np.nan)

def pm(A_, k):
    Pm = np.full((NT, NS), np.nan)
    for m in WSZ:
        i = im_[m]; ok = UNI[i] & f_(A_[i])
        if ok.sum() >= 20:
            r = pd.Series((A_ * k)[i, ok]).rank(method='average').to_numpy(); Pm[i, ok] = (r - 0.5) / ok.sum()
    return Pm
CAND = {'marża brutto': (X['gm'], 1), 'marża operacyjna': (X['om'], 1), 'marża netto': (X['nm'], 1), 'marża FCF': (X['fcf_margin'], 1), 'gotówka netto ÷ kapitalizacja': (X['net_cash_mc'], 1),
        'SG&A ÷ zysk brutto': (SGAGP, -1), 'capex ÷ zysk': (CAPNI, -1), 'dług LT ÷ zysk': (F['dlug_ni'], 1), 'lata przychodów > 10 %': (X['rev_lata_10'], 1), 'zmiana akcji 3 l': (X['C3_akcje_3l'], 1),
        'wzrost kapitału 3 l (mniej = lepiej)': (X['kapital_3l'], -1), 'quick ratio': (X['qr'], 1), 'ROE': (X['roe'], 1), 'ROCE': (X['roce'], 1), 'D/E': (DEp, -1), 'capex ÷ przychody': (X['capex_przych'], -1)}
PC = {n: pm(a, k) for n, (a, k) in CAND.items()}
LAT = [m for m in WSZ if m <= KON[60]]
D = [m for m in LAT if m.year <= 2016]; Hh = [m for m in LAT if m.year >= 2017]
def icm(Pm, lata):
    w = []
    for m in lata:
        i = im_[m]; ok = UNI[i] & f_(Pm[i]) & f_(FW[60][i])
        if ok.sum() >= 25: w.append(pd.Series(Pm[i, ok]).corr(pd.Series(FW[60][i, ok]), method='spearman'))
    return w
wyb = []
for n, Pm in PC.items():
    ic_d = np.mean(icm(Pm, D)); print(f'{n}: IC odkrywanie 2012–16 {ic_d:+.3f}', flush=True)
    if ic_d >= 0.10: wyb.append(n)
print('WYBRANE:', wyb, flush=True)
def score(nazwy):
    ST = np.stack([PC[n] for n in nazwy]); return np.where(f_(ST).sum(0) >= 2, (np.nansum(ST, 0) + 0.5 * (len(nazwy) - f_(ST).sum(0))) / len(nazwy), np.nan)
SC_NOWY = score(wyb)
SIL = np.where(f_(SILA), SILA / 10, np.nan)
SIL_P = pm(np.where(f_(SILA), SILA, np.nan), 1)
OBEC = np.where(f_(SIL_P) , (SIL_P * 14 + np.nan_to_num(pm(SGAGP, -1), nan=0.5) + np.nan_to_num(pm(CAPNI, -1), nan=0.5)) / 16, np.nan)
def raport(nazwa, Sc):
    out = {}
    for lbl, lata in (('odkrywanie 2012–16', D), ('holdout 2017–21', Hh), ('wszystko', LAT)):
        w = icm(Sc, lata); sp = []; t20 = []
        for m in lata:
            i = im_[m]; ok = UNI[i] & f_(Sc[i]) & f_(EX[60][i])
            if ok.sum() >= 25:
                q = np.quantile(Sc[i, ok], 0.8); sp.append(100 * (np.median(EX[60][i, ok & (Sc[i] >= q)]) - np.median(EX[60][i, ok & (Sc[i] < q)])))
                idx = np.where(ok)[0]; top = idx[np.argsort(-Sc[i, idx])[:20]]; t20.append(100 * (np.nanmean(FW[60][i, top]) - np.nanmean(FW[60][i, idx])))
        out[lbl] = f'IC {np.mean(w):+.3f}, góra 1/5 − reszta {np.mean(sp):+.1f} pp, top 20 − średnia {np.mean(t20):+.1f} pp (zwrot 5 l)'
    return out
wynik = {'NOWY (' + ', '.join(wyb) + ')': raport('n', SC_NOWY), 'OBECNA Ogólna (Siła + SG&A + capex)': raport('o', OBEC), 'Siła': raport('s', SIL_P)}
lines = ['# Etap 131: scoring z cech o mocnym IC', '']
for k, v in wynik.items():
    lines.append(f'## {k}'); lines += [f'- {a}: {b}' for a, b in v.items()]; lines.append('')
for l in lines: print(l)
open(os.path.join(HERE, 'wyniki', 'r156_etap131.md'), 'w').write('\n'.join(lines) + '\n'); print('KONIEC')
