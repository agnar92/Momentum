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
KAT = {
 'marże i trend marż': {'marża brutto': (X['gm'], 1), 'marża operacyjna': (X['om'], 1), 'marża netto': (X['nm'], 1), 'marża FCF': (X['fcf_margin'], 1), 'marża brutto (C5)': (X['C5_gm'], 1), 'zmiana marży brutto 3 l': (X['d_gm_3l'], 1),
                        'zmiana marży operacyjnej 1 r': (X['d_om_1r'], 1), 'zmiana marży operacyjnej 3 l': (X['d_om_3l'], 1), 'stabilność marży brutto (C5b)': (X['C5b_gm_zm'], 1)},
 'zwroty z kapitału': {'ROE': (X['roe'], 1), 'ROA': (X['roa'], 1), 'ROCE': (X['roce'], 1), 'lata wysokiego ROIC': (X['C2_lata_roic'], 1), 'zmiana ROE 3 l': (X['d_roe_3l'], 1), 'zysk brutto ÷ aktywa': (X['zb_aktywa'], 1)},
 'jakość przepływów': {'FCF ÷ zysk (C4)': (X['C4_fcf_zysk'], 1), 'FCF ÷ zysk netto roczny': (FCFNI, 1), 'FCF dodatni 4 lata': (FCF4, 1), 'accruals (niższe = lepiej)': (X['narosty'], 1), 'capex ÷ przychody': (X['capex_przych'], -1),
                       'capex ÷ przepływy operacyjne': (CAPOCF, -1), 'capex ÷ zysk (Buffett)': (CAPNI, -1), 'przepływy operacyjne ÷ dług': (CFD, 1)},
 'bilans': {'D/E': (DEp, -1), 'dług ÷ aktywa': (DA, -1), 'current ratio': (X['current_ratio'], 1), 'quick ratio': (X['qr'], 1), 'gotówka netto ÷ kapitalizacja': (X['net_cash_mc'], 1), 'gotówka ÷ aktywa': (X['gotowka_aktywa'], 1),
            'FCF ÷ zobowiązania ogółem': (FL, 1), 'pokrycie odsetek': (ICV, 1), 'odsetki ÷ zysk operacyjny': (ODS, -1), 'dług długoterminowy ≤ 4× zysk (Buffett)': (F['dlug_ni'], 1), 'skorygowany D/E < 0,8 (Buffett)': (F['de_adj'], 1)},
 'stabilność i wzrost jakościowy': {'lata przychodów > 10 %': (X['rev_lata_10'], 1), 'lata wzrostu zysku': (X['C1_lata_zysk'], 1), 'najgorszy rok przychodów': (X['najgorszy_rok_przych'], 1), 'zmienność wzrostu przychodów': (X['zm_wzrostu_przych'], -1),
                                    'zmienność zysku': (X['zm_zysku'], -1), 'spadek przychodów 5 l': (X['spadek_przych_5l'], -1), 'EPS rośnie 4 z 5 lat (Buffett)': (F['eps4'], 1), 'EPS rośnie 9 z 10 lat (Buffett)': (F['eps9'], 1),
                                    'dźwignia operacyjna': (X['dzwignia_oper'], 1), 'wzrost przychodów 1 r': (X['rev_1y'], 1), 'wzrost przychodów 3 l': (X['rev_cagr3'], 1), 'wzrost przychodów 5 l': (X['rev_cagr5'], 1),
                                    'wzrost zysku 1 r': (X['ni_1y'], 1), 'wzrost zysku 3 l': (X['zysk_3l'], 1), 'wzrost zysku 5 l': (X['ni_5y'], 1), 'przyspieszenie przychodów': (X['przysp_przych'], 1), 'przyspieszenie zysku': (X['przysp_zysku'], 1)},
 'efektywność': {'zapasy ÷ przychody': (X['zapasy_vs_przych'], -1), 'wzrost aktywów 1 r': (X['aktywa_1r'], -1), 'wzrost kapitału 3 l': (X['kapital_3l'], 1)},
 'akcjonariusz': {'zmiana liczby akcji 1 r (mniej = lepiej)': (X['akcje_1r'], -1), 'zmiana liczby akcji 3 l (jak Siła)': (X['C3_akcje_3l'], 1), 'skup netto ÷ kapitalizacja': (SKUP, 1), 'dywidenda płacona': (DYWF, 1)},
 'reguły Buffetta': {'marża brutto > 40 %': (F['gm2'], 1), 'marża netto > 20 %': (F['nm2'], 1), 'odsetki < 15 % zysku operacyjnego': (F['ods'], 1), 'SG&A ÷ zysk brutto': (SGAGP, -1), 'liczba spełnionych reguł Buffetta (z 8)': (BUF8, 1)},
 'złożone': {'Siła finansowa': (SILA, 1), 'Jakość 7/7 (liczba kryteriów)': (J7.astype(float), 1), 'F-score Piotroskiego (przybl., z 8 testów)': (PIO, 1)},
 'cenowe (kontrolnie)': {'niska zmienność ceny 12 m': (X['zmiennosc_12m'], -1), 'mała kapitalizacja': (X['log_kap'], -1)}}
LAT = [m for m in WSZ if m <= KON[60]]
H1 = [m for m in LAT if m.year <= 2016]; H2 = [m for m in LAT if m.year >= 2017]
POOL = np.nan_to_num(SILA, nan=0) >= 6


def ic_lat(Pm, lata, maska=None):
    w = []
    for m in lata:
        i = im_[m]; ok = UNI[i] & f_(Pm[i]) & f_(FW[60][i]) & (maska[i] if maska is not None else True)
        if ok.sum() >= 25: w.append(pd.Series(Pm[i, ok]).corr(pd.Series(FW[60][i, ok]), method='spearman'))
    return w


