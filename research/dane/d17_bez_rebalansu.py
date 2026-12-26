"""Etap 136g: reguła użytkownika bez rebalansowania (10 % konta przy zakupie, trzymanie do utraty kryteriów). Protokół: etap 136g."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
_s = open(os.path.join(HERE, 'd15_etap136d.py')).read()
exec(_s[:_s.index("SPYj = ")])
SPYj = json.loads(urllib.request.urlopen(f"https://eodhd.com/api/eod/SPY.US?period=m&from=2011-12-01&api_token={os.environ['EODHD_API_KEY']}&fmt=json", timeout=60).read())
SPY = pd.Series({pd.Period(r['date'][:7], 'M'): r['adjusted_close'] for r in SPYj})
KAP = {(r.rok, r.t): r.kap for r in U.itertuples()}
def symuluj(kol, wejscie, trzymaj, udzial=0.10, koszt=0.001):
    cash = 1.0; pos = {}; hist = {}; npoz = []; gotowka = []; maxw = []
    for i, m in enumerate(MIES):
        y = m.year; cena = lambda t: AD.loc[m, t] if (t in AD.columns and pd.notna(AD.loc[m, t])) else np.nan
        val = lambda: cash + sum(q * (cena(t) if pd.notna(cena(t)) else p0) for t, (q, p0) in pos.items())
        st = {t: (status(y, t, m) if kol == 'n7' else None) for t in UT.get(y, []) if t in AD.columns and pd.notna(AD.loc[m, t])}
        if kol == 'n6': st = {t: (lambda c, e=None: None)(None) for t in []}
        if kol == 'n6':
            for t in UT.get(y, []):
                if t in AD.columns and pd.notna(AD.loc[m, t]):
                    c, ak = UR[(y, t)]; ank = ANK.get(c)
                    if not ank: continue
                    d = m.to_timestamp(how='end'); ok = [(e, f) for e, f in ank if f <= d and e > d - pd.Timedelta(days=460)]
                    if ok: st[t] = CK[(c, max(x[0] for x in ok))][0]
        for t in list(pos):
            if st.get(t) is None or st[t] < trzymaj:
                q, p0 = pos.pop(t); px = cena(t); px = px if pd.notna(px) else p0; cash += q * px * (1 - koszt)
        A = val()
        for t in sorted([t for t, v in st.items() if v is not None and v >= wejscie and t not in pos], key=lambda t: -KAP.get((y, t), 0)):
            kwota = min(udzial * A, cash)
            if kwota < 0.01 * A: break
            px = cena(t); pos[t] = ((kwota * (1 - koszt)) / px, px); cash -= kwota
        A = val(); hist[m] = A; npoz.append(len(pos)); gotowka.append(cash / A if A else 1)
        if pos: maxw.append(max(q * (cena(t) if pd.notna(cena(t)) else p0) / A for t, (q, p0) in pos.items()))
    return pd.Series(hist), npoz, gotowka, maxw
def cagr(s, a, b=None):
    x = s.loc[a:b] if b else s.loc[a:]; return (x.iloc[-1] / x.iloc[0]) ** (12 / (len(x) - 1)) - 1
P0, P1, P25 = pd.Period('2012-01', 'M'), pd.Period('2019-01', 'M'), pd.Period('2024-12', 'M')
S0 = SPY.loc[P0:DO]; S0 = S0 / S0.iloc[0]
def linia(n, s, npoz=None, g=None, mw=None):
    return {'portfel': n, 'rocznie 2012–26': f'{100 * cagr(s, P0):.1f} %', '2012–18': f'{100 * cagr(s, P0, P1):.1f} %', '2019–26': f'{100 * cagr(s, P1):.1f} %', 'obsunięcie': f"{100 * float((s / s.cummax() - 1).min()):.0f} %", 'od końca XII 2024': f'{100 * (s.loc[DO] / s.loc[P25] - 1):+.1f} %',
            'śr. pozycji': '—' if npoz is None else f'{np.mean(npoz):.1f}', 'śr. gotówka': '—' if g is None else f'{100 * np.mean(g):.0f} %', 'największa waga (max)': '—' if not mw else f'{100 * max(mw):.0f} %'}
rows = [linia('SPY (S&P 500)', S0)]
for n, kol, we, tr in (('A: PEG z historii, wejście 7/7, trzymanie ≥ 6/7', 'n7', 7, 6), ('B: bez PEG, wejście 6/6, trzymanie ≥ 5/6', 'n6', 6, 5), ('C: PEG z historii, wejście ≥ 6/7, trzymanie ≥ 6/7', 'n7', 6, 6)):
    s, npz, g, mw = symuluj(kol, we, tr); rows.append(linia(n, s, npz, g, mw)); print(rows[-1], flush=True)
out = ['# Etap 136g: reguła użytkownika bez rebalansowania (10 % konta przy zakupie, trzymanie do utraty kryteriów)', '', 'Top 500 spółek 10-K bez wykluczonych sektorów; PEG z historii 5 l; przegląd miesięczny; koszt 0,1 %; gotówka bez oprocentowania; pozycje nie są przestawiane.', '', pd.DataFrame(rows).to_markdown(index=False)]
open('../wyniki/r167_etap136g.md', 'w').write('\n'.join(out) + '\n'); print('KONIEC')
