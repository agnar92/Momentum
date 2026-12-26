"""Etap 136c: screener 7/7, wejście 7/7, trzymanie do ≥ 6/7 (sprzedaż, gdy zawiodą dwa kryteria). Protokół: etap 136c."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
_s = open(os.path.join(HERE, 'd10_etap136.py')).read()
exec(_s[:_s.index("H = {12:")])
X['n6'] = X[[f'k{i}' for i in range(1, 7)]].sum(1)
SPYj = json.loads(urllib.request.urlopen(f"https://eodhd.com/api/eod/SPY.US?period=m&from=2011-12-01&api_token={os.environ['EODHD_API_KEY']}&fmt=json", timeout=60).read())
SPY = pd.Series({pd.Period(r['date'][:7], 'M'): r['adjusted_close'] for r in SPYj}); LATA = list(range(2012, 2027))
def portfel(kol, wejscie, trzymaj, limit=0.10):
    wart = [1.0]; hold = set(); lc = []; inw = []; staz = {}; dlugosc = []
    for y in LATA:
        m0 = pd.Period(f'{y}-01', 'M'); s = X[(X.rok == y) & X.t.isin(AP.columns)]; s = s[[pd.notna(AP.loc[m0, t]) for t in s.t]]; sc = dict(zip(s.t, s[kol]))
        nowe = {t for t in hold if t in sc and sc[t] >= trzymaj} | {t for t, v in sc.items() if v >= wejscie}
        for t in hold - nowe: dlugosc.append(staz.pop(t, 0))
        for t in nowe: staz[t] = staz.get(t, 0) + 1
        N = len(nowe); lc.append(N); konc = min(pd.Period(f'{y + 1}-01', 'M'), DO)
        obrot = 1.0 if not hold else (len((nowe | hold) - (nowe & hold)) / max(1, len(nowe | hold)) if (nowe or hold) else 0.0)
        w = min(limit, 1 / N) if N else 0; f = N * w; inw.append(f); v = wart[-1] * (1 - 0.001 * obrot * (f if f else 0.1)); tk = sorted(nowe); hold = nowe
        if N: seg = AP.loc[m0:konc, tk].ffill(); ser = v * ((1 - f) + f * (seg / seg.iloc[0]).mean(axis=1))
        else: ser = pd.Series(v, index=pd.period_range(m0, konc, freq='M'))
        wart += list(ser.iloc[1:].values)
        if konc >= DO: break
    dlugosc += list(staz.values())
    return pd.Series(wart, index=pd.period_range('2012-01', periods=len(wart), freq='M')), lc, inw, dlugosc
def cagr(s, a, b=None):
    x = s.loc[a:b] if b else s.loc[a:]; return (x.iloc[-1] / x.iloc[0]) ** (12 / (len(x) - 1)) - 1
P0, P1 = pd.Period('2012-01', 'M'), pd.Period('2019-01', 'M')
def linia(n, s, lc=None, inw=None, dl=None): return {'portfel': n, 'rocznie 2012–26': f'{100 * cagr(s, P0):.1f} %', '2012–18': f'{100 * cagr(s, P0, P1):.1f} %', '2019–26': f'{100 * cagr(s, P1):.1f} %', 'obsunięcie': f"{100 * float((s / s.cummax() - 1).min()):.0f} %", 'śr. pozycji': '—' if lc is None else f'{np.mean(lc):.1f}', 'zainwestowane': '—' if inw is None else f'{100 * np.mean(inw):.0f} %', 'śr. lat trzymania': '—' if not dl else f'{np.mean(dl):.1f}'}
S0 = SPY.loc[P0:DO]; S0 = S0 / S0.iloc[0]; rows = [linia('SPY (S&P 500)', S0)]
for kol, we, tr, n in (('n7', 7, 6, 'A: 7 kryteriów (PEG z historii): wejście 7/7, trzymanie ≥ 6/7, max 10 % na spółkę'), ('n6', 6, 5, 'B: 6 kryteriów bez PEG: wejście 6/6, trzymanie ≥ 5/6, max 10 % na spółkę'), ('n7', 7, 7, 'dla porównania: co roku od nowa 7/7 (etap 136)'), ('n6', 6, 6, 'dla porównania: co roku od nowa 6/6 bez PEG')):
    s, lc, inw, dl = portfel(kol, we, tr); rows.append(linia(n, s, lc, inw, dl)); print(rows[-1], flush=True)
print('pozycje A w latach:', None, flush=True)
out = ['# Etap 136c: screener 7/7 z regułą wyjścia „sprzedaj, gdy zawiodą dwa kryteria”', '', 'Top 500 spółek 10-K bez wykluczonych sektorów; fundamenty PIT z SEC; styczeń 2012–2026; PEG z historii 5 l (brak prognoz); max 10 % na spółkę, reszta w gotówce 0 %, koszt 0,1 %.', '', pd.DataFrame(rows).to_markdown(index=False)]
open('../wyniki/r163_etap136c.md', 'w').write('\n'.join(out) + '\n'); print('KONIEC')
