"""Metoda „historia + przyszłość” (książka „Inwestowanie aktywne w praktyce”, s. 221–252) — jedyna strategia aplikacji.

Automatyzujemy tylko to, co da się policzyć z danych:
1. skaner (4 warunki jak w MyFund: przychody / akcję 5Y CAGR, EBIT / akcję 5Y CAGR, kapitalizacja, lata z dywidendą),
2. historia: regularny wzrost przychodów i EBIT, dźwignia operacyjna, długoterminowy trend kursu,
3. wycena: C/Z do prognozowanego zysku odniesione do długoterminowego wzrostu zysku (wzrost > C/Z = atrakcyjnie),
   tabela zwrotu z zysków i kanał ±30 % wokół rosnącej wartości,
4. kiedy sprzedawać: 3–4 kwartały gorszych wyników r/r albo wycena wyprzedzająca wartość o kilka lat.
Ocena biznesu (rynek, monopol, ekspansja, zarząd, ryzyka) zostaje po stronie użytkownika — karta pokazuje pytania.

Liczby z tej metody liczy też docs/js/metoda.js (te same wzory, testy w obu językach).
`python -m momentum.metoda [docs/data]` przelicza karty i listy bez pobierania danych.
"""
from __future__ import annotations

import json
import math
import os
import statistics
import sys

# Progi skanera. GPW = dokładnie jak w książce. USA: rynek o szybszym wzroście (użytkownik: GPW to „wolniejszy rynek”)
# → wyższe progi wzrostu; kapitalizacja = próg uniwersum; zamiast samej dywidendy zwrot dla akcjonariuszy
# (dywidenda LUB skup akcji), bo w USA skup jest główną formą wypłaty.
PROGI = {
    "GPW": dict(przychody=0.07, ebit=0.07, kapitalizacja=300e6, lata_wyplat=4, wyplata="dywidenda", waluta="PLN"),
    "USA": dict(przychody=0.10, ebit=0.10, kapitalizacja=8e9, lata_wyplat=4, wyplata="dywidenda lub skup", waluta="USD"),
}
LATA = 5                 # okno historii (5 lat)
REGULARNY = 4            # wzrost w ≥ 4 z 5 lat = regularny (5 z 5 = idealnie)
KANAL = 0.30             # kanał ±30 % wokół uczciwej wartości (s. 232–234)
SPADEK_MAX = -0.30       # „kilkudziesięcioprocentowy spadek” od szczytu 52 tyg. (s. 222)
WZROST_MAX = 0.25        # domyślny wzrost długoterminowy obcinamy do 0–25 % (autor dla Synektiku przyjął 20–25 %)
LATA_WYPRZEDZENIA = 3    # sprzedaż: wycena wyprzedza wartość o ≥ 3 lata nawet w optymistycznym scenariuszu (s. 250)
OPTYMIZM = 1.25          # scenariusz optymistyczny = wzrost × 1,25
PODATEK = {"GPW": 0.19, "USA": 0.21}  # CIT do normalizacji zysku


def cagr(a, b, lata):
    """Średnioroczny wzrost (procent składany) z a do b w `lata` latach; brak przy wartościach ≤ 0."""
    if a is None or b is None or a <= 0 or b <= 0 or lata <= 0:
        return None
    return (b / a) ** (1 / lata) - 1


def etykieta_wyceny(stosunek):
    """Wzrost zysku (w %) ÷ C/Z. C/Z 20: wzrost 10 % drogo, 20 % odpowiednio, 30 % bardzo tanio (s. 246)."""
    if stosunek is None:
        return None
    if stosunek >= 1.5:
        return "bardzo_tanio"
    if stosunek >= 1.1:
        return "atrakcyjnie"
    if stosunek >= 0.8:
        return "odpowiednio"
    if stosunek > 0.5:
        return "raczej_drogo"
    return "drogo"


def wycena(kapitalizacja, zysk, wzrost, cena=None):
    """C/Z do prognozowanego zysku, stosunek wzrost / C/Z, rok zwrotu z zysków i kanał wartości."""
    if not kapitalizacja or zysk is None or zysk <= 0 or wzrost is None:
        return None
    cz = kapitalizacja / zysk
    stosunek = wzrost * 100 / cz if cz > 0 else None
    out = dict(cz=cz, wzrost=wzrost, stosunek=stosunek, etykieta=etykieta_wyceny(stosunek),
               zwrot_lat=rok_zwrotu(cz, wzrost))
    if cena:
        out["kanal"] = kanal(cena, cena / cz, wzrost)
        out["wyprzedza_lat"] = lata_wyprzedzenia(cena, cena / cz, wzrost * OPTYMIZM)
    return out


