"""Etap 178: portfele z kafelków (oceny178.pkl) vs SPY, krzywe kapitału i kontrola zgodności z aplikacją."""
import os, sys, json, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, '../..')
from momentum import metoda
import d123_ceny as CE
O = pd.read_pickle(os.environ['OCENY']); U = pd.read_parquet('uniwersum178.parquet'); R, A = CE.zwroty(U.t)
sp_ = pd.read_csv('spy_miesieczne_2004.csv'); SPY = sp_.set_index(pd.to_datetime(sp_.Date).dt.to_period('M')).SPY.pct_change()
# USA: progi percentyli jakości z całego uniwersum danego dnia (jak metoda.przelicz), potem werdykt i krótka lista
po_dacie = {}
for r in O: po_dacie.setdefault(r['D'], []).append(r)
for D, l in po_dacie.items():
    sur = [r['jakosc'] for r in l if r.get('jakosc')]
    prog = metoda.progi_jakosci(sur) if len(sur) > 100 else None
    for r in l:
        w = r['wiersz']; r['jak'] = r['krotka'] = False
        if prog and r.get('jakosc'):
            j = metoda.ocen_jakosc(r['jakosc'], prog); wd = metoda.werdykt_usa(r['sk_us'], j['wynik'], j['war'])
            w.update(wd=wd, jk=[j['filary'][f] for f in metoda.JAKOSC_FILARY], jp=j['wynik'], jw=[j['war'][k] for k in metoda.JAKOSC_WARUNKI])
            r['jak'] = wd == 'spelnia'; r['krotka'] = all(metoda.krotka(w).values())
MIES = pd.period_range('2012-02', '2026-11', freq='M'); TK = sorted(U.t.unique()); ti = {t: i for i, t in enumerate(TK)}; RM = np.nan_to_num(R.reindex(index=MIES, columns=TK).values)
WYB = {D: {k: [r['t'] for r in l if r[k] and r['t'] in ti] for k in ('gpw', 'usa_ksiazka', 'jak', 'krotka')} for D, l in po_dacie.items()}
SPRZ = {D: {r['t']: r['sprz'] for r in l} for D, l in po_dacie.items()}
def dec(m):
    p = m - 1; return (p - ((p.month - 1) % 3)).to_timestamp(how='end').date()
ILE = pd.Series({D: len(v['gpw']) for D, v in sorted(WYB.items())}); start = min(D for D, n in ILE.items() if n >= 10); M0 = pd.Period(start, 'M') + 1; maska = MIES >= M0; MS = MIES[maska]
def bieg(sklad, koszt=.001, kap=False):
    """sklad(D, trzymane) -> lista spółek; po równo (albo wg kapitalizacji), zmiana co kwartał, wagi płyną w środku kwartału."""
    r = np.zeros(len(MS)); w = np.zeros(len(TK)); trzym = []; liczby = []; ost = None
    for i, m in enumerate(MS):
        D = dec(m); c = 0
        if D != ost:
            ost = D; trzym = sklad(D, trzym); n = np.zeros(len(TK))
            for t in trzym: n[ti[t]] = 1
            if kap:
                k = U[U.rok == D.year].set_index('t').kap
                for t in trzym: n[ti[t]] = k.get(t, 0)
            if n.sum(): n /= n.sum()
            c = koszt * np.abs(n - w).sum(); w = n; liczby.append(len(trzym))
        ret = RM[MIES.get_loc(m)]; r[i] = w @ ret - c; w = w * (1 + ret); w = w / w.sum() if w.sum() > 0 else w
    return r, liczby
def z_kafelka(k): return lambda D, trzym: WYB[D][k]
def ze_sprzedaza(D, trzym):
    zostaje = [t for t in trzym if SPRZ[D].get(t, 1) == 0]; return zostaje + [t for t in WYB[D]['gpw'] if t not in zostaje and SPRZ[D].get(t, 1) == 0]
P = {'A kafelek „Spełnia metodę” (progi GPW)': bieg(z_kafelka('gpw')), 'A + reguła sprzedaży metody': bieg(ze_sprzedaza), 'B ta sama reguła, progi USA 10 %': bieg(z_kafelka('usa_ksiazka')),
     'C kafelek USA „Jakościowa”': bieg(z_kafelka('jak')), 'D kafelek USA „Krótka lista”': bieg(z_kafelka('krotka')),
     '1000 spółek po równo': bieg(lambda D, t: [x for x in U[U.rok == D.year].t]), '1000 spółek wg kapitalizacji': bieg(lambda D, t: [x for x in U[U.rok == D.year].t], kap=True)}
