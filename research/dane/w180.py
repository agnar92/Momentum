"""Etap 180: wspólne wczytanie danych i pomocnicze (panele dzienne, wiadomości, kwartały, branże)."""
import os, json, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
os.chdir(os.path.dirname(os.path.abspath(__file__))); E = os.environ['E180']
import d133_pobierz180 as D
C = pd.read_pickle(f'{E}/c.pkl'); V = pd.read_pickle(f'{E}/v.pkl'); C = C.loc[:, ~C.columns.duplicated()]; V = V.loc[:, ~V.columns.duplicated()]; SPY = C.pop('SPY').dropna(); C = C.reindex(SPY.index); V = V.reindex(index=C.index, columns=C.columns); DNI = C.index
_L = D.lista(); _L['y'] = _L.t.str.replace('.', '-'); CIK = dict(zip(_L.y, _L.cik)); C = C[[c for c in C.columns if c in CIK]]
P0 = C.pct_change(fill_method=None); C = C.loc[:, ~((P0 > 3) | (P0 < -.95)).any()]; V = V[C.columns]; R = np.log(C).diff(); RS = np.log(SPY).diff(); T = list(C.columns)   # serie z błędami skali wypadają
SICM = {int(k): v[0] for k, v in json.load(open('sic_cache.json')).items()}
def _s(t):
    try: return int(SICM.get(CIK[t]))
    except (TypeError, ValueError): return -1
SIC = pd.Series({t: _s(t) for t in T}); s3 = SIC // 10; n3 = s3.map(s3.value_counts()); BR = s3.where((n3 >= 5) & (SIC > 0), (SIC // 100) + 10000).where(SIC > 0, -1)
K8 = pd.read_parquet(f'{E}/8k.parquet'); cz = pd.to_datetime(K8.czas, utc=True).dt.tz_convert('America/New_York'); K8['ny'] = cz
d_ = cz.dt.tz_localize(None).dt.normalize().values; po = (cz.dt.hour >= 16).values; k_ = DNI.searchsorted(d_); same = (k_ < len(DNI)) & (DNI.values[np.minimum(k_, len(DNI) - 1)] == d_); K8['k'] = k_ + (po & same)   # numer sesji, w której rynek mógł zareagować
K8['wyniki'] = K8['items'].str.contains('2.02', regex=False)
_t = {}
for t in T: _t.setdefault(CIK[t], []).append(t)
WYN, INNE = {t: set() for t in T}, {t: set() for t in T}
for c, k, w, it in zip(K8.cik, K8.k, K8.wyniki, K8['items']):
    for t in _t.get(c, []):
        (WYN if w else INNE)[t].add(int(k)) if w or it not in ('9.01', '5.07', '5.07,9.01') else None
KW = pd.read_parquet(f'{E}/kwart.parquet'); KW['t'] = KW.t.str.replace('.', '-'); KW['end'] = pd.to_datetime(KW.end, errors='coerce'); KW['filed'] = pd.to_datetime(KW.filed, errors='coerce'); KW = KW[KW.t.isin(set(T)) & KW.end.notna()].sort_values(['t', 'end'])
def _kw(g):
    g = g[g.rev.notna()].drop_duplicates('end'); e = g.end.values.astype('datetime64[D]').astype(int); o = {}
    for c in ('rev', 'op', 'ni'):
        v = g[c].values.astype(float) if c in g else np.full(len(g), np.nan); pr = np.full(len(g), np.nan)
        for i in range(len(g)):
            j = np.where(np.abs(e[i] - e[:i] - 365) <= 20)[0]
            if len(j): pr[i] = v[j[-1]]
        o[c], o[c + '_p'] = v, pr
    x = pd.DataFrame(dict(end=g.end.values, filed=g.filed.values, **o)); x['yy'] = np.where(x.rev_p > 0, x.rev / x.rev_p - 1, np.nan); x['acc'] = x.yy - x.yy.shift(1); x['m'] = np.where(x.rev > 0, x.op / x.rev, np.nan); x['dm'] = x.m - np.where(x.rev_p > 0, x.op_p / x.rev_p, np.nan); x['zysk_wraca'] = ((x.ni > 0) & (x.ni_p <= 0)).astype(float).where(x.ni.notna() & x.ni_p.notna()); x['rev4'] = x.rev.rolling(4).sum()
    return x
