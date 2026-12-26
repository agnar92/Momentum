"""Etap 148: panel cech filtrów A i B (point-in-time) dla spółek 10-K z uniwersum, daty decyzji VI i XII 2015–2025 -> panel148.parquet.
Protokół: research/protokol.md, etap 148."""
import os, sys, bisect, math, numpy as np, pandas as pd
os.chdir(os.path.dirname(os.path.abspath(__file__)))
ORD = lambda s: pd.Timestamp(s).toordinal()
T = {'rev': ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'SalesRevenueNet', 'SalesRevenueGoodsNet', 'SalesRevenueServicesNet'],
     'ebit': ['OperatingIncomeLoss'], 'int': ['InterestExpense', 'InterestExpenseDebt', 'InterestAndDebtExpense', 'InterestExpenseNonoperating'],
     'ni': ['NetIncomeLoss', 'ProfitLoss'], 'eps': ['EarningsPerShareDiluted'], 'ocf': ['NetCashProvidedByUsedInOperatingActivities'], 'bb': ['PaymentsForRepurchaseOfCommonStock']}
INSTK = {'akt', 'ao', 'zkr', 'zob', 'eq', 'dlt', 'dlc', 'dkr'}
ANN, YTD = (350, 380), (80, 285)
class Co:
    def __init__(self, g):
        self.fle, self.fend, self.ins = {}, {}, {}
        tmp = {}
        for r in g.itertuples(index=False):
            e = ORD(r.end); f = ORD(r.filed)
            if r.k in INSTK:
                lag = 90 if str(r.form).startswith('10-K') else 45
                self.ins.setdefault((r.k, r.tag), {}).setdefault(e, []).append((f, max(f, e + lag), r.val)); continue
            s = ORD(r.start); lag = 90 if e - s >= 350 else 45
            rank = T[r.k].index(r.tag); key = (r.k, s, e)
            tmp.setdefault(key, (0, []))[1].append((f, max(f, e + lag), r.val, rank))
        for (k, s, e), (rank, ent) in tmp.items():
            self.fle.setdefault(k, {}).setdefault(e, []).append((s, sorted(set(ent))))
        for k in self.fle: self.fend[k] = sorted(self.fle[k])
        for d in self.ins.values():
            for e in d: d[e] = sorted(set(d[e]))
    @staticmethod
    def pick(ent, D, mode='first'):
        c = [x for x in ent if x[1] <= D]
        if not c: return np.nan
        rk = min(x[3] if len(x) > 3 else 0 for x in c); c = [x for x in c if (x[3] if len(x) > 3 else 0) == rk]
        return c[0][2] if mode == 'first' else c[-1][2]
    def flows(self, k, e, dc, tol=8):
        ends = self.fend.get(k)
        if not ends: return []
        i = bisect.bisect_left(ends, e - tol); out = []
        while i < len(ends) and ends[i] <= e + tol:
            for s, ent in self.fle[k][ends[i]]:
                if dc[0] <= ends[i] - s <= dc[1]: out.append((s, ends[i], ent))
            i += 1
        return out
    def ann(self, k, e, D, mode='first', tol=8):
        for s, ee, ent in self.flows(k, e, ANN, tol):
            v = self.pick(ent, D, mode)
            if np.isfinite(v): return v
        return np.nan
    def ttm(self, k, E, D, mode='first'):
        v = self.ann(k, E, D, mode)
        if np.isfinite(v): return v
        for s, e, ent in self.flows(k, E, YTD):
            y = self.pick(ent, D, mode); d = e - s
            if not np.isfinite(y): continue
            fy = self.ann(k, s - 1, D, mode)
            pr = np.nan
            for s2, e2, ent2 in self.flows(k, E - 365, (d - 12, d + 12), 12):
                if abs(s2 - (s - 365)) <= 12: pr = self.pick(ent2, D, mode); break
            if np.isfinite(fy) and np.isfinite(pr): return y + fy - pr
        return np.nan
    def qtr(self, k, E, D):
        for s, e, ent in self.flows(k, E, (80, 285)):
            y = self.pick(ent, D)
            if not np.isfinite(y): continue
            if e - s <= 100: return y
            for s2, e2, ent2 in self.flows(k, E - 91, (60, 285), 12):
                if s2 == s:
                    p = self.pick(ent2, D)
                    if np.isfinite(p): return y - p
        return np.nan
    def inst(self, k, tag, e, D, tol=8, mode='first'):
        d = self.ins.get((k, tag))
        if not d: return np.nan
        for ee in range(e - tol, e + tol + 1):
            if ee in d:
                v = self.pick(d[ee], D, mode)
                if np.isfinite(v): return v
        return np.nan
    def e_now(self, D):
        best = 0
        for k in ('ni', 'rev'):
            for e in reversed(self.fend.get(k, [])):
                if e > D: continue
                if e <= best: break
                if any(self.pick(ent, D) == self.pick(ent, D) for s, ent in self.fle[k][e] if min(x[1] for x in ent) <= D): best = e; break
        return best or None
    def e_ann(self, D):
        best = None
        for e in reversed(self.fend.get('ni', [])):
            if e > D: continue
            for s, ent in self.fle['ni'][e]:
                if ANN[0] <= e - s <= ANN[1] and ent[0][1] <= D: return e
        return best
    def debt(self, E, D):
        g = lambda tag: self.inst('dlt' if tag.startswith('LongTerm') and 'Current' not in tag else 'dlc' if tag == 'LongTermDebtCurrent' else 'dkr', tag, E, D)
        lt = g('LongTermDebtNoncurrent'); tot = np.nan
        if not np.isfinite(lt):
            tot = g('LongTermDebt'); lt = tot if np.isfinite(tot) else g('LongTermNotesPayable')
        dc = self.inst('dkr', 'DebtCurrent', E, D)
        if not np.isfinite(dc):
            parts = [x for x in (self.inst('dlc', 'LongTermDebtCurrent', E, D) if not np.isfinite(tot) else np.nan, self.inst('dkr', 'ShortTermBorrowings', E, D), self.inst('dkr', 'CommercialPaper', E, D)) if np.isfinite(x)]
            dc = sum(parts) if parts else np.nan
        if not np.isfinite(lt) and not np.isfinite(dc): return np.nan
        return (lt if np.isfinite(lt) else 0.0) + (dc if np.isfinite(dc) else 0.0)
    def bal(self, k, E, D, tags):
        for t in tags:
            v = self.inst(k, t, E, D)
            if np.isfinite(v): return v
        return np.nan
