"""Etap 230: najlepszy sektor wg momentum ETF, w nim spółki wg linii 30 tyg. albo Ichimoku."""
import json
from d226_cem10_linia import *   # noqa: F403
E9 = ['XLB', 'XLE', 'XLF', 'XLI', 'XLK', 'XLP', 'XLU', 'XLV', 'XLY', 'XLRE', 'XLC']; NAZ = {'Technology': 'XLK', 'Industrials': 'XLI', 'Financial': 'XLF', 'Healthcare': 'XLV', 'Consumer Cyclical': 'XLY', 'Energy': 'XLE', 'Real Estate': 'XLRE', 'Basic Materials': 'XLB', 'Communication Services': 'XLC', 'Consumer Defensive': 'XLP', 'Utilities': 'XLU'}
def z_sic(s):
    if s != s: return None
    s = int(s); w = lambda *p: any(a <= s <= b for a, b in p)
    return 'XLRE' if w((6500, 6599), (6798, 6798)) else 'XLF' if w((6000, 6799)) else 'XLE' if w((1200, 1399), (2900, 2999), (4600, 4619), (4922, 4923), (3533, 3533)) else 'XLU' if w((4900, 4999)) else 'XLC' if w((4800, 4899), (2710, 2741), (7800, 7841)) else 'XLV' if w((2830, 2836), (3840, 3851), (8000, 8099), (5122, 5122), (8731, 8731), (6324, 6324)) else 'XLK' if w((3570, 3579), (3660, 3679), (7370, 7379), (3820, 3829), (3559, 3559)) else 'XLP' if w((2000, 2199), (5140, 5149), (5400, 5499), (5912, 5912), (2840, 2844)) else 'XLB' if w((1000, 1099), (1400, 1499), (2600, 2699), (2800, 2899), (3300, 3399), (800, 899)) else 'XLY' if w((5200, 5999), (2300, 2399), (3710, 3716), (1520, 1531), (7000, 7099), (7900, 7999), (3100, 3199), (2500, 2599)) else 'XLI'
def ini15(*a): global RL, SE, TOP, MA2, W1_, SEKT, EM; RL, SE, TOP, MA2, W1_, SEKT, EM = a
def sek(t, m): x = SEKT[t]; return ('XLF' if m < pd.Period('2016-10', 'M') else x) if x == 'XLRE' else (x if m >= pd.Period('2019-06', 'M') else ALT[t]) if x == 'XLC' else x
def bieg14(a):
    o, okr, bez, z = a; N = o.get('N', 10); K = o.get('K', 0); wy = o['wy']; bz = set(bez); w, cash, out, zak = {}, 1., [], 0; rng = np.random.default_rng(z); los = []; ls = []
    for m in pd.period_range(*okr, freq='M'):
        d = m - 1; i = IDX.get_loc(d); tot = cash + sum(w.values()); ob = 0.; full = [t for t in RL['chmura' if wy == 'chmura' else 'linia'][d] if t not in bz]
        if K and o.get('los'):   # losowe sektory, wymiana z częstością lidera
            dos = [e for e in E9 if e in TOP['12'][d]]; los = [e for e in los if rng.random() > .2 and e in dos]
            while len(los) < K: e = rng.choice(dos); los = los + [str(e)] if e not in los else los
            naj = list(los)
        else: naj = TOP[o.get('mo', '12')][d][:K] if K else []
        ls.append(tuple(sorted(naj)))
        if wy == 'ETF': x = np.mean([EM[e][m] for e in naj]); zm = 0 if len(ls) < 2 else len(set(ls[-1]) - set(ls[-2])) / K; out.append(x - .002 * zm); zak += zm * K; continue
        r = [t for t in full if SE[d][t] in naj] if K else full
        if wy in ('W1', 'wsz'):
            cel = [t for t in r if FIN[i, t] and (wy == 'wsz' or W1_[i, t])]; nw_ = {t: tot / max(len(cel), 10) for t in cel}; ob = sum(abs(nw_.get(t, 0) - w.get(t, 0)) for t in {*w, *nw_}); zak += len(set(nw_) - set(w)); w = nw_; cash = tot - sum(w.values())
        else:
            dal = set(full[:30]) if o.get('tylko_zakup') or not K else set(r[:30])
            for t in list(w):
                if t not in dal or not FIN[i, t]: x = w.pop(t); cash += x; ob += x
            for t in [t for t in r[:30] if t not in w and (not o.get('tylko_zakup') or t in dal)][:max(N - len(w), 0)]:
                x = min(tot / N, cash)
                if x <= 1e-9: break
                cash -= x; w[t] = x; ob += x; zak += 1
        w = {t: v * (1 + RW[i + 1][t]) for t, v in w.items()}; cash -= .001 * ob; out.append((cash + sum(w.values())) / tot - 1)
    return np.array(out), zak / len(out) * 12, ls
