"""Etap 177, test (protokół: etap 177, część C). Definicje cech ustalone przed uruchomieniem."""
import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
import d123_ceny as CE
U = pd.read_parquet('uniwersum177.parquet'); W = pd.read_parquet('panel177.parquet'); R, A = CE.zwroty(U.t)
sp_ = pd.read_csv('spy_miesieczne_2004.csv'); SPY = sp_.set_index(pd.to_datetime(sp_.Date).dt.to_period('M')).SPY.pct_change()
def sektor(s):
    s = int(s) if pd.notna(s) else 0; a = s // 100
    if a == 28 and s // 10 == 283 or s // 10 in (384, 632) or a == 80 or s // 10 == 873: return 'zdrowie'
    if s // 10 in (357, 366, 367, 737): return 'technologia'
    if a in (20, 21, 54) or s // 10 == 284: return 'podstawowe'
    if a in (48, 27, 78): return 'komunikacja'
    if 50 <= a <= 59 or a in (23, 31, 37, 70, 79): return 'uznaniowe'
    return 'przemysł i reszta'
def cechy(W):
    """Panel surowy -> cechy (jeden wiersz na spółkę i dzień decyzji)."""
    W = W.copy()
    for i in range(6):   # błędy jednostek (tysiące): aktywa poniżej 50 mln przy spółce z pierwszej pięćsetki -> rok bez danych
        zle = W[f'akt{i}'] < 5e7
        for c in [c for c in W.columns if c[-1] == str(i) and c[:-1] not in ('', )]: W.loc[zle, c] = np.nan
    g = lambda k, i=0: W[f'{k}{i}'].astype(float); n0 = lambda x: x.fillna(0)
    div = lambda a, b: a / b.where(b > 0)
    kap = W.kap; rv, ni, eb, oc, ak, eq, cx = g('rev'), g('ni'), g('ebit'), g('ocf'), g('akt'), g('eq'), g('capex').abs()
    dl = g('dlug'); got = g('got'); fcf = oc - cx; tax = (g('pod') / g('przed').where(g('przed') > 0)).clip(0, .35).fillna(.21); gp = g('gp'); zob = g('zob').fillna(ak - eq)
    F = W[['rok', 'D', 't', 'kap']].copy()
    F['roic'] = div(eb * (1 - tax), eq + dl - n0(got)); F['roic_bez_got'] = div(eb * (1 - tax), eq + dl); F['roe'] = div(ni, eq); F['roa'] = div(ni, ak); F['roce'] = div(eb, ak - g('zkr'))
    F['marza_oper'] = div(eb, rv); F['marza_netto'] = div(ni, rv); F['marza_fcf'] = div(fcf, rv); F['marza_ocf'] = div(oc, rv); F['ocf_aktywa'] = div(oc, ak); F['fcf_aktywa'] = div(fcf, ak); F['ebit_aktywa'] = div(eb, ak)
    F['accruals'] = div(ni - oc, ak); F['rd_przych'] = div(n0(g('rd')), rv); F['capex_przych'] = div(cx, rv); F['sbc_przych'] = div(n0(g('sbc')), rv)
    F['wzrost_aktywow'] = div(ak, g('akt', 1)) - 1
    for n in (1, 3): F[f'zm_akcji{n}'] = (div(g('wad'), g('wad', n)) - 1).where(lambda x: (x > -.6) & (x < 3))
    ma = oc.notna(); F['stopa_dyw'] = (n0(g('dyw')) / kap).where(ma); F['stopa_skupu'] = ((n0(g('bb')) - n0(g('emi'))) / kap).where(ma); F['stopa_wyplat'] = F.stopa_dyw + F.stopa_skupu
    cagr = lambda k, n: ((div(g(k), g(k, n))) ** (1 / n) - 1).where(g(k) > 0).where(g(k, n) > 0)
    F['przych_1r'] = cagr('rev', 1); F['przych_3l'] = cagr('rev', 3); F['przych_5l'] = cagr('rev', 5); F['zysk_1r'] = cagr('ni', 1)
    gr = np.column_stack([div(g('rev', i), g('rev', i + 1)) - 1 for i in range(5)]); ile = np.isfinite(gr).sum(1)
    F['lata_przych'] = np.where(ile == 5, (gr > 0).sum(1), np.nan); F['zm_przych'] = np.where(ile >= 4, np.nanstd(gr, 1), np.nan)
    om = np.column_stack([div(g('ebit', i), g('rev', i)) for i in range(5)]); F['min_marza_oper5'] = np.where(np.isfinite(om).sum(1) >= 4, np.nanmin(om, 1), np.nan)
    F['dlug_aktywa'] = div(dl, ak); F['dlug_kapital'] = (dl / eq.where(eq > 0)).where(~(eq <= 0), 99); F['gotowka_netto_kap'] = (got - dl) / kap
    intr = g('int'); F['pokrycie_odsetek'] = (eb / intr.where(intr > 0)).where(~((n0(intr) <= 0) & (eb > 0)), 999); F['plynnosc'] = div(g('ao'), g('zkr'))
    ev = kap + dl - n0(got); F['ep'] = ni / kap; F['fcf_p'] = fcf / kap; F['ocf_p'] = oc / kap; F['sp'] = rv / kap; F['bp'] = eq / kap; F['ebit_ev'] = div(eb, ev)
    b = lambda c: c.fillna(False).astype(float)
    F['f_score'] = (b(ni > 0) + b(oc > 0) + b(F.roa > div(g('ni', 1), g('akt', 1))) + b(oc > ni) + b(F.dlug_aktywa <= div(g('dlug', 1), g('akt', 1))) + b(F.plynnosc > div(g('ao', 1), g('zkr', 1)))
                    + b(F.zm_akcji1 <= .005) + b(div(gp, rv) > div(g('gp', 1), g('rev', 1))) + b(div(rv, ak) > div(g('rev', 1), g('akt', 1)))).where(ni.notna() & ak.notna())
    # zysk brutto nie przeszedł kontroli pokrycia (85 % < 90 %) - cechy tylko informacyjnie, poza rodziną testów
    F['marza_brutto'] = div(gp, rv); F['gp_aktywa'] = div(gp, ak); F['sga_gp'] = (g('sga') / gp.where(gp > 0)).where(~(gp <= 0), 9); F['gp_ev'] = div(gp, ev)
    return F.replace([np.inf, -np.inf], np.nan)
