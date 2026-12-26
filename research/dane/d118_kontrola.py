"""Etap 177, kontrola A1: nasze wartości z SEC vs yfinance (roczne). Wynik: ../wyniki/r227_kontrola_yf.csv (podsumowanie) i r227_niezgodne.csv."""
import numpy as np, pandas as pd, sys, warnings; warnings.filterwarnings('ignore')
import d117_stan as S
# pole: (pole yfinance, tolerancja, próg zaliczenia, znak)
POLA = dict(rev=('TotalRevenue', .05, .95), ni=('NetIncome', .05, .95), akt=('TotalAssets', .05, .95), eq=('StockholdersEquity', .05, .95), ocf=('OperatingCashFlow', .05, .95),
    capex=('CapitalExpenditure', .10, .90), got=('CashCashEquivalentsAndShortTermInvestments', .10, .90), ebit=('TotalOperatingIncomeAsReported', .10, .90), gp=('GrossProfit', .10, .90),
    ao=('CurrentAssets', .05, .95), zkr=('CurrentLiabilities', .05, .95), wad=('DilutedAverageShares', .05, .95), dlug=('TotalDebt', .15, .90))
def porownaj():
    X = pd.read_parquet('uniwersum177.parquet'); cik = X.sort_values('rok').groupby('t').cik.last().astype(int).to_dict()
    Y = pd.read_parquet('yf_roczne177.parquet'); Y = Y[Y.waluta.fillna('USD') == 'USD']; Y['end'] = pd.to_datetime(Y.end); Y['pole'] = Y.pole.str.replace(' ', '')
    F = S.wczytaj(); DN = S.dni(pd.Timestamp('2026-12-23')); rows = []
    for t, y in Y.groupby('t'):
        c = cik.get(t); g = F.get(c)
        if g is None: continue
        K = S.stan(g, DN)
        for end, z in y.groupby('end'):
            v = dict(zip(z.pole, z.val)); e = S.dni(end); w = S.migawka(K, e)
            if 'TotalAssets' not in v: continue
            for k, (p, tol, _) in POLA.items():
                a = v.get(p, np.nan)
                if k == 'capex': a = abs(a)
                if k == 'dlug' and a == a: a = a - v.get('CapitalLeaseObligations', 0)
                if a != a: continue
                m = w.get(k, np.nan)
                if k == 'capex': m = abs(m)
                if m != m: ok = None
                elif k == 'dlug': ok = abs(m - a) <= max(tol * abs(a), .02 * v['TotalAssets'])
                else: ok = abs(m - a) <= max(tol * abs(a), .001 * v['TotalAssets'] if k != 'wad' else 0)
                rows.append((t, c, end.date(), k, m, a, v['TotalAssets'], ok))
    return pd.DataFrame(rows, columns=['t', 'cik', 'end', 'pole', 'my', 'yf', 'aktywa', 'ok'])
if __name__ == '__main__':
    R = porownaj(); s = []
    for k, (p, tol, prog) in POLA.items():
        r = R[R.pole == k]; m = r[r.ok.notna()]
        s.append(dict(pole=k, n=len(r), pokrycie=round(len(m) / len(r) * 100, 1) if len(r) else 0, zgodne=round(m.ok.astype(bool).mean() * 100, 1) if len(m) else 0, prog=prog * 100))
    s = pd.DataFrame(s); s['zaliczone'] = (s.zgodne >= s.prog) & (s.pokrycie >= 90); print(s.to_string(index=False))
    s.to_csv('../wyniki/r227_kontrola_yf.csv', index=False); R[R.ok != True].to_csv('../wyniki/r227_niezgodne.csv', index=False)
