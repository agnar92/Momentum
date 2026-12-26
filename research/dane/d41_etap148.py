"""Etap 148: analiza filtrów A (metoda z książki) i B (skaner wzrostowy) na panel148.parquet -> research/wyniki/r186_etap148.md.
Protokół: research/protokol.md, etap 148. Uruchom: python3 d41_etap148.py"""
import os, math, numpy as np, pandas as pd
os.chdir(os.path.dirname(os.path.abspath(__file__)))
RNG = np.random.default_rng(148)
NB = 2000
P = pd.read_parquet('ceny_m.parquet'); P['m'] = pd.to_datetime(P['data']).dt.to_period('M'); P = P.drop_duplicates(['t', 'm'])
AP = P.pivot(index='m', columns='t', values='adj').sort_index()
SPY = pd.read_csv('spy_miesieczne.csv'); SPY['m'] = pd.PeriodIndex(SPY.Date, freq='M'); SPY = SPY.set_index('m').SPY
LAST = AP.index.max()
panel = pd.read_parquet('panel148.parquet')
panel['a6'] = panel.a6.fillna(False).astype(bool)
HS = (12, 36, 60)

# ---------- zwroty ----------
cols = {h: np.full(len(panel), np.nan) for h in HS}; spyr = {h: np.full(len(panel), np.nan) for h in HS}
bank = np.zeros(len(panel), bool)
idx = AP.index; pos = {m: i for i, m in enumerate(idx)}
arr = AP.values; tick = {t: j for j, t in enumerate(AP.columns)}
sp = SPY.reindex(idx).values
for n, (t, D) in enumerate(zip(panel.t.values, panel.D.values)):
    j = tick.get(t)
    if j is None: continue
    m0 = pd.Period(pd.Timestamp(D), 'M') + 1
    if m0 not in pos: continue
    i0 = pos[m0]; p0 = arr[i0, j]
    if not np.isfinite(p0) or p0 <= 0: continue
    col = arr[:, j]; valid = np.where(np.isfinite(col))[0]
    lastv = valid.max()
    for h in HS:
        i1 = i0 + h
        if i1 >= len(idx): continue            # horyzont niedokończony
        s0, s1 = sp[i0], sp[i1]
        if np.isfinite(s0) and np.isfinite(s1): spyr[h][n] = s1 / s0 - 1
        if lastv >= i1 and np.isfinite(col[i1]): cols[h][n] = col[i1] / p0 - 1
        elif lastv < i1 and lastv < len(idx) - 2:   # delistowana
            pl = col[lastv]; back = col[max(lastv - 12, 0)] if np.isfinite(col[max(lastv - 12, 0)]) else np.nan
            if np.isfinite(back) and pl <= 0.10 * back: cols[h][n] = -1.0; bank[n] = True
            else: cols[h][n] = pl / p0 - 1
for h in HS: panel[f'r{h}'] = cols[h]; panel[f's{h}'] = spyr[h]
panel['bank'] = bank

# ---------- warunki ----------
def warunki(df, nominal=False, b3q=False):
    cap = df.cap if nominal else df.kap_real
    c = {}
    c['A1'] = df.a1v >= 0.10
    c['A2'] = df.a2v >= 0.10
    c['A3'] = cap >= 2e9
    c['A4'] = df.a4n >= 4
    n = df.a5n
    need = np.where(n < 5, np.ceil(0.8 * n), 4)
    c['A5'] = (df.a5r >= 4) & (df.a5e >= need) & (n >= 3)
    c['A6'] = df.a6
    for k in c: c[k] = c[k].fillna(False)
    f = df.fin
    b = {}
    b['B1'] = (cap >= 5e9)
    b['B2'] = (df.b2v <= 0.5) | f
    b['B3'] = ((df.b3q if b3q else df.b3v) >= (0.1 if b3q else 0.4)) | f
    b['B4'] = (df.b4v > 2) | f
    b['B5'] = (df.b5v > 1) | f
    b['B6'] = df.b6v < 0.10
    b['B7'] = df.b7v >= 0.08
    b['B8'] = df.b8v >= 0.08
    for k in b: b[k] = b[k].fillna(False)
    return c, b
def grupy(df, drop=(), nominal=False, b3q=False, a6=True):
    c, b = warunki(df, nominal, b3q)
    ka = [k for k in c if k not in drop and (a6 or k != 'A6')]; kb = [k for k in b if k not in drop]
    A = pd.Series(True, index=df.index)
    for k in ka: A &= c[k]
    B = pd.Series(True, index=df.index)
    for k in kb: B &= b[k]
    base = c['A3'] if not nominal else (df.cap >= 2e9)
    return {'A': A, 'B': B, 'A∧B': A & B, 'A\\B': A & ~B, 'B\\A': B & ~A, 'baza': base.fillna(False)}