MINUS = {'accruals', 'capex_przych', 'sbc_przych', 'wzrost_aktywow', 'zm_akcji1', 'zm_akcji3', 'zm_przych', 'dlug_aktywa', 'dlug_kapital', 'sga_gp', 'zmiennosc'}
GP = ['marza_brutto', 'gp_aktywa', 'sga_gp', 'gp_ev']; ODN = ['momentum_12_1', 'zmiennosc']
ZESTAWY = {'Z jakość (bez zysku brutto)': ['marza_fcf', 'marza_netto'], 'Z ROIC + wypłaty + mniej akcji': ['roic', 'stopa_wyplat', 'zm_akcji3'], 'Z ROIC + niski dług + marża': ['roic', 'dlug_aktywa', 'marza_oper'], 'Z wycena (E/P, FCF/P, EBIT/EV)': ['ep', 'fcf_p', 'ebit_ev']}
INFO_Z = {'Z jakość pełna (z zyskiem brutto)': ['sga_gp', 'marza_fcf', 'marza_netto', 'gp_aktywa']}
def sygnaly():
    """{nazwa: tabela (dzień decyzji × spółka) rang 0..1, kierunek już uwzględniony}; uniwersum = lista danego roku z ceną w miesiącu decyzji."""
    # kapitalizacja w dniu decyzji = styczniowa x zmiana ceny od stycznia
    kj = {(x.rok, x.t): x.kap for x in U.itertuples()}
    def kap_D(r):
        j = pd.Period(f'{r.rok}-01', 'M'); m = r.D.to_period('M')
        if r.t not in A.columns or (r.rok, r.t) not in kj or m not in A.index: return np.nan
        q = A.at[m, r.t] / A.at[j, r.t]
        return kj[r.rok, r.t] * q if q == q and r.D.year >= 2012 else kj[r.rok, r.t]
    V = W.assign(kap=[kap_D(r) for r in W[['rok', 'D', 't']].itertuples()])
    F = cechy(V); F = F.drop_duplicates(['D', 't']); F['ym'] = F.D.dt.to_period('M')
    M_ = A.where(A > 0); mom = (M_.shift(1) / M_.shift(12) - 1); vol = R.rolling(36, min_periods=24).std()
    for n, T in (('momentum_12_1', mom), ('zmiennosc', vol)):
        s = T.stack().rename(n); F = F.join(s, on=['ym', 't'])
    ma_cene = np.array([t in A.columns and m in A.index and A.at[m, t] == A.at[m, t] for t, m in zip(F.t, F.ym)]); F = F[ma_cene]
    cols = [c for c in F.columns if c not in ('rok', 'D', 't', 'kap', 'ym')]
    for c in cols: F[c] = (F[c] * (-1 if c in MINUS else 1)).groupby(F.ym).rank(pct=True)
    fund = [c for c in cols if c not in GP + ODN]
    for n, l in {**ZESTAWY, **INFO_Z}.items(): F[n] = F[l].mean(axis=1, skipna=False).groupby(F.ym).rank(pct=True)
    F['Z wszystko razem'] = F[fund].mean(axis=1).where(F[fund].notna().mean(axis=1) >= .6).groupby(F.ym).rank(pct=True)
    rodzina = fund + list(ZESTAWY) + ['Z wszystko razem']
    return {c: F.pivot(index='ym', columns='t', values=c) for c in rodzina + GP + list(INFO_Z) + ODN}, rodzina
