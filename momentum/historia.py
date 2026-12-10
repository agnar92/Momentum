"""Historia krótkiej listy: jak wyglądała lista na koniec każdego z ostatnich 5 lat (użytkownik, grudzień 2026: „zakładka historia dla krótkiej
listy … krótka lista dla danego roku … GPW i USA, max 5 lat wstecz”).

Dla każdej daty budujemy z dzisiejszej karty kartę „jak była wtedy” (tylko dane znane w tym dniu: roczne raporty 90 dni po końcu roku, kwartalne 45 dni
po końcu kwartału, ceny do tego dnia) i liczymy na niej tę samą metodę (`metoda.ocena`) i tę samą krótką listę (`metoda.oznacz_krotka`).
Ograniczenia (opisane też na stronie): (1) tylko spółki, które DZIŚ są w naszych danych (≥ 2 mld USD / w indeksach GPW) — spółki, które wypadły
lub zbankrutowały, nie wchodzą do historii (zawyża zwroty); (2) ceny w kartach mają 5 lat i są skorygowane o dywidendy, więc kapitalizacja z dawnych lat
jest lekko zaniżona, a trend 3- i 5-letni dla najstarszych dat jest „brak”; (3) tylko wartości z hist (nie Finviz / Yahoo z dzisiaj)."""
import json
import os
import sys
from datetime import date, timedelta

from momentum import metoda
from momentum import indeksy as _ix

LAG_ROCZNY, LAG_KWARTALNY = 90, 45        # dni od końca okresu do publikacji raportu
LATA_WSTECZ = 5


def daty_historii(dzis=None):
    """Końce ostatnich LATA_WSTECZ lat kalendarzowych (od najnowszego); rok bieżący = „dziś”, nie ma go w historii."""
    dzis = dzis or date.today()
    return [f"{rok}-12-31" for rok in range(dzis.year - 1, dzis.year - 1 - LATA_WSTECZ, -1)]


def _przed(d, dzien, lag):
    return bool(d) and date.fromisoformat(str(d)[:10]) <= date.fromisoformat(dzien) - timedelta(days=lag)


def karta_na_dzien(karta, dzien, indeksy=None):
    """Karta ograniczona do danych znanych w dniu `dzien` (ISO) albo None, gdy nie ma wtedy ani raportów, ani cen."""
    hist = karta.get("hist") or {}
    y = [r for r in hist.get("y") or [] if r and _przed(r[0], dzien, LAG_ROCZNY)]
    q = [r for r in hist.get("q") or [] if r and _przed(r[0], dzien, LAG_KWARTALNY)]
    fin = [r for r in hist.get("fin") or [] if r and _przed(r[0], dzien, LAG_ROCZNY)]
    c = karta.get("ceny") or {}
    d, cc = c.get("d") or [], c.get("c") or []
    n = sum(1 for x in d if x[:10] <= dzien)
    if not y or n < 1:
        return None
    cena = cc[n - 1]
    m0 = karta.get("m") or {}
    akcje = next((r[8] for r in reversed(y) if len(r) > 8 and r[8]), None)
    if not akcje and m0.get("mcap") and m0.get("price"):
        akcje = m0["mcap"] / m0["price"]
    m = {k: m0[k] for k in ("przych_zr", "ebit_zr") if m0.get(k) is not None}
    m.update(price=cena, mcap=cena * akcje if akcje else None)
    if len(q) >= 4 and all(r[2] is not None for r in q[-4:]):
        m["ni_ttm"] = sum(r[2] for r in q[-4:])
    if len(q) >= 4 and all(len(r) > 6 and r[6] is not None for r in q[-4:]):
        m["op_ttm"] = sum(r[6] for r in q[-4:])
    k = {x: karta[x] for x in ("t", "n", "sector", "industry", "country", "ind") if x in karta}
    k.update(m=m, hist=dict(y=y, q=q, fin=fin, ltm=None), ceny=dict(d=d[:n], c=cc[:n]))
    idx = {nazwa: dict(d=[x for x in v["d"] if x[:10] <= dzien], c=v["c"][:sum(1 for x in v["d"] if x[:10] <= dzien)])
           for nazwa, v in (indeksy or {}).items() if v and v.get("d")}
    return k, idx


