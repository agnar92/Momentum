"""Etap 167c: czy ranking siły trendu w etapach 164-165 zaglądał w przyszłość (arr[mi] zamiast arr[mi-1])."""
import sys; sys.path.insert(0, '.')
src = open('d89_lista_vs_wynik.py').read().split("\nrows = []\nfor nm")[0]; exec(src)
ls = {y: v for y, v in kap.items() if y >= 2012}; sg, sr = KS; rows = []
for nm, strength in (('ranking z poprzedniego miesiąca (poprawnie)', sr), ('ranking z miesiąca inwestycji (jak etap 164 / 165)', sr.shift(-1))):
    for K in (10, 20):
        r = d.sim(sg, strength, ls, K, a='2012-01', b='2026-10'); c, dd, s = d.stat(r); rows.append(dict(ranking=nm, K=K, CAGR=c, DD=dd, Sharpe=s))
T = pd.DataFrame(rows).round(2); T.to_csv('/home/user/Momentum/research/wyniki/r217_test_zagladania.csv', index=False); print(T.to_string())