MIES = pd.period_range('2012-02', '2026-11', freq='M'); OKR = {'cały': np.ones(len(MIES), bool), 'wybór': MIES <= pd.Period('2019-01', 'M'), 'sprawdzian': MIES > pd.Period('2019-01', 'M')}
TK = sorted(U.t.unique()); RM = R.reindex(index=MIES, columns=TK).values
lista = {y: g.set_index('t') for y, g in U.groupby('rok')}
def miesiace():
    """Dla każdego miesiąca: indeksy spółek z listy, sektory (zero-jedynkowe), ranga wielkości, kapitalizacja i miesiące decyzji (4 ostatnie)."""
    out = []
    for m in MIES:
        p = m - 1; dec = p - ((p.month - 1) % 3); L = lista[max(dec.year, 2012)]; L = L[L.index.isin(TK)]
        ma = A.reindex(index=[p], columns=L.index).iloc[0].notna(); L = L[ma.values]
        ix = np.array([TK.index(t) for t in L.index]); sek = pd.get_dummies(L.sic.map(sektor)).values.astype(float)
        out.append(dict(m=m, t=list(L.index), ix=ix, sek=sek, wielk=L.kap.rank(pct=True).values, kap=L.kap.values, dec=[dec - 3 * i for i in range(4)]))
    return out
MM = miesiace()
def sygnal(T, x):
    d = [q for q in x['dec'] if q in T.index]
    return T.loc[d].reindex(columns=x['t']).mean(axis=0, skipna=True).values
def regresja(T, neutralnie=True):
    b = np.full(len(MIES), np.nan)
    for i, x in enumerate(MM):
        s = sygnal(T, x); y = np.nan_to_num(RM[i, x['ix']]); ok = np.isfinite(s)
        if ok.sum() < 100: continue
        X = [s[ok], x['wielk'][ok]]
        X = np.column_stack(X + ([x['sek'][ok]] if neutralnie else [np.ones(ok.sum())]))
        b[i] = np.linalg.lstsq(X, y[ok], rcond=None)[0][0]
    return b
def t_nw(v, L=3):
    v = v[np.isfinite(v)]; n = len(v)
    if n < 24: return np.nan, np.nan, n
    e = v - v.mean(); s = e @ e / n
    for l in range(1, L + 1): s += 2 * (1 - l / (L + 1)) * (e[l:] @ e[:-l]) / n
    return v.mean() * 1200, v.mean() / np.sqrt(s / n), n