spy = SPY.reindex(MS).values; P['S&P 500 (SPY)'] = (spy, [500])
pol = len(MS) // 2; H1 = np.arange(len(MS)) < pol
def opis(r):
    e = np.cumprod(1 + r); c = lambda x: (np.prod(1 + x) ** (12 / len(x)) - 1) * 100
    return dict(CAGR=c(r), h1=c(r[H1]), h2=c(r[~H1]), DD=(e / np.maximum(np.maximum.accumulate(e), 1) - 1).min() * 100, Sharpe=r.mean() / r.std() * 12 ** .5 if r.std() else 0, kapital=e[-1])
T = pd.DataFrame([dict(portfel=n, **opis(r), spolek=int(np.median(l)), min_sp=min(l), max_sp=max(l)) for n, (r, l) in P.items()]).round(2)
print('start', start, 'miesięcy', len(MS), 'połowy: do', MS[pol - 1], '| od', MS[pol]); print(T.to_string(index=False)); T.to_csv('../wyniki/r228_portfele.csv', index=False)
L = np.array([m.year for m in MS]); Y = pd.DataFrame({n[:28]: r for n, (r, _) in P.items() if n[0] in 'ABCS'}).add(1).groupby(L).prod().sub(1).mul(100).round(1); print(Y.T.to_string()); Y.to_csv('../wyniki/r228_lata.csv')
print('liczba spółek w A (styczeń):', {D.year: n for D, n in ILE.items() if D.month == 1})
ost = max(po_dacie); print('skład A na', ost, sorted(WYB[ost]['gpw'])[:80], len(WYB[ost]['gpw']))
# kontrola: stan z ostatniego kwartału vs aplikacja (lista.json)
La = {r['t']: r for r in json.load(open('../../docs/data/lista.json'))['rows']}
w = [(r, La[r['t']]) for r in po_dacie[ost] if r['t'] in La]; print('kontrola: wspólnych spółek', len(w))
for i, n in enumerate(['przychody', 'ebit', 'kapitalizacja', 'wypłaty']):
    print(f'  {n}: zgodny status {100 * np.mean([r["sk_us"][i] == a["sk"][i] for r, a in w]):.1f} %')
ap = {a['t'] for r, a in w if a['wd'] == 'spelnia'}; my = {r['t'] for r, a in w if r['jak']}; print(f'  „Jakościowa”: aplikacja {len(ap)}, test {len(my)}, wspólne {len(ap & my)}')
krt = {a['t'] for r, a in w if a.get('kl')}; mk = {r['t'] for r, a in w if r['krotka']}; print(f'  „Krótka lista”: aplikacja {len(krt)}, test {len(mk)}, wspólne {len(krt & mk)}')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.ticker import FixedLocator, FuncFormatter
f, ax = plt.subplots(2, 1, figsize=(11, 8.8), sharex=True, height_ratios=[2, 1]); x = pd.PeriodIndex([MS[0] - 1, *MS]).to_timestamp(how='end')
style = {'A kafelek': dict(color='tab:blue', lw=2.2), 'A + reg': dict(color='tab:blue', lw=1.4, ls='--'), 'B ta': dict(color='tab:purple', lw=1.3), 'C kaf': dict(color='tab:green', lw=1.5), 'D kaf': dict(color='tab:orange', lw=1.5), '1000 spółek po': dict(color='black', lw=1, ls=':'), 'S&P': dict(color='gray', lw=2.6)}
for n, (r, l) in P.items():
    st = next((v for k, v in style.items() if n.startswith(k)), None)
    if st is None: continue
    v = np.r_[1, np.cumprod(1 + r)]; h = (v / np.maximum.accumulate(v) - 1) * 100; o = opis(r)
    ax[0].plot(x, v, label=f'{n}: {o["CAGR"]:.1f} % rocznie, spadek {o["DD"]:.0f} %'.replace('.', ','), **st); ax[1].plot(x, h, **st)
ax[0].set_yscale('log'); ax[0].yaxis.set_major_locator(FixedLocator([1, 1.5, 2, 3, 4, 5, 6, 8, 10])); ax[0].yaxis.set_minor_locator(FixedLocator([])); ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}×'))
ax[0].legend(fontsize=9); ax[0].set_title(f'USA: wybór jak w aplikacji, po równo, przegląd co kwartał ({MS[0]} – {MS[-1]})'); ax[1].set_title('Spadek od szczytu, %'); [a.grid(alpha=.3) for a in ax]; plt.tight_layout(); plt.savefig('../wyniki/r228_krzywe.png', dpi=130)
# niepewność różnic (miesięczne nadwyżki, t)
for n, (r, _) in P.items():
    if n[0] not in 'ABCD': continue
    for b in ('1000 spółek po równo', 'S&P 500 (SPY)'):
        e = r - P[b][0]; print(f'{n[:30]:30s} vs {b[:22]:22s} {e.mean() * 1200:+.1f} pp/rok, t {e.mean() / e.std(ddof=1) * len(e) ** .5:+.2f}')
