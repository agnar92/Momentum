"""Etap 177: miesięczne zwroty z oczyszczonych cen (baza EODHD ma pojedyncze błędy serii skorygowanej)."""
import numpy as np, pandas as pd
def zwroty(spolki):
    P = pd.read_parquet('ceny_m.parquet'); P['ym'] = pd.to_datetime(P.data).dt.to_period('M'); P = P[P.t.isin(set(spolki))].drop_duplicates(['t', 'ym'], keep='last')
    A = P.pivot(index='ym', columns='t', values='adj'); C = P.pivot(index='ym', columns='t', values='close'); A = A.where(A > 0); C = C.where(C > 0)
    R = A / A.shift() - 1; Rc = C / C.shift() - 1
    R = R.mask((R < -.5) & (Rc > -.2), Rc)                                   # skok tylko w serii skorygowanej = błąd korekty
    R = R.mask((R < -.95) | (R > 4) & (Rc > 4))                              # śmieciowe notowania
    R = R.mask((R < -.7) & (R.shift(-1) > 1.5)); R = R.mask((R > 1.5) & (R.shift() < -.7))   # pojedynczy zły miesiąc
    return R, A