def tabela_zwrotu(cena, eps, wzrost, lata=10):
    """Tabela z s. 248: zysk na akcję rosnący o `wzrost` i zysk skumulowany."""
    rows, suma = [], 0.0
    for n in range(1, lata + 1):
        e = eps * (1 + wzrost) ** (n - 1)
        suma += e
        rows.append((n, e, suma))
    return rows


def rok_zwrotu(cz, wzrost, max_lat=30):
    """W którym roku skumulowany zysk zwraca cenę (C/Z = cena przy EPS = 1)."""
    suma = 0.0
    for n in range(1, max_lat + 1):
        suma += (1 + wzrost) ** (n - 1)
        if suma >= cz:
            return n
    return None


def kanal(cena, eps, wzrost):
    """Uczciwa wartość = EPS × wzrost w % (C/Z równe wzrostowi = wycena odpowiednia), kanał ±30 %.
    Zwraca wartość dziś i po ilu latach dół kanału przebija dzisiejszą cenę (s. 234: 3,4 roku)."""
    if not eps or eps <= 0 or not wzrost or wzrost <= 0:
        return None
    wartosc = eps * wzrost * 100
    dol = wartosc * (1 - KANAL)
    lata = 0.0 if dol >= cena else math.log(cena / dol) / math.log(1 + wzrost)
    return dict(wartosc=wartosc, dol=dol, gora=wartosc * (1 + KANAL), lata_dol=lata)


def lata_wyprzedzenia(cena, eps, wzrost):
    """Ile lat wzrostu potrzeba, żeby uczciwa wartość (EPS × wzrost %) dogoniła dzisiejszą cenę."""
    if not eps or eps <= 0 or not wzrost or wzrost <= 0:
        return None
    w = eps * wzrost * 100
    return 0.0 if w >= cena else math.log(cena / w) / math.log(1 + wzrost)


def _rok(row, i):
    return row[i] if len(row) > i else None


def _lata_wzrostu(wart):
    """Ile razy wartość wzrosła rok do roku (ostatnie przejścia)."""
    pary = [(a, b) for a, b in zip(wart, wart[1:]) if a is not None and b is not None]
    return sum(b > a for a, b in pary), len(pary)


def historia(hist):
    """Lata obrotowe (ostatnie 8): przychody, EBIT, zysk netto, marża operacyjna, wypłaty, liczba akcji."""
    y = [r for r in (hist or {}).get("y") or [] if r and r[1] is not None][-8:]
    return [dict(rok=r[0], przychody=r[1], zysk=_rok(r, 2), ebit=_rok(r, 5), skup=_rok(r, 6), dywidenda=_rok(r, 7),
                 akcje=_rok(r, 8), marza=(_rok(r, 5) / r[1] if _rok(r, 5) is not None and r[1] else None)) for r in y]


def _na_akcje(lata, klucz):
    """CAGR 5 lat wartości na akcję; bez historii liczby akcji — CAGR łączny (flaga `na_akcje` = False)."""
    if len(lata) < LATA + 1:
        return None, None
    a, b = lata[-1 - LATA], lata[-1]
    if a.get(klucz) is None or b.get(klucz) is None:
        return None, None
    if a.get("akcje") and b.get("akcje"):
        return cagr(a[klucz] / a["akcje"], b[klucz] / b["akcje"], LATA), True
    return cagr(a[klucz], b[klucz], LATA), False


def lata_wyplat(lata, rynek):
    """Kolejne lata (od ostatniego wstecz) z dywidendą (USA: dywidendą lub skupem akcji)."""
    n = 0
    for r in reversed(lata):
        d, s = r.get("dywidenda"), r.get("skup")
        wyplata = (d or 0) > 0 or (rynek == "USA" and (s or 0) > 0)
        if d is None and (rynek != "USA" or s is None):
            break
        if not wyplata:
            break
        n += 1
    return n


def kurs(ceny):
    """Trend kursu z tygodniowych notowań: zmiana 1 / 3 / 5 lat, spadek od szczytu 52 tyg., średnia 40 tyg."""
    c = [x for x in ((ceny or {}).get("c") or []) if x]
    if len(c) < 60:
        return None

    def zm(k):
        return c[-1] / c[-1 - k] - 1 if len(c) > k and c[-1 - k] > 0 else None
    sma = sum(c[-40:]) / 40
    return dict(r1=zm(52), r3=zm(156), r5=c[-1] / c[0] - 1 if len(c) >= 250 else None,
                od_szczytu=c[-1] / max(c[-52:]) - 1, nad_sma=c[-1] >= sma)