# ---------- metryki ----------
def metr(df, mask, h, dates):
    """na datę: n, średnia nadwyżka vs SPY, mediana nadwyżki, %pokonało, %strata, %podwojenie, p10; zwraca DataFrame po datach."""
    rows = {}
    r, s = df[f'r{h}'], df[f's{h}']
    for D in dates:
        m = mask & (df.D == D) & r.notna() & s.notna()
        x = r[m]; e = x - s[m]
        if len(x) == 0: continue
        rows[D] = dict(n=len(x), exc=e.mean(), med=e.median(), beat=(e > 0).mean(), loss=(x < 0).mean(), dbl=(x >= 1.0).mean(), p10=x.quantile(0.1), ret=x.mean(), spy=s[m].mean())
    return pd.DataFrame(rows).T
def boot(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    if len(v) < 2: return (np.nan, np.nan, np.nan)
    bs = RNG.choice(v, (NB, len(v)), replace=True).mean(1)
    return v.mean(), np.percentile(bs, 2.5), np.percentile(bs, 97.5)
def polowy(v):
    v = np.asarray(v, float); k = len(v) // 2
    return np.nanmean(v[:k]) if k else np.nan, np.nanmean(v[k:]) if len(v) - k else np.nan
def potw(lo, hi, p1, p2):
    return 'TAK' if (lo > 0 or hi < 0) and np.sign(p1) == np.sign(p2) == np.sign((lo + hi) / 2) else 'nie'

def fm(x, d=1, pct=True):
    if not np.isfinite(x): return '–'
    return f'{x * 100:.{d}f}' if pct else f'{x:.{d}f}'

out = []
VI = panel[panel.kind == 'VI']; XII = panel[panel.kind == 'XII']
datesVI = sorted(VI.D.unique())
G = grupy(VI)
nazwy = ['A', 'B', 'A∧B', 'A\\B', 'B\\A', 'baza']
GA6 = grupy(VI, a6=False)
G['A bez A6'] = GA6['A']; G['A bez A6 ∧B'] = GA6['A'] & G['B']

out.append('# Etap 148 — filtr A („metoda z książki”) vs filtr B („skaner wzrostowy”), USA, decyzje 30 VI 2015–2025\n')
out.append('Tylko sprawdzenie, nie rekomendacja. Protokół: `research/protokol.md` (etap 148). Kod: `research/dane/d39_sec_pelne.py`, `d40_cechy148.py`, `d41_etap148.py`.\n')
out.append('**Ograniczenia zakresu (odstępstwa od zlecenia):** brak 30 lat danych — fundamenty z SEC XBRL od 2009, 5-letnie CAGR liczone dopiero od VI 2015; '
           'terminy decyzji VI 2015–2025 (11 dat; 60 m: tylko 2015–2021 = 7 dat, 36 m: 2015–2023 = 9, 12 m: 2015–2025 = 11); n obserwacji = daty, nie spółki. '
           'Obciążenie przeżywalności: uniwersum = spółki z cenami w pliku (patrz protokół). Kryterium „potwierdzone”: CI 95 % bez zera (bootstrap po datach) i ten sam znak w obu połowach dat.\n')
# liczebności
cnt = pd.DataFrame({g: [int(((G[g]) & (VI.D == D)).sum()) for D in datesVI] for g in list(G)}, index=[str(pd.Timestamp(d).date()) for d in datesVI])
out.append('## 0. Liczebność grup na datę (VI)\n'); out.append(cnt.to_markdown() + '\n')

# ---------- tabela główna ----------
out.append('## 1. Grupa × horyzont (VI 2015–2025)\nNadwyżka = zwrot spółki − zwrot SPY (pp), średnia z dat (każda data równa waga); CI = bootstrap po datach (2000); „n dat”; „n śr.” = śr. liczba spółek na datę; <10 spółek na datę = niewiarygodne (⚠).\n')
rowsT = []; MET = {}
for g in list(G):
    for h in HS:
        d = metr(VI, G[g], h, datesVI); MET[(g, h)] = d
        if d.empty: rowsT.append([g, h, 0] + ['–'] * 10); continue
        m, lo, hi = boot(d.exc); p1, p2 = polowy(d.exc.values)
        w = '⚠' if d.n.mean() < 10 else ''
        rowsT.append([g, h, len(d), f'{d.n.mean():.0f}{w}', fm(m), f'[{fm(lo)}; {fm(hi)}]', fm(d.med.mean()), fm(d.beat.mean(), 0), fm(d.loss.mean(), 0), fm(d.dbl.mean(), 0) if h == 60 else '–', fm(d.p10.mean()), potw(lo, hi, p1, p2)])
T = pd.DataFrame(rowsT, columns=['grupa', 'h (m)', 'n dat', 'n śr.', 'nadwyżka śr. pp', 'CI 95 %', 'mediana nadw. pp', '% pokonało SPY', '% strata', '% podwojenie', 'p10 zwrotu %', 'potwierdzone vs SPY'])
out.append(T.to_markdown(index=False) + '\n')

# ---------- vs baza i A vs B ----------
out.append('## 2. Różnice między grupami (pp nadwyżki, po datach; CI bootstrap; potwierdzone = CI bez zera + ten sam znak w obu połowach)\n')
def roznica(g1, g2, h):
    a, b = MET[(g1, h)], MET[(g2, h)]
    j = a.index.intersection(b.index); d = (a.exc[j] - b.exc[j])
    if len(d) < 2: return ['–'] * 3
    m, lo, hi = boot(d); p1, p2 = polowy(d.values)
    return [fm(m), f'[{fm(lo)}; {fm(hi)}]', potw(lo, hi, p1, p2)]
pairs = [('A', 'baza'), ('B', 'baza'), ('A∧B', 'baza'), ('A', 'B'), ('A∧B', 'A'), ('A∧B', 'B'), ('A\\B', 'B\\A'), ('A bez A6', 'baza')]
R2 = []
for g1, g2 in pairs:
    for h in HS: R2.append([f'{g1} − {g2}', h] + roznica(g1, g2, h))
out.append(pd.DataFrame(R2, columns=['różnica', 'h (m)', 'pp', 'CI 95 %', 'potwierdzone']).to_markdown(index=False) + '\n')

# ---------- podokresy i bez 2019+ ----------
out.append('## 3. Podokresy (daty decyzji) i tabela bez lat 2019–2026\nPodokresy wg daty decyzji (zamiast dekad): 2015–2018 / 2019–2022 / 2023–2025. „Bez 2019–2026” = tylko decyzje 2015–2018. Średnia nadwyżka vs SPY, pp (n dat).\n')
per = {'2015–2018': (2015, 2018), '2019–2022': (2019, 2022), '2023–2025': (2023, 2025)}
R3 = []
for g in ['A', 'B', 'A∧B', 'baza']:
    for h in HS:
        d = MET[(g, h)]
        if d.empty: continue
        row = [g, h]
        for nm, (y0, y1) in per.items():
            x = d[(pd.to_datetime(d.index).year >= y0) & (pd.to_datetime(d.index).year <= y1)]
            row.append(f'{fm(x.exc.mean())} ({len(x)})' if len(x) else '–')
        x = d[pd.to_datetime(d.index).year <= 2018]
        if len(x) >= 2:
            m, lo, hi = boot(x.exc); row.append(f'{fm(m)} [{fm(lo)}; {fm(hi)}]')
        else: row.append('–')
        R3.append(row)
out.append(pd.DataFrame(R3, columns=['grupa', 'h (m)'] + list(per) + ['bez 2019–2026: śr. [CI]']).to_markdown(index=False) + '\n')

# ---------- portfele ----------
out.append('## 4. Portfele równych wag, coroczny rebalans (VI → VI), koszt 0,4 %/rok (pełny obrót)\nŚcieżka miesięczna; wypadająca spółka trzymana po ostatniej cenie, upadłość = −100 %. Pusta grupa = gotówka 0 %. SPY = bench. Okres VI 2015 → VII 2026.\n')
def sciezka(mask, df):
    vals = []
    for D in datesVI:
        m = mask & (df.D == D)
        sub = df[m]
        m0 = pd.Period(pd.Timestamp(D), 'M') + 1; i0 = pos[m0]; i1 = min(i0 + 12, len(idx) - 1)
        if i1 - i0 < 12: break
        paths = []
        for t, b in zip(sub.t, sub.bank):
            j = tick.get(t)
            if j is None: continue
            c = pd.Series(arr[i0:i1 + 1, j])
            if not np.isfinite(c.iloc[0]): continue
            c = c.ffill() / c.iloc[0]
            if b: c[c.index > c.last_valid_index()] = c; c.iloc[-1] = 0.0 if c.isna().sum() == 0 else c.iloc[-1]
            paths.append(c.values)
        if paths: v = np.nanmean(np.array(paths), 0)
        else: v = np.ones(13)
        r = v[1:] / v[:-1] - 1; r = r.copy(); r[0] -= 0.004 if paths else 0
        vals.extend(r)
    return np.array(vals)
def stat(r):
    if len(r) == 0: return ['–'] * 5
    w = np.cumprod(1 + r); yrs = len(r) / 12
    cagr = w[-1] ** (1 / yrs) - 1; sd = r.std(ddof=1) * math.sqrt(12); dd = (w / np.maximum.accumulate(np.r_[1, w])[1:] - 1).min()
    return [fm(cagr), fm(sd), fm(dd, 0), f'{(r.mean() * 12) / sd:.2f}' if sd > 0 else '–', len(r) // 12]
R4 = []
spy_r = []
for D in datesVI:
    m0 = pd.Period(pd.Timestamp(D), 'M') + 1; i0 = pos[m0]
    if i0 + 12 >= len(idx): break
    s = sp[i0:i0 + 13]; spy_r.extend(s[1:] / s[:-1] - 1)
spy_r = np.array(spy_r); R4.append(['SPY'] + stat(spy_r))
for g in ['A', 'B', 'A∧B', 'baza', 'A bez A6']:
    R4.append([g] + stat(sciezka(G[g], VI)))
out.append(pd.DataFrame(R4, columns=['portfel', 'CAGR %', 'odch. std %', 'max DD %', 'Sharpe (rf=0)', 'lat']).to_markdown(index=False) + '\n')

# ---------- odporność ----------
out.append('## 5. Odporność (średnia nadwyżka vs SPY, pp, CI; n śr. spółek na datę) — grupy A, B, A∧B\n')
def linia(nazwa, GG, ks=('A', 'B', 'A∧B')):
    row = [nazwa]
    for g in ks:
        for h in (36, 60):
            d = metr(VI, GG[g], h, datesVI)
            if d.empty: row.append('–'); continue
            m, lo, hi = boot(d.exc); row.append(f'{fm(m)} [{fm(lo)};{fm(hi)}] n={d.n.mean():.0f}')
    return row
cols5 = ['wariant'] + [f'{g} {h}m' for g in ('A', 'B', 'A∧B') for h in (36, 60)]
R5 = [linia('bazowy', G), linia('progi nominalne (bez CPI)', grupy(VI, nominal=True)), linia('A bez A6', GA6), linia('B3 = CFO kw./dług ≥ 0,1', grupy(VI, b3q=True))]
for k in ['B1', 'B2', 'B3', 'B4', 'B5', 'B6', 'B7', 'B8']: R5.append(linia(f'B bez {k}', grupy(VI, drop=(k,))))
for k in ['A1', 'A2', 'A3', 'A4', 'A5', 'A6']: R5.append(linia(f'A bez {k}', grupy(VI, drop=(k,))))
out.append(pd.DataFrame(R5, columns=cols5).to_markdown(index=False) + '\n')
tech = VI.tech
Gt = {'A∧B tech': G['A∧B'] & tech, 'A∧B nie-tech': G['A∧B'] & ~tech}
R5b = []
for g, mk in Gt.items():
    for h in HS:
        d = metr(VI, mk, h, datesVI)
        if d.empty: R5b.append([g, h, 0, '–', '–']); continue
        m, lo, hi = boot(d.exc); R5b.append([g, h, len(d), f'{d.n.mean():.1f}', f'{fm(m)} [{fm(lo)}; {fm(hi)}]'])
out.append('**A∧B: spółki technologiczne vs pozostałe**\n\n' + pd.DataFrame(R5b, columns=['grupa', 'h', 'n dat', 'n śr.', 'nadwyżka [CI]']).to_markdown(index=False) + '\n')

# ---------- grudzień ----------
datesXII = sorted(XII.D.unique()); GX = grupy(XII)
R6 = []
for g in ['A', 'B', 'A∧B', 'baza']:
    for h in HS:
        d = metr(XII, GX[g], h, datesXII)
        if d.empty: continue
        m, lo, hi = boot(d.exc); R6.append([g, h, len(d), f'{d.n.mean():.0f}', f'{fm(m)} [{fm(lo)}; {fm(hi)}]'])
out.append('## 6. Daty decyzji w XII (odporność na wybór daty)\n\n' + pd.DataFrame(R6, columns=['grupa', 'h', 'n dat', 'n śr.', 'nadwyżka [CI]']).to_markdown(index=False) + '\n')

# ---------- pokrycie danych ----------
cov = VI[['a1v', 'a2v', 'a5r', 'a4n', 'a6', 'b2v', 'b3v', 'b4v', 'b5v', 'b6v', 'b7v', 'b8v']].notna().mean().round(2)
out.append('## 7. Pokrycie danych (udział spółek z policzoną cechą, daty VI)\n\n' + cov.to_frame('pokrycie').T.to_markdown() + '\n')
open('../wyniki/r186_etap148.md', 'w').write('\n'.join(out))
print('\n'.join(out))