def ohlson(akt, zob, ao, zkr, ni, ni1, ocf):
    if not all(np.isfinite([akt, zob, ao, zkr, ni, ni1, ocf])) or akt <= 0 or zob <= 0 or ao <= 0: return np.nan
    O = (-1.32 - 0.407 * math.log(akt / 1e6 / 6) + 6.03 * zob / akt - 1.43 * (ao - zkr) / akt + 0.0757 * zkr / ao - 1.72 * (1.0 if zob > akt else 0.0)
         - 2.37 * ni / akt - 1.83 * ocf / zob + 0.285 * (1.0 if ni < 0 and ni1 < 0 else 0.0) - 0.521 * ((ni - ni1) / (abs(ni) + abs(ni1)) if abs(ni) + abs(ni1) > 0 else 0.0))
    return 1 / (1 + math.exp(-O))
if __name__ == '__main__':
    SMALL = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    S = pd.read_parquet('sec_pelne.parquet'); S = S[S.cik.isin(set(pd.read_parquet('uniwersum.parquet').query('k10').cik))]
    U = pd.read_parquet('uniwersum.parquet'); U = U[U.k10 & ~U.sic.fillna('').str[:4].isin(['6770', '6798', '6726', '6722'])]
    if SMALL: S = S[S.cik.isin(sorted(S.cik.unique())[:SMALL])]
    cpi = pd.read_csv('/tmp/cpi.csv'); cpi['m'] = pd.to_datetime(cpi.observation_date).dt.to_period('M'); CPI = cpi.set_index('m').CPIAUCSL; CREF = CPI.iloc[-1]
    P = pd.read_parquet('ceny_m.parquet'); P['m'] = pd.to_datetime(P['data']).dt.to_period('M'); P = P.drop_duplicates(['t', 'm'])
    AP = P.pivot(index='m', columns='t', values='adj').sort_index(); RP = P.pivot(index='m', columns='t', values='close').sort_index()
    SPL = {t: (np.array([ORD(x) for x in g.data]), g.mnoznik.values) for t, g in pd.read_parquet('splity.parquet').groupby('t')}
    DV = pd.read_parquet('dywidendy.parquet'); DV = DV[DV.wartosc > 0]; DVY = set(zip(DV.t, pd.to_datetime(DV.data).dt.year))
    AK = pd.read_parquet('akcje_sec.parquet'); AK = AK[AK.zrodlo == 'dei']; AKD = {c: (np.array([ORD(x) for x in g.end]), g.val.values) for c, g in AK.sort_values('end').groupby('cik')}
    def shares(c, t, x, D, tol=150, adj=True):
        a = AKD.get(c)
        if a is None: return np.nan
        i = np.abs(a[0] - x).argmin()
        if abs(a[0][i] - x) > tol: return np.nan
        v = a[1][i]
        if adj and t in SPL:
            d, m = SPL[t]; v = v * np.prod(m[(d > a[0][i]) & (d <= D)])
        return v
    FIN = lambda sic: str(sic)[:2] in ('60', '61', '62', '63', '64', '65', '67') if sic == sic and sic else False
    TECH = lambda sic: sic == sic and sic and (3570 <= int(str(sic)[:4]) <= 3579 or 3661 <= int(str(sic)[:4]) <= 3679 or 7370 <= int(str(sic)[:4]) <= 7379)
    G = {c: Co(g) for c, g in S.groupby('cik')}; print('spolki z faktami:', len(G), flush=True)
    rows = []
    KW = os.environ.get('KWARTALNIE') == '1'
    DATES = [pd.Timestamp(f'{y}-{m}') + pd.offsets.MonthEnd(0) for y in range(2015, 2026) for m in (('03', '06', '09', '12') if KW else ('06', '12'))]
    for D0 in DATES:
        D = D0.toordinal(); m0 = D0.to_period('M') + 1; Y = D0.year; kind = f'M{D0.month}' if KW else ('VI' if D0.month == 6 else 'XII')
        cp = CPI.get(D0.to_period('M'), CPI.iloc[-1]); fac = cp / CREF
        un = U[U.rok == Y]
        for r in un.itertuples():
            co = G.get(r.cik)
            if co is None or r.t not in AP.columns or m0 not in AP.index or not np.isfinite(AP.loc[m0, r.t]): continue
            sh_cov = shares(r.cik, r.t, D, D, 200, adj=False); price = RP.loc[m0, r.t]; cap = sh_cov * price if np.isfinite(sh_cov) else r.kap
            if not np.isfinite(cap) or cap < 1.4e9 * 0.0 + 1.0e9 * fac * 0.7: continue
            E = co.e_now(D); FY = co.e_ann(D); o = dict(cik=r.cik, t=r.t, D=D0, kind=kind, cap=cap, kap_real=cap / fac, sic=r.sic, fin=FIN(r.sic), tech=bool(TECH(r.sic)))
            if E is None or D - E > 440: rows.append(o); continue
            Eb = ORD(pd.Timestamp.fromordinal(E) - pd.DateOffset(years=5))
            rv, rv5 = co.ttm('rev', E, D), co.ttm('rev', Eb, D); eb, eb5 = co.ttm('ebit', E, D), co.ttm('ebit', Eb, D)
            sh0, sh5 = shares(r.cik, r.t, E, D), shares(r.cik, r.t, Eb, D)
            ann_ok = FY is not None
            fy = lambda j: FY - int(round(365.25 * j)) if ann_ok else None
            REV = [co.ann('rev', fy(j), D, tol=15) for j in range(6)] if ann_ok else [np.nan] * 6
            EBT = [co.ann('ebit', fy(j), D, tol=15) for j in range(6)] if ann_ok else [np.nan] * 6
            EPS = [co.ann('eps', fy(j), D, 'last', 15) for j in range(6)] if ann_ok else [np.nan] * 6
            SHF = [shares(r.cik, r.t, fy(j), D) for j in range(6)] if ann_ok else [np.nan] * 6
            # A1
            if np.isfinite(rv) and np.isfinite(rv5) and rv5 > 0 and rv > 0 and np.isfinite(sh0) and np.isfinite(sh5): o['a1v'] = ((rv / sh0) / (rv5 / sh5)) ** 0.2 - 1
            elif ann_ok and all(np.isfinite([REV[0], REV[5], SHF[0], SHF[5]])) and REV[5] > 0 and REV[0] > 0: o['a1v'] = ((REV[0] / SHF[0]) / (REV[5] / SHF[5])) ** 0.2 - 1
            # A2
            if np.isfinite(eb) and np.isfinite(eb5) and eb > 0 and eb5 > 0 and np.isfinite(sh0) and np.isfinite(sh5): o['a2v'] = ((eb / sh0) / (eb5 / sh5)) ** 0.2 - 1
            elif ann_ok and all(np.isfinite(EBT)) and all(np.isfinite(SHF)):
                if EBT[0] > 0:
                    jl = next((j for j in range(6) if EBT[j] <= 0), None)
                    if jl is None: o['a2v'] = ((EBT[0] / SHF[0]) / (EBT[5] / SHF[5])) ** 0.2 - 1
                    elif jl - 1 >= 2: jp = jl - 1; o['a2v'] = ((EBT[0] / SHF[0]) / (EBT[jp] / SHF[jp])) ** (1 / jp) - 1
            # A5 regularność
            if ann_ok and all(np.isfinite(REV)):
                o['a5r'] = sum(REV[j] > REV[j + 1] for j in range(5))
            if ann_ok and all(np.isfinite(EBT)):
                jl = next((j for j in range(6) if EBT[j] <= 0), None)
                if jl is None: o['a5e'] = sum(EBT[j] > EBT[j + 1] for j in range(5)); o['a5n'] = 5
                elif jl >= 4: n = jl - 1; o['a5e'] = sum(EBT[j] > EBT[j + 1] for j in range(jl - 1)); o['a5n'] = n
            # A4 wypłaty
            yrs = [Y - 1 - i for i in range(5)] if D0.month < 12 else [Y - i for i in range(5)]
            sh_now = shares(r.cik, r.t, D, D, 200); cnt = 0
            for yy in yrs:
                div = (r.t, yy) in DVY; bbk = False
                if not div and ann_ok:
                    v = co.ann('bb', ORD(f'{yy}-12-31'), D, tol=200)
                    if np.isfinite(v) and v > 0:
                        s_start = shares(r.cik, r.t, ORD(f'{yy}-01-01'), D)
                        bbk = bool(np.isfinite(sh_now) and np.isfinite(s_start) and sh_now <= s_start * 1.01)
                cnt += int(div or bbk)
            o['a4n'] = cnt
            # A6 trend (miesięczne ceny skorygowane)
            p0 = AP.loc[m0, r.t]; p3 = AP[r.t].get(m0 - 36, np.nan); p5 = AP[r.t].get(m0 - 60, np.nan)
            o['a6'] = bool(np.isfinite(p3) and np.isfinite(p5) and p0 > p3 and p0 > p5)
            # B
            akt = co.bal('akt', E, D, ['Assets']); ao = co.bal('ao', E, D, ['AssetsCurrent']); zkr = co.bal('zkr', E, D, ['LiabilitiesCurrent'])
            zob = co.bal('zob', E, D, ['Liabilities']); eq = co.bal('eq', E, D, ['StockholdersEquity', 'StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest'])
            if not np.isfinite(zob) and np.isfinite(akt) and np.isfinite(eq): zob = akt - eq
            dbt = co.debt(E, D)
            if not np.isfinite(dbt) and np.isfinite(akt) and np.isfinite(zob): dbt = 0.0
            ocf = co.ttm('ocf', E, D); ni = co.ttm('ni', E, D); E1 = ORD(pd.Timestamp.fromordinal(E) - pd.DateOffset(years=1)); ni1 = co.ttm('ni', E1, D)
            it = co.ttm('int', E, D); qc = co.qtr('ocf', E, D)
            o.update(akt=akt, dbt=dbt, b2v=dbt / akt if np.isfinite(dbt) and np.isfinite(akt) and akt > 0 else np.nan)
            o['b3v'] = (ocf / dbt if dbt > 0 else (np.inf if ocf > 0 else -np.inf)) if np.isfinite(dbt) and np.isfinite(ocf) else np.nan
            o['b3q'] = (qc / dbt if dbt > 0 else (np.inf if qc > 0 else -np.inf)) if np.isfinite(dbt) and np.isfinite(qc) else np.nan
            if np.isfinite(eb) and np.isfinite(it) and it > 0: o['b4v'] = eb / it
            elif np.isfinite(eb) and np.isfinite(dbt) and dbt == 0 and (not np.isfinite(it) or it == 0): o['b4v'] = np.inf if eb > 0 else -np.inf
            if np.isfinite(ao) and np.isfinite(zkr) and zkr > 0: o['b5v'] = ao / zkr
            o['b6v'] = ohlson(akt, zob, ao, zkr, ni, ni1, ocf)
            if ann_ok:
                if all(np.isfinite(REV)):
                    g = [REV[j] / REV[j + 1] - 1 for j in range(5) if REV[j + 1] > 0]
                    if len(g) >= 4: o['b7v'] = float(np.median(g))
                g = [EPS[j] / EPS[j + 1] - 1 for j in range(5) if np.isfinite(EPS[j]) and np.isfinite(EPS[j + 1]) and EPS[j + 1] > 0]
                if len(g) >= 4: o['b8v'] = float(np.median(g))
            # C (etap 149)
            if np.isfinite(rv) and rv > 0 and np.isfinite(eb): o['c1n'] = eb / rv
            if np.isfinite(rv5) and rv5 > 0 and np.isfinite(eb5): o['c1o'] = eb5 / rv5
            if np.isfinite(zob) and np.isfinite(eq): o['c2v'] = 99.0 if eq <= 0 else zob / eq
            def q4(k, Ej):
                v = co.qtr(k, Ej, D)
                if np.isfinite(v): return v
                fyv = co.ann(k, Ej, D)
                if not np.isfinite(fyv): return np.nan
                Ep = ORD(pd.Timestamp.fromordinal(Ej) - pd.DateOffset(months=3))
                for s_, e_, ent_ in co.flows(k, Ep, (260, 285)):
                    y9 = co.pick(ent_, D)
                    if np.isfinite(y9): return fyv - y9
                return np.nan
            nd = nk = 0
            for j in range(4):
                Ej = ORD(pd.Timestamp.fromordinal(E) - pd.DateOffset(months=3 * j)); Ej1 = ORD(pd.Timestamp.fromordinal(Ej) - pd.DateOffset(years=1))
                dec = None
                for kk in ('rev', 'ebit'):
                    cu, pr_ = q4(kk, Ej), q4(kk, Ej1)
                    if np.isfinite(cu) and np.isfinite(pr_): dec = bool(dec) or (cu < pr_)
                ce, pe_ = q4('ebit', Ej), q4('ebit', Ej1)
                if not (np.isfinite(ce) and np.isfinite(pe_)):
                    cn, pn = q4('ni', Ej), q4('ni', Ej1)
                    if np.isfinite(cn) and np.isfinite(pn): dec = bool(dec) or (cn < pn)
                if dec is not None: nk += 1; nd += int(dec)
            o['c4n'] = nd; o['c4k'] = nk
            nu = ni
            if np.isfinite(eb) and (not np.isfinite(nu) or eb > nu): nu = eb * 0.79
            if np.isfinite(nu):
                if nu <= 0: o['c5r'] = -1.0
                elif np.isfinite(o.get('a1v', np.nan)) and np.isfinite(o.get('a2v', np.nan)):
                    gg = min(max(min(o['a1v'], o['a2v']), 0.0), 0.30); o['c5r'] = gg * 100 / (cap / nu)
            rows.append(o)
        print(D0.date(), len(rows), flush=True)
    df = pd.DataFrame(rows)
    df.to_parquet('panel148_test.parquet' if SMALL else ('panel148q.parquet' if KW else 'panel148.parquet'), index=False); print('KONIEC', df.shape)