def kwartaly(hist, n=8):
    """Ostatnie kwartały z dynamiką r/r przychodów i zysku netto (porównanie z kwartałem sprzed roku)."""
    q = [r for r in (hist or {}).get("q") or [] if r and r[0]]
    idx = {r[0]: r for r in q}
    out = []
    for r in q[-n:]:
        y, m, d = (int(x) for x in r[0].split("-"))
        prev = None
        for k, v in idx.items():
            ky, km, _ = (int(x) for x in k.split("-"))
            if ky == y - 1 and abs(km - m) <= 1:
                prev = v
        def dyn(i):
            a, b = (prev[i] if prev else None), r[i]
            if a is None or b is None:
                return None
            return b / a - 1 if a > 0 else (1.0 if b > a else -1.0)  # baza ≤ 0: tylko kierunek
        out.append(dict(kw=r[0], przychody=r[1], zysk=r[2], przychody_rr=dyn(1), zysk_rr=dyn(2)))
    return out


def _chk(klucz, nazwa, status, wartosc=None, opis=None):
    return dict(k=klucz, n=nazwa, s=status, v=wartosc, o=opis)


def domyslna_prognoza(m, lata, rynek):
    """Zysk netto na rok do przodu i długoterminowy wzrost zysku (użytkownik może je zmienić na karcie)."""
    mc = m.get("mcap")
    zysk, zrodlo = None, None
    if rynek == "USA" and m.get("fpe") and m["fpe"] > 0 and mc:
        zysk, zrodlo = mc / m["fpe"], "prognoza analityków (Finviz, EPS na następny rok)"
    elif m.get("ni_ttm"):
        zysk, zrodlo = m["ni_ttm"], "zysk netto z ostatnich 4 kwartałów (brak prognoz — wpisz prognozę z rekomendacji)"
    elif lata and lata[-1].get("zysk"):
        zysk, zrodlo = lata[-1]["zysk"], "zysk netto z ostatniego roku obrotowego"
    ebit = m.get("op_ttm") if m.get("op_ttm") is not None else (lata[-1].get("ebit") if lata else None)
    if zysk is not None and ebit and ebit > 0 and zysk > ebit and "analityków" not in (zrodlo or ""):
        # zysk netto wyższy niż zysk operacyjny = jednorazowe zyski poza podstawową działalnością
        zysk, zrodlo = ebit * (1 - PODATEK[rynek]), "zysk operacyjny po podatku (zysk netto zawiera jednorazowe pozycje)"
    wz, wz_zrodlo = None, None
    if rynek == "USA" and m.get("eps_next5") is not None:
        wz, wz_zrodlo = m["eps_next5"], "prognoza analityków: wzrost EPS 5 lat (Finviz)"
    else:
        kand = [x for x in (_na_akcje(lata, "przychody")[0], _na_akcje(lata, "ebit")[0]) if x is not None]
        if kand:
            wz, wz_zrodlo = min(kand), "niższy z historycznych wzrostów przychodów i EBIT (5 lat)"
    if wz is not None:
        wz = max(0.0, min(WZROST_MAX, wz))
    return zysk, zrodlo, wz, wz_zrodlo


