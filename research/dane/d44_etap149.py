"""Etap 149: filtr C (krótka lista) vs A, B. Protokół: research/protokol.md, etap 149. Uruchom: python3 d44_etap149.py"""
import itertools
exec(open('d41_etap148.py').read().split("out = []\nVI = ")[0])
def warC(df):
    c = {}
    c['C1'] = (df.c1n > df.c1o)
    c['C2'] = (df.c2v < 2) | df.c2v.isna()
    c['C3'] = (df.b5v > 1) | df.b5v.isna() | df.fin
    c['C4'] = ~((df.c4n >= 3)) | df.c4n.isna()
    c['C5'] = ~(df.c5r <= 0.5) | df.c5r.isna()
    for k in c: c[k] = c[k].fillna(False)
    return c
def grupyC(df, drop=(), nominal=False):
    base = grupy(df, nominal=nominal); cc = warC(df)
    A, B = base['A'], base['B']
    C = A.copy()
    for k in cc:
        if k not in drop: C &= cc[k]
    C0 = A.copy()
    for k in cc:
        if k != 'C5': C0 &= cc[k]
    # jedna spółka na firmę (cik) w C i C0: zostaje większa kapitalizacja
    def dedup(m):
        s = df[m].sort_values('cap', ascending=False).drop_duplicates(['cik', 'D'])
        return df.index.isin(s.index) & m.values
    C = pd.Series(dedup(C), index=df.index); C0 = pd.Series(dedup(C0), index=df.index)
    return {'A': A, 'B': B, 'C': C, 'C0': C0, 'A∧B': A & B, 'C∧B': C & B, 'C\\B': C & ~B, 'B\\C': B & ~C, 'baza': base['baza']}
VI = panel[panel.kind == 'VI']; dates = sorted(VI.D.unique())
G = grupyC(VI); names = list(G)
out = ['# Etap 149 — filtr C („krótka lista”) vs A i B, USA, decyzje 30 VI 2015–2025\n', 'Tylko sprawdzenie. Protokół: `research/protokol.md` (etap 149); dane, odstępstwa i ograniczenia jak w etapie 148 (`r186_etap148.md`). C5 = przybliżenie (g historyczne). W danych jest jeden wiersz na `cik`, więc reguła „jedna spółka na firmę” nic nie zmienia.\n']
cnt = pd.DataFrame({g: [int((G[g] & (VI.D == D)).sum()) for D in dates] for g in names}, index=[str(pd.Timestamp(d).date()) for d in dates])
out.append('## 1. Liczba spółek w grupie na datę (⚠ < 8 = mało wiarygodne)\n\n' + cnt.to_markdown() + '\n')
MET = {}; rows = []
for g in names:
    for h in HS:
        d = metr(VI, G[g], h, dates); MET[(g, h)] = d
        if d.empty: continue
        m, lo, hi = boot(d.exc); p1, p2 = polowy(d.exc.values)
        rows.append([g, h, len(d), f'{d.n.mean():.0f}' + ('⚠' if d.n.mean() < 8 else ''), fm(m), f'[{fm(lo)}; {fm(hi)}]', fm(d.med.mean()), fm(d.beat.mean(), 0), fm(d.loss.mean(), 0), fm(d.dbl.mean(), 0) if h == 60 else '–', fm(d.p10.mean()), potw(lo, hi, p1, p2)])
out.append('## 2. Grupa × horyzont (nadwyżka nad SPY, pp; średnia po datach; CI bootstrap po datach)\n\n' + pd.DataFrame(rows, columns=['grupa', 'h', 'n dat', 'n śr.', 'nadwyżka pp', 'CI 95 %', 'mediana pp', '% pokonało', '% strata', '% podwojenie', 'p10 %', 'potw. vs SPY']).to_markdown(index=False) + '\n')
def rz(g1, g2, h, M=MET):
    a, b = M.get((g1, h)), M.get((g2, h))
    if a is None or b is None or a.empty or b.empty: return None
    j = a.index.intersection(b.index)
    if len(j) < 2: return None
    d = a.exc[j] - b.exc[j]; m, lo, hi = boot(d); p1, p2 = polowy(d.values)
    ok = (lo > 0 or hi < 0) and np.sign(p1) == np.sign(p2) == np.sign(m)
    return [f'{g1} − {g2}', h, fm(m), f'[{fm(lo)}; {fm(hi)}]', 'POTWIERDZONE' if ok else 'niepotwierdzone']
key = [('C', 'A'), ('C', 'B'), ('C∧B', 'C'), ('C∧B', 'B'), ('C', 'C0'), ('C0', 'A'), ('C', 'baza'), ('C∧B', 'A')]
out.append('## 3. Różnice kluczowe (pp nadwyżki nad SPY)\n\n' + pd.DataFrame([r for a, b in key for h in HS if (r := rz(a, b, h))], columns=['różnica', 'h', 'pp', 'CI 95 %', 'ocena']).to_markdown(index=False) + '\n')
allp = [r for a, b in itertools.combinations(names, 2) for h in HS if (r := rz(a, b, h))]
out.append('## 4. Wszystkie pary z listy 5C (różnica nadwyżki nad SPY)\n\n' + pd.DataFrame(allp, columns=['różnica', 'h', 'pp', 'CI 95 %', 'ocena']).to_markdown(index=False) + '\n')
# odporność: bez każdego warunku C
MR = {}; rows = []
for k in ['C1', 'C2', 'C3', 'C4', 'C5']:
    Gd = grupyC(VI, drop=(k,))
    for h in (36, 60):
        MR[(f'C bez {k}', h)] = metr(VI, Gd['C'], h, dates)