U_ = pd.read_parquet('uniwersum178.parquet').drop_duplicates('t', keep='last').set_index('t').sic; DZ = {r['t']: NAZ.get(r['s']) for r in json.load(open('../../docs/data/lista.json'))['rows']}
_S = {t: z_sic(float(U_.get(n, np.nan))) for t, n in enumerate(TK)}; ALT = {t: 'XLK' if (lambda s: s == s and (4810 <= s <= 4829 or 7370 <= s <= 7379 or 4899 == s))(float(U_.get(n, np.nan))) else 'XLY' for t, n in enumerate(TK)}
if __name__ == '__main__':
    SK = {t: DZ.get(n) or _S[t] or 'XLI' for t, n in enumerate(TK)}; ZG = [(DZ[n], _S[t]) for t, n in enumerate(TK) if DZ.get(n) and _S[t]]; print('zgodność SIC z sektorem strony %:', round(100 * np.mean([a == b for a, b in ZG])), 'wspólnych', len(ZG))
    e = pd.read_parquet('sektory230.parquet')[E9]; e.index = pd.PeriodIndex(e.index, freq='M'); er = e.pct_change(fill_method=None); rk, en, _ = przygotuj(); Lw_, km, _ = tygodnie(); ci = cechy_i(Lw_, km)['od chmury']; ini15(None, None, None, None, None, SK, None); rk = rk['kąt']; ms = sorted(rk); mom = {'12': e / e.shift(12) - 1, '6': e / e.shift(6) - 1, '12−1': e.shift(1) / e.shift(12) - 1}; top = {k: {m: v.loc[m].where(mom['12'].loc[m].notna()).dropna().sort_values(ascending=False).index.tolist() for m in ms} for k, v in mom.items()}
    rl = {'linia': rk, 'chmura': {m: (lambda P: P[np.argsort(-np.nan_to_num(ci[IDX.get_loc(m), P], nan=-9), kind='stable')])(rk[m]) for m in ms}}; se = {m: {t: sek(t, m) for t in rk[m]} for m in ms}; W1 = en['W1']; EMd = {c: er[c].to_dict() for c in E9}; print('spółek w sektorze lidera, mediana/min', np.median([sum(se[m][t] == top['12'][m][0] for t in rk[m]) for m in ms]), min(sum(se[m][t] == top['12'][m][0] for t in rk[m]) for m in ms))
    V = [('lista bez sektorów, linia', dict(wy='linia')), ('lista bez sektorów, chmura', dict(wy='chmura'))] + [(f'{K} sektor(y), {n}', dict(K=K, wy=q)) for K in (1, 2, 3) for q, n in (('linia', 'linia'), ('chmura', 'chmura'), ('W1', 'Ichimoku tak/nie'), ('wsz', 'cały sektor'), ('ETF', 'sam ETF'))] + [(f'{K} sektor(y), 5 spółek, {q}', dict(K=K, wy=q, N=5)) for K in (1, 2) for q in ('linia', 'chmura')] + [(f'{K} sektor(y) mom. {mo}, {q}', dict(K=K, wy=q, mo=mo)) for K in (1, 3) for mo in ('6', '12−1') for q in ('linia', 'chmura')] + [(f'{K} sektor(y) tylko przy zakupie, {q}', dict(K=K, wy=q, tylko_zakup=1)) for K in (1, 3) for q in ('linia', 'chmura')]
    rng = np.random.default_rng(219); PL = [tuple(np.nonzero(rng.random(len(TK)) < .5)[0]) for _ in range(20)]; s = SR.loc[T1[0]:T1[1]].values
    with mp.Pool(initializer=ini15, initargs=(rl, se, top, None, W1, SK, EMd)) as p: R = p.map(bieg14, [(v, T1, (), 0) for _, v in V], 1); R8 = p.map(bieg14, [(v, T8, (), 0) for _, v in V], 1); H_ = p.map(bieg14, [(v, T1, q, 0) for _, v in V for q in PL], 4); LO = {(K, q): p.map(bieg14, [(dict(K=K, wy=q, los=1), T1, (), z) for z in range(30)], 2) for K in (1, 3) for q in ('linia', 'chmura')}
    def m24(r): c = np.r_[1, np.cumprod(1 + r)]; return 100 * np.mean(c[24:] < c[:-24])
    a, b = 107, 143; W = pd.DataFrame([dict(n=v[0], CAGR=cagr(r[0]), DD=dd(r[0]), Sh=sh(r[0]), I=cagr(r[0][:89]), II=cagr(r[0][89:]), r21_23=cagr(r[0][a:b]), minus24=m24(r[0]), pol50=np.median([cagr(x[0]) for x in H_[20 * j:20 * j + 20]]), polSh=np.median([sh(x[0]) for x in H_[20 * j:20 * j + 20]]), c08=cagr(r8[0]), dd08=dd(r8[0]), t_lista=nw(r[0] - R[0][0]) if j else np.nan, zakupy=r[1]) for j, (v, r, r8) in enumerate(zip(V, R, R8))]); print('SPY', round(cagr(s), 1), round(sh(s), 2)); print(W.round(1).assign(Sh=W.Sh.round(2), polSh=W.polSh.round(2)).to_string(index=False)); W.round(3).to_csv('../wyniki/r280_sektory.csv', index=False)
    print('losowe sektory 10/50/90 %:', {k: np.quantile([cagr(x[0]) for x in v], [.1, .5, .9]).round(1).tolist() for k, v in LO.items()}); L1 = pd.Series([top['12'][m][0] for m in ms], index=ms); print('zmian lidera na rok', round((L1 != L1.shift()).loc['2012-01':].sum() / 14.8, 1)); print('lider:', [(str(m), x) for m, x in L1.loc['2020-12':'2024-01'][lambda q: q != q.shift()].items()]); print('dziś', ms[-1], top['12'][ms[-1]][:4], (mom['12'].loc[ms[-1]].sort_values(ascending=False)[:4] * 100).round(0).to_dict()); print('sektory pierwszej 10 listy bez filtra, dziś:', [se[ms[-1]][t] for t in rk[ms[-1]][:10]], 'udział pierwszej 10 w 3 najlepszych sektorach %', round(100 * np.mean([np.mean([se[m][t] in top['12'][m][:3] for t in rk[m][:10]]) for m in ms if m.year >= 2012])), 'w 1.', round(100 * np.mean([np.mean([se[m][t] == top['12'][m][0] for t in rk[m][:10]]) for m in ms if m.year >= 2012])))