def ocena(karta, rynek, rynek_r1=None):
    """Pełna ocena spółki według metody. `rynek_r1` = mediana zmiany kursu 12 m spółek z tego rynku."""
    rynek = "GPW" if str(rynek).upper() == "GPW" else "USA"
    p = PROGI[rynek]
    m = karta.get("m") or {}
    lata = historia(karta.get("hist"))

    # 1. Skaner
    rev_c, rev_ps = _na_akcje(lata, "przychody")
    ebit_c, ebit_ps = _na_akcje(lata, "ebit")
    wyp = lata_wyplat(lata, rynek) if lata else None
    mc = m.get("mcap")
    def prog(v, minimum):
        return None if v is None else v >= minimum
    skaner = [
        _chk("przychody", "Dynamika przychodów na akcję 5Y CAGR", prog(rev_c, p["przychody"]), rev_c,
             None if rev_ps in (None, True) else "brak historii liczby akcji — wzrost łączny"),
        _chk("ebit", "Dynamika EBIT na akcję 5Y CAGR", prog(ebit_c, p["ebit"]), ebit_c,
             None if ebit_ps in (None, True) else "brak historii liczby akcji — wzrost łączny"),
        _chk("kapitalizacja", "Kapitalizacja", prog(mc, p["kapitalizacja"]), mc),
        _chk("wyplaty", "Liczba lat z dywidendą" + (" lub skupem akcji" if rynek == "USA" else ""), prog(wyp, p["lata_wyplat"]), wyp),
    ]
    for c in skaner:
        c["s"] = "brak" if c["s"] is None else ("ok" if c["s"] else "nie")

    # 2. Historia wyników
    ost = lata[-(LATA + 1):]
    rw, rn = _lata_wzrostu([r["przychody"] for r in ost])
    ew, en = _lata_wzrostu([r["ebit"] for r in ost])
    straty = sum(1 for r in ost if r.get("ebit") is not None and r["ebit"] <= 0)

    def regularnosc(w, n, cg, minimum, straty_=0):
        if n < 3:
            return "brak"
        if straty_ or w < n - 2 or (cg is not None and cg < 0):
            return "nie"
        return "ok" if w >= min(REGULARNY, n - 1) and (cg is None or cg >= minimum) else "czesc"
    m0 = next((r["marza"] for r in ost if r.get("marza") is not None), None)
    m1 = ost[-1]["marza"] if ost and ost[-1].get("marza") is not None else None
    dzw = None if m0 is None or m1 is None or len(ost) < 3 else ("ok" if m1 > m0 + 0.005 else "czesc" if m1 >= m0 - 0.005 else "nie")
    k = kurs(karta.get("ceny"))
    if not k or k["r3"] is None:
        trend = "brak"
    elif k["r3"] < 0:
        trend = "nie"
    elif (k["r5"] is not None and k["r5"] < 0) or k["od_szczytu"] <= SPADEK_MAX or (
            rynek_r1 is not None and rynek_r1 > 0 and k["r1"] is not None and k["r1"] < 0 and not k["nad_sma"]):
        trend = "czesc"
    else:
        trend = "ok"
    historia_chk = [
        _chk("reg_przychody", "Regularny wzrost przychodów przez 5 lat", regularnosc(rw, rn, rev_c, p["przychody"]), [rw, rn]),
        _chk("reg_ebit", "Regularny wzrost zysku operacyjnego (EBIT)", regularnosc(ew, en, ebit_c, p["ebit"], straty), [ew, en],
             f"strata operacyjna w {straty} z {len(ost)} lat" if straty else None),
        _chk("dzwignia", "Efekt dźwigni operacyjnej (rosnąca marża operacyjna)", dzw or "brak", [m0, m1]),
        _chk("trend", "Długoterminowy trend wzrostowy kursu", trend, k, None if rynek_r1 is None else f"mediana rynku 12 m: {rynek_r1 * 100:+.1f}%"),
    ]

    # 3. Wycena (domyślne założenia — na karcie można je zmienić)
    zysk, zrodlo, wz, wz_zrodlo = domyslna_prognoza(m, lata, rynek)
    w = wycena(mc, zysk, wz, m.get("price"))
    if w:
        w.update(zysk=zysk, zysk_zrodlo=zrodlo, wzrost_zrodlo=wz_zrodlo)
    else:
        w = dict(zysk=zysk, zysk_zrodlo=zrodlo, wzrost=wz, wzrost_zrodlo=wz_zrodlo,
                 brak="strata lub brak prognozy zysku" if not zysk or zysk <= 0 else "brak wzrostu do porównania")

    # 4. Kiedy sprzedawać
    kw = kwartaly(karta.get("hist"))
    gorsze = [x for x in kw[-4:] if (x["przychody_rr"] is not None and x["przychody_rr"] < 0) or (x["zysk_rr"] is not None and x["zysk_rr"] < 0)]
    ocenione = [x for x in kw[-4:] if x["przychody_rr"] is not None or x["zysk_rr"] is not None]
    wyprz = w.get("wyprzedza_lat")
    sprzedaz = [
        _chk("nie_dowozi", "Od 3–4 kwartałów wyniki gorsze niż rok wcześniej",
             "brak" if len(ocenione) < 3 else ("nie" if len(gorsze) >= 3 else "ok"), [len(gorsze), len(ocenione)]),
        _chk("przewartosciowanie", "Wycena wyprzedza wartość o kilka lat nawet w optymistycznym scenariuszu",
             "brak" if wyprz is None else ("nie" if wyprz >= LATA_WYPRZEDZENIA else "ok"), wyprz),
    ]

    # Werdykt
    sk_ok = sum(c["s"] == "ok" for c in skaner)
    reg = [historia_chk[0]["s"], historia_chk[1]["s"]]
    if sk_ok == 4 and reg == ["ok", "ok"] and trend != "nie":
        werdykt = "spelnia"
    elif sk_ok >= 3 and "nie" not in reg and "brak" not in reg:
        werdykt = "obserwuj"
    else:
        werdykt = "odrzuc"
    return dict(rynek=rynek, progi=p, werdykt=werdykt, skaner=skaner, skaner_ok=sk_ok, historia=historia_chk,
                wycena=w, sprzedaz=sprzedaz, sygnaly=sum(c["s"] == "nie" for c in sprzedaz),
                lata=lata, kwartaly=kw, kurs=k, rynek_r1=rynek_r1)


