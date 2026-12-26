"""Etap 177: stan sprawozdań na dzień D (tylko fakty złożone do D) i na koniec okresu e: strumienie 12 mies., bilans, dług. Jedno miejsce liczenia dla kontroli i testu."""
import numpy as np, pandas as pd
B = pd.Timestamp('2000-01-01'); dni = lambda x: (x - B).days
STRUMIENIE = ('rev', 'gp', 'koszt', 'sga', 'sm', 'ga', 'rd', 'ebit', 'kosztcalk', 'ni', 'ocf', 'capex', 'sbc', 'int', 'pod', 'przed', 'bb', 'emi', 'dyw', 'wad', 'capex_wn', 'd_ruch')
def wczytaj(plik='sec_czyste177.parquet'):
    d = pd.read_parquet(plik); n = lambda s: ((s - B).dt.days).astype(float)
    d = d.assign(s=n(d.start), e=n(d.end), f=n(d.filed)); return {c: g[['k', 'pr', 's', 'e', 'f', 'val']] for c, g in d.groupby('cik')}
def stan(g, dn):
    """g: fakty spółki; dn: dzień (liczba). Zwraca {klucz: tablica (s, e, v)} - dla każdego okresu najwyższy priorytet tagu, w nim najnowsze zgłoszenie."""
    h = g[g.f <= dn]
    if h.empty: return {}
    h = h.sort_values(['k', 'e', 'pr', 'f'], ascending=[True, True, True, False], kind='stable')
    rev = h.k == 'rev'; r = h[rev].drop_duplicates(['s', 'e', 'pr']); r = r[(r.pr < 5) | ~r.duplicated(['s', 'e'], keep=False)]
    r = r[r.pr < 5].sort_values('val', ascending=False).drop_duplicates(['s', 'e']).pipe(lambda x: pd.concat([x, r[r.pr >= 5]]))   # przychody = największy z tagów (suma, nie część)
    h = pd.concat([h[~rev].drop_duplicates(['k', 's', 'e']), r.sort_values('e')])
    return {k: x[['s', 'e', 'val']].values for k, x in h.groupby('k')}
def strumien(K, k, e):
    """12 miesięcy kończące się ok. e: okres roczny albo rok + narastająco - narastająco rok wcześniej, albo 4 kwartały."""
    if k not in K: return np.nan
    g = K[k]; n = g[:, 1] - g[:, 0]; E = np.abs(g[:, 1] - e) <= 12
    a = g[E & (n >= 340) & (n <= 390)]
    if len(a): return a[np.argmin(np.abs(a[:, 1] - e)), 2]
    y = g[E & (n < 340) & (n > 60)]
    for r in y[np.argsort(-(y[:, 1] - y[:, 0]))]:
        L = r[1] - r[0]; f = g[(np.abs(g[:, 1] - r[0]) <= 12) & (n >= 340) & (n <= 390)]; p = g[(np.abs(g[:, 1] - r[1] + 365) <= 16) & (np.abs(n - L) <= 16)]
        if len(f) and len(p): return f[-1, 2] + r[2] - p[-1, 2]
    s, koniec = 0., e
    for _ in range(4):
        q = g[(np.abs(g[:, 1] - koniec) <= 12) & (n >= 75) & (n <= 115)]
        if not len(q): return np.nan
        s += q[-1, 2]; koniec = q[-1, 0]
    return s
def bilans(K, k, e, wstecz=10):
    if k not in K: return np.nan
    g = K[k]; x = g[(g[:, 1] >= e - wstecz) & (g[:, 1] <= e + 10)]
    if not len(x): return np.nan
    return x[x[:, 1] == x[:, 1].max()][-1, 2]
