"""Reverse engineering 108,3 %: odtworzenie składu listy Lower Risk w czasie (PEG z proxy prognozy) i test hipotezy 'unia wszystkich spółek, które były na liście od I 2025'."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
_s = open(os.path.join(HERE, 'd15_etap136d.py')).read()
exec(_s[:_s.index("SPYj = ")])
AUTH7 = "ADBE ALNY GOOGL INTU MU NVDA ZM".split()
AUTH54 = "ABNB AMAT ANET ATI AVGO CASY CCL CDNS CMI COST CRDO CRM CTAS DXCM EME EXPE FIX FOXA FTNT GEN GRMN GWW HEI HWM IDXX ISRG KLAC LRCX MEDP META MNST MRVL MSFT NFLX ONC P PLTR PWR REGN RMD ROST SN SYK TOST TT TWLO UAL UI ULTA VRT VRTX WDAY WDC WWD".split()
AUTH = set(AUTH7 + AUTH54)
# zysk w przyszłości (proxy prognozy): zrealizowany CAGR zysku netto za 2 lata od końca roku obrotowego (jeśli dostępny), inaczej historia
FWD = {}
Fall = pd.read_parquet('fundamenty.parquet'); Fall['end'] = pd.to_datetime(Fall['end']); Fall = Fall[Fall.k == 'ni']; NID = {c: g.sort_values('end') for c, g in Fall.groupby('cik')}
for (c, e), (n6, ni0, gr5) in CK.items():
    g = NID.get(c); gf = None
    if g is not None and ni0 is not None and ni0 > 0:
        s = g[(g.end - (e + pd.DateOffset(years=2))).abs() <= pd.Timedelta(days=45)]
        if len(s) and float(s.iloc[0]['val']) > 0: gf = (float(s.iloc[0]['val']) / ni0) ** 0.5 - 1
    FWD[(c, e)] = gf
def status2(y, t, m, wariant):
    c, ak = UR[(y, t)]; ank = ANK.get(c)
    if not ank: return None
    d = m.to_timestamp(how='end'); ok = [(e, f) for e, f in ank if f <= d and e > d - pd.Timedelta(days=460)]
    if not ok: return None
    e = max(x[0] for x in ok); n6, ni0, gr5 = CK[(c, e)]; gf = FWD.get((c, e)); px = CL[t].get(m) if t in CL.columns else None
    g = gr5 if wariant == 'hist' else (max(x for x in (gr5, gf) if x is not None) if (gr5 is not None or gf is not None) else None)
    k7 = bool(g is not None and g > 0 and ni0 is not None and ni0 > 0 and px is not None and pd.notna(px) and 0 < (px * ak / ni0) / (100 * g) < 1)
    return n6 + (1 if k7 else 0)
M0, M1 = pd.Period('2024-12', 'M'), pd.Period('2026-10', 'M')
rows = []
for wariant in ('hist', 'max(hist,fwd2y)'):
    cur, uni = {}, set(); mem_by_m = {}
    for m in pd.period_range(M0, M1, freq='M'):
        y = m.year; st = {t: status2(y, t, m, wariant) for t in UT.get(y, []) if t in AD.columns and pd.notna(AD.loc[m, t])}; mem = {t for t, v in st.items() if v is not None and v >= 6}; mem7 = {t for t, v in st.items() if v == 7}
        uni |= mem; mem_by_m[m] = (mem, mem7)
    mem, mem7 = mem_by_m[M1]
    def zw(ts, a=M0, b=pd.Period('2026-11', 'M')): 
        v = [AD.loc[b, t] / AD.loc[a, t] - 1 for t in ts if t in AD.columns and pd.notna(AD.loc[a, t]) and pd.notna(AD.loc[b, t])]; return (100 * np.mean(v), len(v)) if v else (np.nan, 0)
    pre = len(mem & AUTH) / max(1, len(mem)); rec = len(mem & AUTH) / len(AUTH)
    r = {'wariant PEG': wariant, 'członków X 2026 (≥ 6/7)': len(mem), 'w tym 7/7': len(mem7), 'trafione z listy autora (61)': f'{len(mem & AUTH)} (precyzja {100 * pre:.0f} %, pokrycie {100 * rec:.0f} %)',
         'zwrot od XII 2024: obecni członkowie': f'{zw(mem)[0]:.1f} % ({zw(mem)[1]})', 'zwrot: UNIA wszystkich członków od I 2025': f'{zw(uni)[0]:.1f} % ({zw(uni)[1]})', 'zwrot: lista autora (61) z moich cen': f'{zw(AUTH)[0]:.1f} %'}
    rows.append(r); print(r, flush=True)
out = ['# Reverse engineering 108,3 % (Lower Risk, HelloStocks)', '', 'Skład rekonstruowany z moich kryteriów (top 500 spółek 10-K, sprawozdania PIT; PEG: historia albo max(historia, zrealizowany wzrost zysku 2 l)), porównany z prawdziwą listą 61 spółek autora (zrzuty 29.11.2026).', '', pd.DataFrame(rows).to_markdown(index=False)]
open('../wyniki/r166_reverse_108.md', 'w').write('\n'.join(out) + '\n'); print('KONIEC')