def lista_na_dzien(karty, rynek, dzien, indeksy):
    """Krótka lista z dnia `dzien`: [{t, n, s, mc, cena, rev, ebit, et, cz, zw}] (zw = zwrot do dziś z cen skorygowanych) + liczba ocenionych spółek."""
    rows, ceny_dzis = [], {}
    for karta in karty:
        wyn = karta_na_dzien(karta, dzien, indeksy)
        if not wyn:
            continue
        k, idx = wyn
        o = metoda.ocena(k, rynek, None, idx)
        r = metoda.wiersz_listy(k, o, rynek)
        rows.append(r)
        c = (karta.get("ceny") or {}).get("c") or []
        ceny_dzis[karta.get("t")] = c[-1] if c else None
    # trzy listy do wyboru na stronie Historia (użytkownik, grudzień 2026: „możliwość wyboru krótkiej listy i tych co spełniły 28/28”):
    # spełnia metodę (domyślna), krótka lista (`kl`), komplet punktów (`pk` = PUNKTY_MAX)
    metoda.oznacz_krotka(rows)
    for r in rows:
        r["pk"] = metoda.punkty(r)
        r["mt"], r["jz"] = metoda.skany_usa(r) if rynek == "USA" else (0, 0)
    wybrane = [r for r in rows if r.get("wd") == "spelnia" or r.get("kl") or r["pk"] >= metoda.PUNKTY_MAX or r["mt"] or r["jz"]]
    out = []
    for r in sorted(wybrane, key=lambda r: -(r.get("mc") or 0)):
        dzis = ceny_dzis.get(r["t"])
        out.append(dict(t=r["t"], n=r["n"], s=r["s"], mc=r["mc"], cena=r["cena"], rev=r["rev"], ebit=r["ebit"], et=r["et"], cz=r["cz"], sm=r.get("sm"), wd=r.get("wd"), kl=int(bool(r.get("kl"))), pk=r["pk"], mt=r["mt"], jz=r["jz"],
                        zw=(dzis / r["cena"] - 1) if dzis and r["cena"] else None))
    return out, len(rows)


def zbuduj(katalog_danych, log=print, dzis=None):
    """Zapisuje docs/data/historia_kl.json {generated_at, daty, rynki: {USA|GPW: {data: {lista, ocenione}}}}."""
    idx = _ix.wczytaj(katalog_danych)
    daty = daty_historii(dzis)
    wynik = {}
    for rynek, kat in (("USA", "spolki"), ("GPW", os.path.join("gpw", "spolki"))):
        sciezka = os.path.join(katalog_danych, kat)
        if not os.path.isdir(sciezka):
            continue
        karty = []
        for f in sorted(os.listdir(sciezka)):
            if f.endswith(".json"):
                with open(os.path.join(sciezka, f)) as fh:
                    karty.append(json.load(fh))
        wynik[rynek] = {}
        for dzien in daty:
            lista, n = lista_na_dzien(karty, rynek, dzien, idx)
            wynik[rynek][dzien] = dict(lista=lista, ocenione=n)
            log(f"{rynek} {dzien}: {len(lista)} spółek na krótkiej liście (ocenionych {n})")
    out = dict(generated_at=(dzis or date.today()).isoformat(), daty=daty, rynki=wynik)
    with open(os.path.join(katalog_danych, "historia_kl.json"), "w") as fh:
        json.dump(metoda._czysc(out), fh, ensure_ascii=False, separators=(",", ":"))
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    zbuduj(argv[0] if argv else os.path.join("docs", "data"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