def dlug(K, e):
    """Dług bez leasingu operacyjnego: (długoterminowy, krótkoterminowy, razem); NaN = nie znaleziono żadnej pozycji."""
    b = lambda k, w=10: bilans(K, k, e, w); suma = lambda *a: np.nan if all(np.isnan(x) for x in a) else float(np.nansum(a))
    kr = b('k_all')
    lt_b = b('k_lt'); st = b('k_st'); cp = b('k_cp'); inne = b('k_inne')
    if np.isnan(kr): kr = suma(lt_b, np.nanmax([st, cp]) if not (np.isnan(st) and np.isnan(cp)) else np.nan, inne if np.isnan(lt_b) else np.nan)
    nc = b('d_nc'); razem = b('d_all')
    cz = suma(b('c_conv'), b('c_unsec'), b('c_sec'), b('c_loc'), b('c_loan')); sn = [x for x in (b('c_sen'), b('c_note')) if not np.isnan(x)]; czesci = suma(cz, max(sn) if sn else np.nan)
    if np.isnan(czesci): czesci = b('c_convt')
    def wynik(a, c, r):   # suma z raportu łączna - bierzemy większą (bywa, że to tylko część długoterminowa)
        if not np.isnan(razem) and (np.isnan(r) or razem > r): return razem - (0 if np.isnan(c) else c), c, razem
        return a, c, r
    if np.isnan(nc):
        tot = b('d_tot')
        if not np.isnan(tot):   # suma długoterminowego z częścią bieżącą: dodać tylko krótkie pożyczki
            poz = suma(np.nanmax([st, cp]) if not (np.isnan(st) and np.isnan(cp)) else np.nan)
            if not np.isnan(b('k_all')) and np.isnan(lt_b): poz = b('k_all')
            a = tot - (0 if np.isnan(lt_b) else lt_b); r = tot + (0 if np.isnan(poz) else poz)
            if not np.isnan(czesci) and czesci > a: a, r = czesci, suma(czesci, kr)
            return wynik(a, kr, r)
        nc = czesci
        if np.isnan(nc): nc = b('d_tot', 400)   # suma tylko w raporcie rocznym
    return wynik(nc, kr, suma(nc, kr))
def akcje(K, e):
    """Liczba akcji to średnia, nie strumień: okres roczny kończący się ok. e, inaczej ostatni kwartał (nigdy nie składana z części)."""
    if 'wad' not in K: return np.nan
    g = K['wad']; x = g[(np.abs(g[:, 1] - e) <= 12) & (g[:, 2] > 0)]
    if not len(x): return np.nan
    n = x[:, 1] - x[:, 0]; a = x[n >= 340]
    return a[-1, 2] if len(a) else x[np.argmin(n), 2]
def migawka(K, e):
    """Wszystkie surowe pozycje na koniec okresu e."""
    w = {k: strumien(K, k, e) for k in STRUMIENIE}; b = lambda k: bilans(K, k, e)
    for k in ('akt', 'ao', 'zkr', 'zob', 'pas', 'eq', 'eqc', 'temp', 'cash', 'inw', 'got_suma'): w[k] = b(k)
    w['wad'] = akcje(K, e)
    w['gp'] = w['gp'] if w['gp'] == w['gp'] else w['rev'] - w['koszt']
    if w['sga'] != w['sga']: w['sga'] = w['sm'] + (0 if np.isnan(w['ga']) else w['ga'])
    if w['ebit'] != w['ebit'] and w['przed'] == w['przed']: w['ebit'] = w['przed'] + (0 if np.isnan(w['int']) else max(w['int'], 0)); w['ebit_zastepczy'] = 1
    w['got'] = w['got_suma'] if w['got_suma'] == w['got_suma'] else (np.nan if np.isnan(w['cash']) else w['cash'] + (0 if np.isnan(w['inw']) else w['inw']))
    if w['capex'] == w['capex'] and w['capex_wn'] == w['capex_wn']: w['capex'] += max(w['capex_wn'], 0)
    w['dlug_dl'], w['dlug_kr'], w['dlug'] = dlug(K, e)
    if (np.isnan(w['dlug']) or w['dlug'] == 0) and w['akt'] > 0:   # zero tylko, gdy nic nie wskazuje na dług (odsetki ani przepływy z długu)
        ruch = max([abs(strumien(K, 'd_ruch', e - o)) for o in (0, 365) if strumien(K, 'd_ruch', e - o) == strumien(K, 'd_ruch', e - o)] or [0])
        w['dlug'] = 0.0 if not (w['int'] > .003 * w['akt'] or ruch > .02 * w['akt']) else np.nan
    return w
def ostatni(K):
    """Koniec ostatniego okresu z zyskiem netto."""
    return K['ni'][:, 1].max() if 'ni' in K else np.nan
