"""Etap 172: korekta listy (rok Y znany dopiero z końcem stycznia Y) — przeliczenie etapów 168 i 169. Od II 2012."""
import sys, inspect; sys.path.insert(0, '.')
import numpy as np, pandas as pd, d86_sp500_kontrolna as d
c_src = inspect.getsource(d.cem10); b_src = inspect.getsource(d.basket)
for plik in sys.argv[1:]:
    s = open(plik).read()
    s = s.replace("lst = lista[m.year]", "lst = lista[m.year] if lista is L_ctrl else lista[max((m - 1).year, 2012)]")
    s = s.replace("BM = dict(CEM10=d.cem10(L_main, a='2012-01', b='2026-10'), koszyk=d.basket(L_main, a='2012-01', b='2026-10'), SPY=spr('2012-01', '2026-10'))",
                  "BM = dict(CEM10=cem_ok(L_main, a='2012-02', b='2026-10'), koszyk=kosz_ok(L_main, a='2012-02', b='2026-10'), SPY=spr('2012-02', '2026-10'))")
    s = s.replace("BM['CEM10'] = d.cem10(L_main, a='2012-01', b='2026-10'); BM['koszyk'] = d.basket(L_main, a='2012-01', b='2026-10'); BM['SPY'] = spr('2012-01', '2026-10')",
                  "BM['CEM10'] = cem_ok(L_main, a='2012-02', b='2026-10'); BM['koszyk'] = kosz_ok(L_main, a='2012-02', b='2026-10'); BM['SPY'] = spr('2012-02', '2026-10')")
    s = s.replace("L_main, '2012-01', '2026-10'", "L_main, '2012-02', '2026-10'").replace('.csv\', index=False)', '_korekta.csv\', index=False)').replace('/tmp/w16', '/tmp/k16')
    g = {'__name__': 'x'}
    exec("import d86_sp500_kontrolna as d\n" + c_src.replace('def cem10', 'def cem_ok').replace('lists[m.year + (m.month == 12)]', 'lists[m.year]').replace('m.year + (m.month == 12) in lists', 'm.year in lists'), d.__dict__)
    exec(b_src.replace('def basket', 'def kosz_ok').replace('lists[m.year]].mean() if m.year in lists', 'lists[max((m - 1).year, 2012)]].mean() if True'), d.__dict__)
    g['cem_ok'] = d.cem_ok; g['kosz_ok'] = d.kosz_ok
    print('=====', plik, flush=True); exec(s, g)