def portfel(T, tryb, koszt=.001):
    """tryb: 'q5r' górny kwintyl równo, 'q5k' wg kapitalizacji, 'q1r' dolny kwintyl, 'top20'."""
    r = np.zeros(len(MIES)); w = np.zeros(len(TK))
    for i, x in enumerate(MM):
        s = sygnal(T, x); ok = np.isfinite(s); n = np.zeros(len(TK))
        if ok.sum() >= 100:
            o = np.argsort(-np.where(ok, s, -9), kind='stable'); o = o[:ok.sum()]; k = max(1, len(o) // 5)
            sel = o[:20] if tryb == 'top20' else o[-k:] if tryb == 'q1r' else o[:k]
            n[x['ix'][sel]] = x['kap'][sel] if tryb == 'q5k' else 1
        else: n[x['ix']] = x['kap'] if tryb == 'q5k' else 1
        n /= n.sum(); c = koszt * np.abs(n - w).sum(); ret = np.nan_to_num(RM[i]); r[i] = n @ ret - c; w = n * (1 + ret); w /= w.sum()
    return r
def opis(r):
    c = lambda m: (np.prod(1 + r[m]) ** (12 / m.sum()) - 1) * 100; e = np.cumprod(1 + r)
    return dict(CAGR=c(OKR['cały']), h1=c(OKR['wybór']), h2=c(OKR['sprawdzian']), DD=(e / np.maximum(np.maximum.accumulate(e), 1) - 1).min() * 100, Sh=r.mean() / r.std() * 12 ** .5)
def bh(p, q=.05):
    p = np.asarray(p); o = np.argsort(p); ok = p[o] <= q * np.arange(1, len(p) + 1) / len(p); k = np.max(np.where(ok)[0]) + 1 if ok.any() else 0
    w = np.zeros(len(p), bool); w[o[:k]] = True; return w
if __name__ == '__main__':
    from scipy.stats import norm
    SG, rodzina = sygnaly(); spy = SPY.reindex(MIES).values; S0 = opis(spy); rows = []
    for n, T in SG.items():
        w = dict(cecha=n, grupa='test' if n in rodzina else 'informacyjnie')
        for neut, suf in ((True, ''), (False, '_bez_sekt')):
            b = regresja(T, neut)
            for o, m in OKR.items():
                sr, t, ile = t_nw(b[m]); w[f'{o}{suf}'] = sr; w[f't_{o}{suf}'] = t; w[f'n_{o}{suf}'] = ile
        for tr in ('q5r', 'q5k', 'q1r', 'top20'):
            r = portfel(T, tr); w.update({f'{tr}_{k}': v for k, v in opis(r).items()})
        rows.append(w)
    X = pd.DataFrame(rows).set_index('cecha')
    fam = X.loc[rodzina]; p = 1 - norm.cdf(fam.t_wybór.fillna(0)); X['bh_wybór'] = False; X.loc[rodzina, 'bh_wybór'] = bh(p)
    X['pomaga'] = X.bh_wybór & (X.sprawdzian > 0) & (X.t_sprawdzian >= 1.65)
    for tr in ('q5r', 'q5k', 'top20'): X[f'bije_spy_{tr}'] = (X[f'{tr}_h1'] > S0['h1']) & (X[f'{tr}_h2'] > S0['h2'])
    X = X.sort_values('t_cały', ascending=False); X.round(3).to_csv('../wyniki/r227_cechy.csv')
    pd.set_option('display.width', 250)
    print('SPY', {k: round(v, 2) for k, v in S0.items()})
    ew = portfel(pd.DataFrame(), 'q5r'); cw = portfel(pd.DataFrame(), 'q5k'); print('wszystkie równo', {k: round(v, 2) for k, v in opis(ew).items()}, '\nwszystkie wg kap.', {k: round(v, 2) for k, v in opis(cw).items()})
    print(X[['grupa', 'wybór', 't_wybór', 'sprawdzian', 't_sprawdzian', 'cały', 't_cały', 'cały_bez_sekt', 't_cały_bez_sekt', 'bh_wybór', 'pomaga', 'n_cały']].round(2).to_string())
    print(X[[c for c in X.columns if c.startswith(('q5r_', 'q5k_', 'top20_', 'q1r_CAGR')) and not c.endswith('Sh')]].round(1).to_string())
    print('pomaga:', list(X.index[X.pomaga])); print('przechodzi wybór:', list(X.index[X.bh_wybór]))