def wiersz_listy(karta, o, rynek):
    """Wiersz tabeli skanera (lista.json / gpw.json)."""
    m = karta.get("m") or {}
    sk = {c["k"]: c["v"] for c in o["skaner"]}
    w = o["wycena"]
    lata = o["lata"][-6:]
    return dict(t=karta.get("t"), n=karta.get("n"), s=karta.get("sector"), i=karta.get("industry"), ind=karta.get("ind"),
                mc=m.get("mcap"), cena=m.get("price"), wd=o["werdykt"],
                sk=[c["s"] for c in o["skaner"]], h=[c["s"] for c in o["historia"]],
                rev=sk.get("przychody"), ebit=sk.get("ebit"), wyp=sk.get("wyplaty"),
                cz=w.get("cz"), wz=w.get("wzrost"), et=w.get("etykieta"), sp=o["sygnaly"],
                r1=(o["kurs"] or {}).get("r1"),
                wr=[r["przychody"] for r in lata], we=[r["ebit"] for r in lata])


def _czysc(x):
    if isinstance(x, float):
        return round(x, 6) if x == x and abs(x) != float("inf") else None
    if isinstance(x, dict):
        return {k: _czysc(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_czysc(v) for v in x]
    return x


def _r1(karta):
    k = kurs(karta.get("ceny"))
    return k["r1"] if k else None


def przelicz(katalog_kart, plik_listy, rynek, gpw_indeksy=None, log=print):
    """Dopisuje ocenę metody do każdej karty i zapisuje listę skanera."""
    if not os.path.isdir(katalog_kart):
        log(f"{rynek}: brak katalogu {katalog_kart}")
        return 0
    pliki = sorted(f for f in os.listdir(katalog_kart) if f.endswith(".json"))
    karty = []
    for f in pliki:
        with open(os.path.join(katalog_kart, f)) as fh:
            karty.append((f, json.load(fh)))
    zmiany = [r for r in (_r1(k) for _, k in karty) if r is not None]
    rynek_r1 = statistics.median(zmiany) if zmiany else None
    stara = {}
    if os.path.exists(plik_listy):
        with open(plik_listy) as fh:
            stara = json.load(fh)
    ind = dict(gpw_indeksy or {})
    for r in stara.get("rows") or []:
        if r.get("ind"):
            ind.setdefault(r["t"], r["ind"])
    rows = []
    for f, k in karty:
        if ind.get(k.get("t")):
            k["ind"] = ind[k["t"]]
        o = ocena(k, rynek, rynek_r1)
        k["metoda"] = o
        k.pop("strategia", None)
        (k.get("m") or {}).pop("strategia", None)
        with open(os.path.join(katalog_kart, f), "w") as fh:
            json.dump(_czysc(k), fh, ensure_ascii=False, separators=(",", ":"))
        rows.append(wiersz_listy(k, o, rynek))
    rows.sort(key=lambda r: -(r.get("mc") or 0))
    out = dict(generated_at=stara.get("generated_at") or next((k.get("generated_at") for _, k in karty if k.get("generated_at")), None),
               rynek=rynek, progi=PROGI[rynek], rynek_r1=rynek_r1, n=len(rows), rows=rows)
    for klucz in ("fv_data", "usdpln", "wykluczone", "bez_danych"):
        if klucz in stara:
            out[klucz] = stara[klucz]
    with open(plik_listy, "w") as fh:
        json.dump(_czysc(out), fh, ensure_ascii=False, separators=(",", ":"))
    log(f"{rynek}: metoda przeliczona dla {len(rows)} spółek; spełnia {sum(r['wd'] == 'spelnia' for r in rows)}, "
        f"obserwuj {sum(r['wd'] == 'obserwuj' for r in rows)}.")
    return len(rows)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    dane = argv[0] if argv else os.path.join("docs", "data")
    przelicz(os.path.join(dane, "spolki"), os.path.join(dane, "lista.json"), "USA")
    przelicz(os.path.join(dane, "gpw", "spolki"), os.path.join(dane, "gpw.json"), "GPW")
    return 0


if __name__ == "__main__":
    sys.exit(main())