KWA = {t: _kw(g) for t, g in KW.groupby('t')}
def _rek():
    g = pd.concat([pd.read_pickle(f'{E}/{f}') for f in sorted(os.listdir(E)) if f.startswith('rek_') and f.endswith('.pkl') and 'dod' not in f]); g['t'] = g.t.str.replace('.', '-'); g['d'] = pd.to_datetime(g.GradeDate).dt.normalize(); g['zm'] = np.where((g.priorPriceTarget > 0) & (g.currentPriceTarget > 0), g.currentPriceTarget / g.priorPriceTarget - 1, np.nan); g['k'] = DNI.searchsorted(g.d.values); return g[['t', 'k', 'Action', 'zm']]
REK = _rek(); REKT = {t: g[['k', 'zm', 'Action']] for t, g in REK.groupby('t')}
def _eps():
    e = pd.concat([pd.read_pickle(f'{E}/{f}') for f in sorted(os.listdir(E)) if f.startswith('eps_') and f.endswith('.pkl')]); e = e.iloc[:, [0, 1, 2, 3, 4]]; e.columns = ['data', 'prog', 'wyn', 'niesp', 't']; e['t'] = e.t.str.replace('.', '-'); e = e[e.wyn.notna() & e.prog.notna()]; z = pd.to_datetime(e.data, utc=True).dt.tz_convert('America/New_York'); d = z.dt.tz_localize(None).dt.normalize(); k = DNI.searchsorted(d.values); s = (k < len(DNI)) & (DNI.values[np.minimum(k, len(DNI) - 1)] == d.values); e['k'] = k + ((z.dt.hour >= 16).values & s); e['cena'] = [C.iat[min(k0 - 1, len(DNI) - 1), C.columns.get_loc(t)] if t in C.columns and k0 > 0 else np.nan for t, k0 in zip(e.t, e.k)]; e['sue'] = ((e.wyn - e.prog) / e.cena).clip(-.1, .1); return e.sort_values(['t', 'k'])
EPS = _eps(); EPST = {t: g[['k', 'sue', 'niesp']] for t, g in EPS.groupby('t')}
SH = pd.read_parquet(f'{E}/short.parquet'); SH['t'] = SH.symbolCode.str.replace('.', '-'); SH['k'] = DNI.searchsorted(pd.to_datetime(SH.d).values) + 8; SH['dtc'] = pd.to_numeric(SH.daysToCoverQuantity, errors='coerce'); SH['sz'] = pd.to_numeric(SH.currentShortPositionQuantity, errors='coerce'); SHT = {t: g.sort_values('k')[['k', 'dtc', 'sz']] for t, g in SH.groupby('t')}   # publikacja ok. 8 sesji po dacie
ZA = pd.read_parquet(f'{E}/zarzady.parquet'); ZA['k'] = DNI.searchsorted(ZA.data.values); ZAT = {c: g for c, g in ZA.groupby('cik')}
def fund(t, k, wyniki=False):
    """Ostatni znany kwartał na sesję k (data złożenia; przy zapłonie na wynikach liczby z komunikatu są znane od razu -> kwartał zakończony ≤ 75 dni wcześniej)."""
    x = KWA.get(t); d = DNI[min(k, len(DNI) - 1)]
    if x is None or not len(x): return None
    z = x[(x.filed <= d) | (wyniki & ((d - x.end).dt.days.between(5, 75)))]; z = z[(d - z.end).dt.days <= 220]
    return z.iloc[-1] if len(z) else None
_rodz = {}
def rodziny(rok):
    """Rodzina spółki na dany rok: 10 spółek o najwyższej korelacji dziennych zwrotów ponad SPY w roku POPRZEDNIM (bez zaglądania w przyszłość; inne niż ta sama spółka)."""
    if rok not in _rodz:
        k1 = DNI.searchsorted(pd.Timestamp(rok, 1, 1)); k0 = max(1, k1 - 252); X = R.iloc[k0:k1].sub(RS.iloc[k0:k1], axis=0); X = X.loc[:, X.notna().mean() > .9].clip(-.15, .15).fillna(0); Z = ((X - X.mean()) / X.std()).values; K = np.corrcoef(Z.T); np.fill_diagonal(K, -1); cc = np.array([CIK[t] for t in X.columns])
        K[cc[:, None] == cc[None, :]] = -1; j = np.argsort(-K, axis=1)[:, :10]; kol = list(X.columns); _rodz[rok] = {t: ([kol[a] for a in j[i]], float(np.mean(K[i, j[i]]))) for i, t in enumerate(kol)}
    return _rodz[rok]
