import json, os, sys, pickle
sys.path.insert(0, '/home/user/Momentum')
from momentum import metoda, historia as H, indeksy as _ix
D = '/home/user/Momentum/docs/data'
idx = _ix.wczytaj(D); daty = H.daty_historii()
out = {}
for rynek, kat in (("USA", "spolki"), ("GPW", "gpw/spolki")):
    sc = os.path.join(D, kat); karty = [json.load(open(os.path.join(sc, f))) for f in sorted(os.listdir(sc)) if f.endswith('.json')]
    rows = {}
    for dzien in daty:
        lst = []
        for karta in karty:
            w = H.karta_na_dzien(karta, dzien, idx)
            if not w: continue
            k, ix = w
            o = metoda.ocena(k, rynek, None, ix); r = metoda.wiersz_listy(k, o, rynek)
            c = (karta.get("ceny") or {}); cc = c.get("c") or []
            r["_zw"] = (cc[-1] / r["cena"] - 1) if cc and r.get("cena") else None
            lst.append(r)
        metoda.oznacz_krotka(lst)
        for r in lst:
            r["pk"] = metoda.punkty(r)
        rows[dzien] = lst
        print(rynek, dzien, len(lst), flush=True)
    out[rynek] = rows
pickle.dump(out, open('/tmp/claude-0/s/767302081588/scratchpad/r127.pkl', 'wb'))
