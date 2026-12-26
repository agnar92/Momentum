"""Etap 174: wskaźniki fundamentalne PIT (styczeń, fakty złożone do 31 I) -> cechy174.parquet."""
import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
import d102_sec_wszystko as Q
X = pd.read_parquet('uniwersum174.parquet'); d = pd.read_parquet('sec_roczne174.parquet').sort_values(['k', 'end', 'pr', 'filed'], ascending=[True, True, True, False])
SP = pd.read_parquet('splity.parquet'); SP['data'] = pd.to_datetime(SP.data); SPL = {t: g for t, g in SP.groupby('t')}; by = {c: g for c, g in d.groupby('cik')}
P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.to_datetime(P.data).dt.to_period('M'); P = P[P.t.isin(set(X.t))].drop_duplicates(['t', 'ym'], keep='last')
A = P.pivot(index='ym', columns='t', values='adj'); A = A.where(A > 0); A = A.where(~(A.pct_change(fill_method=None) > 4)); R = A.pct_change(fill_method=None)
rows = []
for r in X.itertuples():
    D = pd.Timestamp(r.rok, 1, 31); cs = Q.DOD.get(r.t) or [int(r.cik)]; g = pd.concat([by[c] for c in cs if c in by]) if any(c in by for c in cs) else None; w = dict(rok=r.rok, t=r.t, kap=r.kap)
    jan = pd.Period(f'{r.rok}-01', 'M')
    if r.t not in A or pd.isna(A.at[jan, r.t]): continue
    p = A[r.t]; w['mom12_1'] = p.get(jan - 1, np.nan) / p.get(jan - 12, np.nan) - 1; v = R[r.t].loc[jan - 35:jan]; w['zmiennosc'] = v.std() if v.notna().sum() >= 24 else np.nan; w['wielkosc'] = r.kap
    if g is not None:
        g = g[g.filed <= D]
        if len(cs) > 1: g = g.sort_values(['k', 'end', 'pr', 'filed'], ascending=[True, True, True, False])
        g = g.drop_duplicates(['k', 'end']); ends = g[g.k == 'ni'].end
        if len(ends) and (D - ends.max()).days <= 480:
            e0 = ends.max(); g = g.assign(b=((e0 - g.end).dt.days / 365.25)); g['n'] = g.b.round(); g = g[(g.b - g.n).abs() < 0.075]; V = {(k, int(n)): x for k, n, x in zip(g.k, g.n, g.val)}
            s = SPL.get(r.t)
            if s is not None:
                for k, n, f in zip(g.k, g.n, g.filed):
                    if k == 'wad': V[(k, int(n))] *= s[(s.data > f) & (s.data <= D)].mnoznik.prod()
            q = lambda k, n=0: V.get((k, n), np.nan); z = lambda k, n=0: V.get((k, n), 0.0)
            div = lambda a, b: a / b if b and b > 0 else np.nan; rv, ni, eb, oc, ak, eq = q('rev'), q('ni'), q('ebit'), q('ocf'), q('akt'), q('eq')
            gp = lambda n: q('gp', n) if ('gp', n) in V else q('rev', n) - q('koszt', n); sga = q('sga') if ('sga', 0) in V else q('sm') + z('ga')
            debt = lambda n: z('dlt', n) + z('dkr', n); cash = z('cash') + z('inw'); cx = q('capex'); fcf = oc - cx; tax = min(max(div(q('pod'), q('przed')), 0), .35) if div(q('pod'), q('przed')) == div(q('pod'), q('przed')) else .21
            zob = q('zob') if ('zob', 0) in V else ak - eq; inv = eq + debt(0) - cash; ev = r.kap + debt(0) - cash
            cagr = lambda f, n: (f(0) / f(n)) ** (1 / n) - 1 if f(0) > 0 and f(n) > 0 else (-1.0 if f(n) > 0 and f(0) <= 0 else np.nan)
            Rv, Ni, Eb = (lambda n: q('rev', n)), (lambda n: q('ni', n)), (lambda n: q('ebit', n)); Fc = lambda n: q('ocf', n) - q('capex', n); Ep = lambda n: q('ni', n) / q('wad', n) if q('wad', n) > 0 else np.nan
            gr = [Rv(i) / Rv(i + 1) - 1 if Rv(i + 1) > 0 else np.nan for i in range(5)]; roas = [Ni(i) / q('akt', i) if q('akt', i) > 0 else np.nan for i in range(5)]; ok = lambda l, m: sum(np.isfinite(l)) >= m
            nig = [Ni(i) - Ni(i + 1) for i in range(5)]; opm = [Eb(i) / Rv(i) if Rv(i) > 0 else np.nan for i in range(5)]; ch = lambda n: div(q('wad'), q('wad', n)) - 1
            w.update(marza_brutto=div(gp(0), rv), marza_oper=div(eb, rv), marza_netto=div(ni, rv), marza_fcf=div(fcf, rv), marza_ocf=div(oc, rv), roe=div(ni, eq), roa=div(ni, ak), roic=div(eb * (1 - tax), inv), roce=div(eb, ak - q('zkr')), gp_aktywa=div(gp(0), ak), ocf_aktywa=div(oc, ak), fcf_aktywa=div(fcf, ak), ebit_aktywa=div(eb, ak),
                accruals=div(ni - oc, ak), sga_gp=(sga / gp(0) if gp(0) > 0 else (9 if gp(0) <= 0 else np.nan)), rd_przych=div(z('rd'), rv), capex_przych=div(cx, rv), capex_ocf=(cx / oc if oc > 0 else (9 if oc <= 0 else np.nan)), sbc_przych=div(z('sbc'), rv), obrot_aktywow=div(rv, ak), wartosc_firmy_akt=div(z('gw'), ak),
                przych_1r=gr[0], przych_3l=cagr(Rv, 3), przych_5l=cagr(Rv, 5), zysk_1r=cagr(Ni, 1), zysk_3l=cagr(Ni, 3), eps_3l=cagr(Ep, 3), eps_5l=cagr(Ep, 5), ebit_3l=cagr(Eb, 3), fcf_3l=cagr(Fc, 3), przysp_przych=gr[0] - np.nanmean(gr[1:4]) if ok(gr[1:4], 2) else np.nan,
                zm_marzy_brutto=div(gp(0), rv) - div(gp(1), Rv(1)), zm_marzy_oper3=opm[0] - opm[3], lata_przych=np.sum(np.array(gr) > 0) if ok(gr, 5) else np.nan, lata_zysku=np.sum(np.array(nig) > 0) if ok(nig, 5) else np.nan, lata_przych10=np.sum(np.array(gr) > .1) if ok(gr, 5) else np.nan, wzrost_aktywow=cagr(lambda n: q('akt', n), 1), wzrost_kapitalu3=cagr(lambda n: q('eq', n), 3),
                zm_roa=np.nanstd(roas) if ok(roas, 4) else np.nan, zm_przych=np.nanstd(gr) if ok(gr, 4) else np.nan, min_marza_oper5=np.nanmin(opm) if ok(opm, 4) else np.nan,
                dlug_kapital=(debt(0) / eq if eq > 0 else (99 if eq <= 0 else np.nan)), dlug_aktywa=div(debt(0), ak), zob_aktywa=div(zob, ak), dlug_ebit=(debt(0) / eb if eb > 0 else (99 if eb <= 0 else np.nan)), pokrycie_ods=(eb / z('int') if z('int') > 0 else (999 if eb > 0 else np.nan)), plynnosc=div(q('ao'), q('zkr')), gotowka_akt=div(cash, ak), gotowka_netto_kap=div(cash - debt(0), r.kap), fcf_zob=div(fcf, zob),
                stopa_dyw=z('dyw') / r.kap, stopa_skupu=(z('bb') - z('emi')) / r.kap, stopa_wyplat=(z('dyw') + z('bb') - z('emi')) / r.kap, zm_akcji1=ch(1), zm_akcji3=ch(3),
                ep=ni / r.kap, fcf_p=fcf / r.kap, ocf_p=oc / r.kap, sp=rv / r.kap, bp=eq / r.kap, ebit_ev=div(eb, ev), gp_ev=div(gp(0), ev), gp_p=gp(0) / r.kap)
            w['peg'] = (r.kap / ni) / (100 * w['eps_3l']) if ni > 0 and w['eps_3l'] > 0 else (99 if np.isfinite(ni) and np.isfinite(w['eps_3l']) else np.nan)
            F = [ni > 0, oc > 0, roas[0] > roas[1], oc > ni, debt(0) / ak <= debt(1) / q('akt', 1) if ak and q('akt', 1) else False, div(q('ao'), q('zkr')) > div(q('ao', 1), q('zkr', 1)), ch(1) <= .005, w['zm_marzy_brutto'] > 0, div(rv, ak) > div(Rv(1), q('akt', 1))]; w['f_score'] = float(sum(map(bool, F)))
    rows.append(w)
F = pd.DataFrame(rows).replace([np.inf, -np.inf], np.nan); F.to_parquet('cechy174.parquet', index=False); print(F.shape); print((F.groupby('rok').count() / F.groupby('rok').t.count().values[:, None]).loc[[2012, 2014, 2018, 2022, 2026]].T.round(2).to_string())