for k in ['C1', 'C2', 'C3', 'C4', 'C5']:
    for h in (36, 60):
        d = MR[(f'C bez {k}', h)]; m, lo, hi = boot(d.exc)
        MET[(f'C bez {k}', h)] = d
        r = rz(f'C bez {k}', 'A', h, MET)
        rows.append([f'C bez {k}', h, f'{d.n.mean():.0f}', f'{fm(m)} [{fm(lo)}; {fm(hi)}]', r[2] + ' ' + r[3], r[4]])
for h in (36, 60):
    d = MET[('C', h)]; m, lo, hi = boot(d.exc); r = rz('C', 'A', h)
    rows.append(['C (pełny)', h, f'{d.n.mean():.0f}', f'{fm(m)} [{fm(lo)}; {fm(hi)}]', r[2] + ' ' + r[3], r[4]])
out.append('## 5. Odporność: C bez każdego z pięciu warunków (nadwyżka nad SPY i różnica względem samego A)\n\n' + pd.DataFrame(rows, columns=['wariant', 'h', 'n śr.', 'nadwyżka [CI]', 'różnica vs A [CI]', 'ocena vs A']).to_markdown(index=False) + '\n')
# bez 2019+
r3 = []
for g in ['A', 'B', 'C', 'C0', 'C∧B']:
    for h in HS:
        d = MET[(g, h)]; x = d[pd.to_datetime(d.index).year <= 2018]
        if len(x) >= 2: m, lo, hi = boot(x.exc); r3.append([g, h, len(x), f'{x.n.mean():.0f}', f'{fm(m)} [{fm(lo)}; {fm(hi)}]'])
out.append('## 6. Tylko decyzje 2015–2018 (bez 2019–2026)\n\n' + pd.DataFrame(r3, columns=['grupa', 'h', 'n dat', 'n śr.', 'nadwyżka [CI]']).to_markdown(index=False) + '\n')
# XII
XII = panel[panel.kind == 'XII']; dX = sorted(XII.D.unique()); GX = grupyC(XII); MX = {}; r4 = []
for g in ['A', 'B', 'C', 'C0', 'C∧B', 'baza']:
    for h in HS:
        d = metr(XII, GX[g], h, dX); MX[(g, h)] = d
        if len(d) >= 2: m, lo, hi = boot(d.exc); r4.append([g, h, len(d), f'{d.n.mean():.0f}', f'{fm(m)} [{fm(lo)}; {fm(hi)}]'])
rx = [r for a, b in [('C', 'A'), ('C', 'B'), ('C∧B', 'C'), ('C∧B', 'B')] for h in HS if (r := rz(a, b, h, MX))]
out.append('## 7. Daty decyzji XII\n\n' + pd.DataFrame(r4, columns=['grupa', 'h', 'n dat', 'n śr.', 'nadwyżka [CI]']).to_markdown(index=False) + '\n\n' + pd.DataFrame(rx, columns=['różnica', 'h', 'pp', 'CI 95 %', 'ocena']).to_markdown(index=False) + '\n')
# portfele
def sciezka2(mask):
    vals = []
    for D in dates:
        sub = VI[mask & (VI.D == D)]; m0 = pd.Period(pd.Timestamp(D), 'M') + 1; i0 = pos[m0]
        if i0 + 12 >= len(idx): break
        ps = []
        for t, bk in zip(sub.t, sub.bank):
            j = tick.get(t)
            if j is None: continue
            cc = pd.Series(arr[i0:i0 + 13, j])
            if not np.isfinite(cc.iloc[0]): continue
            cc = cc.ffill() / cc.iloc[0]
            if bk: cc.iloc[-1] = 0.0
            ps.append(cc.values)
        v = np.nanmean(ps, 0) if ps else np.ones(13); r = v[1:] / v[:-1] - 1; r = r.copy()
        if ps: r[0] -= 0.004
        vals.extend(r)
    return np.array(vals)
def st(r):
    w = np.cumprod(1 + r); sd = r.std(ddof=1) * 12 ** .5
    return [fm(w[-1] ** (12 / len(r)) - 1), fm(sd), fm((w / np.maximum.accumulate(np.r_[1, w])[1:] - 1).min(), 0), f'{r.mean() * 12 / sd:.2f}']
spy_r = []
for D in dates:
    i0 = pos[pd.Period(pd.Timestamp(D), 'M') + 1]
    if i0 + 12 >= len(idx): break
    s = sp[i0:i0 + 13]; spy_r.extend(s[1:] / s[:-1] - 1)
P = [['SPY'] + st(np.array(spy_r))] + [[g] + st(sciezka2(G[g])) for g in ['A', 'B', 'C', 'C0', 'C∧B', 'baza']]
out.append('## 8. Portfele równych wag (roczny rebalans VI→VI, koszt 0,4 %/rok; VI 2015 → VII 2026)\n\n' + pd.DataFrame(P, columns=['portfel', 'CAGR %', 'std %', 'max DD %', 'Sharpe']).to_markdown(index=False) + '\n')
cov = VI[['c1n', 'c1o', 'c2v', 'c4n', 'c5r', 'b5v']].notna().mean().round(2)
out.append('## 9. Pokrycie nowych cech (VI, wszystkie spółki)\n\n' + cov.to_frame('pokrycie').T.to_markdown() + '\n')
open('../wyniki/r187_etap149.md', 'w').write('\n'.join(out)); print('\n'.join(out))
