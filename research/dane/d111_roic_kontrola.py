"""Etap 175: dlaczego ROIC neutralnie sektorowo wychodzi inaczej niż w etapie 174."""
exec(open('d110_etap175.py').read().split("\nif __name__ == '__main__':")[0]); F2 = pd.read_parquet('cechy174.parquet').drop_duplicates(['rok', 't']).set_index(['rok', 't'])
O = lambda r: opis(r).iloc[0][['CAGR', 'h1', 'h2', 'DD', 't']].to_dict()
for op, sek, mm in [('zwykły rocznie', 0, ROCZ), ('sektorowo rocznie', 1, ROCZ), ('sektorowo kwartalnie', 1, KW)]: print('nowe dane', op, O(bieg_(['roic'], mm, sek=bool(sek))[0]))
nowe = {m: TAB[m] for m in MD if m.month == 1}
def podmien(f):
    for m, x in nowe.items():
        y = x.copy(); y['roic'] = f(m, x); y['Xroic'] = y.roic.rank(pct=True); y['Sroic'] = y.roic.groupby(y.sek).rank(pct=True); TAB[m] = y
st = lambda m, x: F2.loc[m.year].roic.reindex(x.index)
podmien(st); print('ROIC z etapu 174: zwykły', O(bieg_(['roic'], ROCZ)[0]), '\n  sektorowo', O(bieg_(['roic'], ROCZ, sek=True)[0]))
for m in (pd.Period('2016-01', 'M'), pd.Period('2020-01', 'M')):
    x = nowe[m].assign(st=st(m, nowe[m])); x['rn'] = x.roic.rank(ascending=False); x['rs'] = x.st.rank(ascending=False); y = x[(x.rn <= 20) | (x.rs <= 20)]; print(m, 'wspólne', int(((x.rn <= 20) & (x.rs <= 20)).sum())); print(y[~((y.rn <= 20) & (y.rs <= 20))][['roic', 'st', 'dlug_akt', 'rn', 'rs']].round(2).to_string())