def spread(Pm, lata):
    w = []
    for m in lata:
        i = im_[m]; ok = UNI[i] & f_(Pm[i]) & f_(EX[60][i])
        if ok.sum() >= 25:
            q = np.quantile(Pm[i, ok], [0.2, 0.8]); hi_ = EX[60][i, ok & (Pm[i] >= q[1])]; lo_ = EX[60][i, ok & (Pm[i] <= q[0])]
            if len(hi_) >= 5 and len(lo_) >= 5: w.append(100 * (np.median(hi_) - np.median(lo_)))
    return w


def ci_m(w):
    if len(w) < 4: return (np.nan, np.nan)
    bs = [np.mean(rng.choice(w, len(w))) for _ in range(3000)]
    return tuple(np.percentile(bs, [2.5, 97.5]))


wiersze = []
for kat, d in KAT.items():
    for nm, (A_, k) in d.items():
        A2 = np.where(f_(A_), A_ * k, np.nan)
        w = ic_lat(A2, LAT); sp = spread(A2, LAT)
        if len(w) < 4: wiersze.append({'kategoria': kat, 'cecha': nm, 'obs. (śr. spółek)': 0, 'IC': np.nan, 'IC 95 %': '–', 'IC 2012–16': np.nan, 'IC 2017–21': np.nan, 'góra − dół 1/5 (pp)': np.nan, 'IC przy Sile ≥ 6': np.nan, 'werdykt': 'za mało danych'}); continue
        lo, hi = ci_m(w); lo2, hi2 = ci_m(sp)
        w1, w2 = ic_lat(A2, H1), ic_lat(A2, H2); wp = ic_lat(A2, LAT, POOL)
        nobs = np.mean([np.isfinite(A2[im_[m]]).sum() for m in LAT])
        wd = 'potwierdzona' if lo > 0 and w1 and w2 and np.mean(w1) > 0 and np.mean(w2) > 0 and lo2 > 0 else ('odwrotna' if hi < 0 and w1 and w2 and np.mean(w1) < 0 and np.mean(w2) < 0 else ('częściowo' if lo > 0 or lo2 > 0 else 'brak'))
        wiersze.append({'kategoria': kat, 'cecha': nm, 'obs. (śr. spółek)': int(nobs), 'IC': round(float(np.mean(w)), 3), 'IC 95 %': f'[{lo:+.3f}; {hi:+.3f}]', 'IC 2012–16': round(float(np.mean(w1)), 3) if w1 else np.nan,
                        'IC 2017–21': round(float(np.mean(w2)), 3) if w2 else np.nan, 'góra − dół 1/5 (pp)': round(float(np.mean(sp)), 1) if sp else np.nan, 'IC przy Sile ≥ 6': round(float(np.mean(wp)), 3) if wp else np.nan, 'werdykt': wd})
        print(wiersze[-1], flush=True)
T = pd.DataFrame(wiersze)
TS = T.sort_values('IC', ascending=False)
POT = [r['cecha'] for r in wiersze if r['werdykt'] == 'potwierdzona' and r['kategoria'] != 'cenowe (kontrolnie)' and r['kategoria'] != 'złożone']
print('potwierdzone (bez złożonych i cenowych):', POT, flush=True)
# złożone ze wszystkich potwierdzonych: średni percentyl
def percentyl_cechy(A_, k):
    Pm = np.full((NT, NS), np.nan)
    for m in WSZ:
        i = im_[m]; ok = UNI[i] & f_(A_[i])
        if ok.sum() >= 20:
            r = pd.Series((A_ * k)[i, ok]).rank(method='average').to_numpy(); Pm[i, ok] = (r - 0.5) / ok.sum()
    return Pm
wszystkie = {nm: (A_, k) for kat, d in KAT.items() for nm, (A_, k) in d.items() if nm in POT}
if wszystkie:
    ST = np.stack([percentyl_cechy(A_, k) for A_, k in wszystkie.values()]); KOMP = np.where(f_(ST).sum(0) >= max(3, len(wszystkie) // 3), np.nanmean(ST, 0), np.nan)
    wk = ic_lat(KOMP, LAT); lok, hik = ci_m(wk); spk = spread(KOMP, LAT)
    komp_wiersz = f'Złożony wynik ze wszystkich potwierdzonych ({len(wszystkie)} cech): IC {np.mean(wk):+.3f} [{lok:+.3f}; {hik:+.3f}], 2012–16 {np.mean(ic_lat(KOMP, H1)):+.3f}, 2017–21 {np.mean(ic_lat(KOMP, H2)):+.3f}, góra − dół 1/5 {np.mean(spk):+.1f} pp; dla porównania Siła IC {np.mean(ic_lat(np.where(f_(SILA), SILA, np.nan), LAT)):+.3f}'
else: komp_wiersz = 'Brak potwierdzonych cech'
print(komp_wiersz, flush=True)
out = ['# Etap 130: wszystkie wskaźniki jakości vs zwrot 5-letni', '', 'Top 500 USA PIT bez wykluczonych sektorów; starty w styczniu 2012–2021 (zwrot po 60 mies.); IC = korelacja rangowa cechy ze zwrotem; kierunek „wyżej = lepsza jakość”.', '',
       '## Wszystkie cechy (posortowane wg IC)', '', TS.to_markdown(index=False), '', '## Pogrupowane', '', T.to_markdown(index=False), '', '## Złożenie potwierdzonych', '', komp_wiersz]
open(os.path.join(HERE, 'wyniki', 'r155_etap130.md'), 'w').write('\n'.join(out) + '\n'); print('KONIEC')
