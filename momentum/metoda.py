"""Metoda „historia + przyszłość” (książka „Inwestowanie aktywne w praktyce”, s. 221–252) — jedyna strategia aplikacji.

Automatyzujemy tylko to, co da się policzyć z danych:
1. skaner (4 warunki jak w MyFund: przychody / akcję 5Y CAGR, EBIT / akcję 5Y CAGR, kapitalizacja, lata z dywidendą),
2. historia: regularny wzrost przychodów i EBIT, dźwignia operacyjna, długoterminowy trend kursu,
3. wycena: C/Z do prognozowanego zysku odniesione do długoterminowego wzrostu zysku (wzrost > C/Z = atrakcyjnie),
   tabela zwrotu z zysków i kanał ±30 % wokół rosnącej wartości,
4. kiedy sprzedawać: 3–4 kwartały gorszych wyników r/r albo wycena wyprzedzająca wartość o kilka lat.
Ocena biznesu (rynek, monopol, ekspansja, zarząd, ryzyka) zostaje po stronie użytkownika — karta pokazuje pytania.

Liczby z tej metody liczy też docs/js/metoda.js (te same wzory, testy w obu językach).
Całą `ocena` przenosi 1:1 docs/js/silnik.js (raporty z AI dla spółek spoza listy) — zmiana tutaj = zmiana tam;
tests/js/silnik.test.js porównuje oba na wszystkich kartach.
`python -m momentum.metoda [docs/data]` przelicza karty i listy bez pobierania danych.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import statistics
import sys

from momentum import raporty

# Progi skanera. GPW = dokładnie jak w książce. USA: rynek o szybszym wzroście (użytkownik: GPW to „wolniejszy rynek”)
# → wyższe progi wzrostu; kapitalizacja = próg uniwersum; zamiast samej dywidendy zwrot dla akcjonariuszy
# (dywidenda LUB skup akcji), bo w USA skup jest główną formą wypłaty.
PROGI = {
    "GPW": dict(przychody=0.07, ebit=0.07, kapitalizacja=300e6, lata_wyplat=4, wyplata="dywidenda", waluta="PLN"),
    "USA": dict(przychody=0.10, ebit=0.10, kapitalizacja=2e9, lata_wyplat=4, wyplata="dywidenda lub skup", waluta="USD"),
}
LATA = 5                 # okno historii (5 lat)
LATA_PO_STRACIE = 4      # tyle lat zysku operacyjnego po ostatniej stracie wystarcza, by regularność EBIT liczyć od pierwszego zysku
REGULARNY = 4            # wzrost w ≥ 4 z 5 lat = regularny (5 z 5 = idealnie)
KANAL = 0.30             # kanał ±30 % wokół uczciwej wartości (s. 232–234)
# Trend kursu (s. 222–223) wg ustaleń z użytkownikiem (grudzień 2026): porównanie z indeksem, spadki mierzone zmiennością spółki.
ZM_OKNO = 26             # zmienność = odchylenie standardowe tygodniowych zmian z 26 tygodni, w skali roku (× √52)
SPADEK_SIGMA = 1.0       # spadek od szczytu 52 tyg. większy niż 1 × mediana rocznej zmienności spółki = nienormalny
SPADEK_TYG = 9           # „od wielu miesięcy spada” = kurs niżej niż ponad 2 miesiące (9 tygodni) temu
ZM_ODSTAJE = 1.5         # zmienność teraz > 1,5 × mediana z ostatnich lat = „coś jest nie tak”
KOREKTA = -0.10          # indeks −10…−20 % od szczytu = zwykła korekta
BESSA = -0.20            # indeks poniżej −20 % od szczytu i dłużej niż 2 miesiące (9 tyg.) poniżej −10 % = bessa
WZROST_MAX = 0.30        # domyślny wzrost długoterminowy obcinamy do 0–30 % (s. 246: najwyższy przykład autora — „bardzo tanio, jeżeli z dużym prawdopodobieństwem firma będzie rosła o 30 % rocznie”; prognozy analityków 40–400 % to zwykle odbicie z niskiej bazy)
SKUP_TOLERANCJA = 0.01   # skup akcji liczy się, gdy dziś akcji jest najwyżej o 1 % więcej niż przed danym rokiem (nasz próg)
LATA_WYPRZEDZENIA = 3    # sprzedaż: wycena wyprzedza wartość o ≥ 3 lata nawet w optymistycznym scenariuszu (s. 250)
OPTYMIZM = 1.25          # scenariusz optymistyczny = wzrost × 1,25
PODATEK = {"GPW": 0.19, "USA": 0.21}  # CIT do normalizacji zysku
# Rozdział „Jak czytać raporty finansowe” (s. 255–266). Liczby tylko potwierdzają lub obalają scenariusz — nie zmieniają werdyktu.
DLUG_KAPITAL = (1.0, 2.0)  # zobowiązania ÷ kapitał własny: < 1 bezpiecznie; ≥ 2 („dwa–trzy razy większy”) = rozwój mocno na długu
PLYNNOSC_MIN = 1.0       # aktywa obrotowe ÷ zobowiązania krótkoterminowe > 1 = firma ma czym spłacić bieżące zobowiązania
# spółki finansowe zamiast zadłużenia i płynności (nasze progi, nie z książki; użytkownik, grudzień 2026: wariant a — bez darmowego przejścia krótkiej listy)
BUFOR_KAPITALU = (0.08, 0.05)  # kapitał własny ÷ aktywa: ≥ 8 % ok, ≥ 5 % częściowo, niżej „nie”
SPADEK_ZYSKU = 0.25       # stabilny zysk: spadek zysku netto o ponad 25 % r/r; 0 spadków ok, 1 częściowo, ≥ 2 albo strata „nie”
ROCE_MIN = 0.25          # nasz próg (użytkownik, grudzień 2026: „dodaj ROCE >= 25 do naszych kryteriów”) — punkt w „Warunki”, nie filtr
# kolejne kontrole kroku „Sprawozdania” (użytkownik, grudzień 2026: „wszystko jakie są istotne do oceny firmy … która będzie zarabiać jeszcze przez lata
# i rosnąć … jako punkty”); progi NASZE (książka ich nie podaje): (ok, częściowo) — „≥” dla marż i pokrycia odsetek, „≤” dla reszty
ZYSKOWNE_LATA = (5, 4)       # lat z dodatnim zyskiem netto / FCF z ostatnich 5
MARZA_NETTO_FCF = (0.10, 0.05)   # marża netto i marża FCF (suma 5 lat ÷ suma przychodów)
NALEZNOSCI_PP = (0.05, 0.10)     # tempo wzrostu należności minus tempo wzrostu przychodów (pkt proc. rocznie, 3+ lat)
SBC_PRZYCH = (0.05, 0.10)        # koszt programów akcyjnych ÷ przychody
POKRYCIE_ODSETEK = (8.0, 3.0)    # zysk operacyjny ÷ odsetki
DLUG_NETTO_EBIT = (3.0, 5.0)     # dług netto ÷ EBIT (lata potrzebne na spłatę z zysku operacyjnego)
DLUG_KROTKI = (0.25, 0.50)       # udział długu wymagalnego w roku w całym długu
PRZEJECIA_PRZYCH = (0.10, 0.25)  # przejęcia z 3 lat ÷ przychody
OHLSON = (0.10, 0.50)            # prawdopodobieństwo bankructwa wg O-score Ohlsona (film: „poniżej 10 %”, około 50 % = poważny alarm); INFORMACJA
OHLSON_DEFLATOR = 6.0            # nasze przybliżenie: wskaźnik cen PKB USA dziś ÷ 1968 (Ohlson deflował aktywa do dolarów z 1968 r.)
GOTOWKA_ZYSK = (1.0, 0.8)  # nasze progi: CFO ÷ zysk netto (5 lat) ≥ 1 potwierdza zysk, < 0,8 — sprawdź należności
EBIT_ZR = {   # skąd EBIT, gdy spółka nie raportuje linii „zysk operacyjny” (ocena.ebit_zastepczy; użytkownik, grudzień 2026)
    "przed_pod": "zysk przed opodatkowaniem (bank / ubezpieczyciel)",
    "przed_pod_odsetki": "zysk przed opodatkowaniem + koszty odsetek (brak linii „zysk operacyjny” w raportach)",
}
PRZYCH_ZR = {  # skąd przychody, gdy spółka nie raportuje linii „przychody ze sprzedaży” (użytkownik, grudzień 2026: banki „wynik odsetkowy plus prowizyjny”)
    "bank": "przychody banku = wynik z tytułu odsetek + wynik z tytułu prowizji",
    "bank_usa": "przychody banku w USA = przychody netto po kosztach odsetek (RevenuesNetOfInterestExpense) albo wynik odsetkowy netto + przychody nieodsetkowe — bez samych prowizji",
}
# kolumny hist.fin po dacie końca roku; od „ppe” (grudzień 2026, ocena jakości USA): PP&E netto, wartość firmy, wartości niematerialne,
# zyski zatrzymane, przychody odroczone (krótkoterminowe), RPO, zapasy — puste końcowe kolumny są obcinane (GPW ich nie ma)
FIN_POLA = ("ocf", "capex", "assets", "eq", "aobr", "lc", "nal", "cash", "zob", "ppe", "goodwill", "wnip", "re", "odr", "rpo", "zapasy")
FIN_PODST = 9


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


def _blisko(serie, e, tol=45):
    """Wartość z serii {data: wartość} najbliższa dacie końca roku `e` (± `tol` dni)."""
    if not serie or not e:
        return None
    if e in serie:
        return serie[e]
    import datetime as _dt
    d0 = _dt.date.fromisoformat(e[:10])
    best = min(((abs((_dt.date.fromisoformat(d[:10]) - d0).days), v) for d, v in serie.items() if v is not None), default=None)
    return best[1] if best and best[0] <= tol else None


def wiersze_fin(lata, serie):
    """Wiersze hist.fin: [koniec roku, CFO, CapEx (dodatni), aktywa, kapitał własny, aktywa obrotowe,
    zobowiązania krótkoterminowe, należności, gotówka, zobowiązania ogółem]."""
    out = []
    for e in lata:
        w = {k: _blisko(serie.get(k) or {}, e) for k in FIN_POLA}
        if w["capex"] is not None:
            w["capex"] = abs(w["capex"])
        if w["zob"] is None and w["assets"] is not None and w["eq"] is not None:
            w["zob"] = w["assets"] - w["eq"]
        if any(v is not None for v in w.values()):
            r = [e] + [None if w[k] is None else round(float(w[k]), 0) for k in FIN_POLA]
            while len(r) > FIN_PODST + 1 and r[-1] is None:
                r.pop()
            out.append(r)
    return out


SEKTORY_FINANSOWE = ("Financial", "Financial Services")


def finansowa(karta):
    """Bank, ubezpieczyciel, firma płatnicza — sektor z karty (USA „Financial”, GPW „Financial Services”)."""
    return karta.get("sector") in SEKTORY_FINANSOWE


def ohlson(x, poprz):
    """Prawdopodobieństwo bankructwa wg O-score Ohlsona (1980) z ostatniego roku `x` i poprzedniego `poprz` (słowniki z `sprawozdania.lata`).
    Zamiast „funduszy z działalności” bierzemy CFO (nasze przybliżenie), rozmiar = ln(aktywa w tys. USD ÷ OHLSON_DEFLATOR). → P albo None."""
    import math
    ta, tl, ca, cl = x.get("aktywa"), x.get("zobowiazania"), x.get("aobr"), x.get("zob_kr")
    ni, ni0, cfo = x.get("zysk"), (poprz or {}).get("zysk"), x.get("cfo")
    if None in (ta, tl, ca, cl, ni, ni0, cfo) or ta <= 0 or tl <= 0 or ca <= 0:
        return None
    chin = (ni - ni0) / (abs(ni) + abs(ni0)) if abs(ni) + abs(ni0) else 0.0
    o = (-1.32 - 0.407 * math.log(ta / 1000 / OHLSON_DEFLATOR) + 6.03 * tl / ta - 1.43 * (ca - cl) / ta + 0.0757 * cl / ca
         - 2.37 * ni / ta - 1.83 * cfo / tl + 0.285 * (1 if ni < 0 and ni0 < 0 else 0) - 1.72 * (1 if tl > ta else 0) - 0.521 * chin)
    return 1 / (1 + math.exp(-o)) if o > -700 else 0.0


def sprawozdania(karta, rynek="USA"):
    """Krok „Sprawozdania finansowe”: rachunek zysków i strat (ostatni rok), CFO vs zysk netto, FCF, bilans.
    Informacyjnie — autor: „żaden wskaźnik finansowy nie myśli za inwestora”."""
    m = karta.get("m") or {}
    hist = karta.get("hist") or {}
    fin = {r[0]: dict(zip(FIN_POLA, r[1:])) for r in hist.get("fin") or [] if r}
    lata = []
    for r in [r for r in hist.get("y") or [] if r and r[1] is not None][-8:]:
        f = fin.get(r[0]) or {}
        ocf, capex = f.get("ocf"), f.get("capex")
        fcf = ocf - capex if ocf is not None and capex is not None else _rok(r, 3)
        zob, eq = f.get("zob"), f.get("eq")
        lata.append(dict(rok=r[0], przychody=r[1], ebit=_rok(r, 5), zysk=_rok(r, 2), cfo=ocf, capex=capex, fcf=fcf,
                         aktywa=f.get("assets"), kapital=eq, zobowiazania=zob, aobr=f.get("aobr"), zob_kr=f.get("lc"),
                         naleznosci=f.get("nal"), gotowka=f.get("cash"),
                         roce=(_rok(r, 5) / (f["assets"] - f["lc"]) if _rok(r, 5) is not None and f.get("assets") is not None
                               and f.get("lc") is not None and f["assets"] - f["lc"] > 0 else None),
                         dlug_kapital=zob / eq if zob is not None and eq and eq > 0 else None,
                         plynnosc=f["aobr"] / f["lc"] if f.get("aobr") is not None and f.get("lc") else None))
    ost = lata[-LATA:]

    # rachunek zysków i strat — ostatni rok obrotowy (przychody → EBIT → zysk netto)
    rzis = None
    if lata and lata[-1]["ebit"] is not None and lata[-1]["zysk"] is not None and lata[-1]["przychody"]:
        x = lata[-1]
        rzis = dict(rok=x["rok"], przychody=x["przychody"], koszty=x["przychody"] - x["ebit"], ebit=x["ebit"],
                    finanse_podatek=x["ebit"] - x["zysk"], zysk=x["zysk"])

    # 1. zysk netto znajduje potwierdzenie w gotówce (CFO)
    pary = [(r["cfo"], r["zysk"]) for r in ost if r["cfo"] is not None and r["zysk"] is not None]
    s_cfo, s_ni = sum(a for a, _ in pary), sum(b for _, b in pary)
    konw = s_cfo / s_ni if len(pary) >= 3 and s_ni > 0 else None
    zrodlo = "suma 5 lat"
    if konw is None and m.get("ocf_net_income") is not None:
        konw, zrodlo = m["ocf_net_income"], "mediana 5 lat"
    st1 = "brak" if konw is None else ("ok" if konw >= GOTOWKA_ZYSK[0] else "czesc" if konw >= GOTOWKA_ZYSK[1] else "nie")
    if s_ni <= 0 and len(pary) >= 3:
        st1 = "ok" if s_cfo > 0 else "nie"

    # 2. CFO regularnie rośnie
    cfo = [r["cfo"] for r in lata[-(LATA + 1):]]           # 5 przejść rok do roku, jak w kroku „Historia”
    cw, cn = _lata_wzrostu(cfo)
    ujemne = sum(1 for v in cfo[-LATA:] if v is not None and v <= 0)
    st2 = "brak" if cn < 3 else ("nie" if ujemne or cw < cn - 2 else "ok" if cw >= min(REGULARNY, cn - 1) else "czesc")

    # 3. FCF = CFO − CapEx
    fcf = [r["fcf"] for r in ost if r["fcf"] is not None]
    fw, fn = _lata_wzrostu(fcf)
    if len(fcf) < 3:
        st3, op3 = "brak", None
    elif fcf[-1] <= 0:
        st3, op3 = "czesc", "ujemny — nie musi oznaczać problemów, jeśli spółka inwestuje w rozwój; sprawdź, czy inwestycje mają realną szansę się zwrócić"
    elif fcf[-1] > fcf[0] and fw >= fn - 1:
        st3, op3 = "ok", "rośnie — działalność przynosi coraz więcej gotówki po inwestycjach"
    else:
        st3, op3 = "czesc", "dodatni, ale nie rośnie regularnie — sprawdź, skąd zmiany"

    # 4. zobowiązania ÷ kapitał własny
    dk = next((r["dlug_kapital"] for r in reversed(lata) if r["dlug_kapital"] is not None), None)
    ujemny_kap = bool(lata) and lata[-1]["kapital"] is not None and lata[-1]["kapital"] <= 0
    op4 = "zobowiązania ogółem (kredyty, obligacje, faktury) ÷ kapitał własny"
    if dk is None and not ujemny_kap and m.get("de") is not None:
        dk, op4 = m["de"], "dług finansowy ÷ kapitał własny (brak bilansu w danych rocznych)"
    st4 = "nie" if ujemny_kap else ("brak" if dk is None else "ok" if dk < DLUG_KAPITAL[0] else "czesc" if dk < DLUG_KAPITAL[1] else "nie")

    # 5. płynność bieżąca
    pl = next((r["plynnosc"] for r in reversed(lata) if r["plynnosc"] is not None), None)
    if pl is None and m.get("cr") is not None:
        pl = m["cr"]
    st5 = "brak" if pl is None else ("ok" if pl > PLYNNOSC_MIN else "nie")
    # banki, ubezpieczyciele, firmy płatnicze: zobowiązania (depozyty, rezerwy) to surowiec działalności, a bilans nie dzieli się na obrotowy
    # i trwały — oba wskaźniki dla nich nic nie mówią, więc „nie dotyczy” zamiast kary (audyt, grudzień 2026)
    n4, n5, op5 = "Zadłużenie: zobowiązania ÷ kapitał własny", "Płynność bieżąca: aktywa obrotowe ÷ zobowiązania krótkoterminowe", None
    if finansowa(karta):
        n4, n5 = "Bufor kapitałowy: kapitał własny ÷ aktywa (zamiast zadłużenia)", "Stabilny zysk netto w 5 latach (zamiast płynności)"
        st4, dk, op4 = _bufor_kapitalu(lata)
        st5, pl, op5 = _stabilny_zysk(ost)

    # 7. ROCE = zysk operacyjny ÷ (aktywa − zobowiązania krótkoterminowe); m.roce (12 m) albo ostatni rok obrotowy. Nasz próg, nie z książki
    roce, op7 = m.get("roce"), "zysk operacyjny z 12 miesięcy ÷ (aktywa − zobowiązania krótkoterminowe)"
    if roce is None:
        x = next((r for r in reversed(lata) if r["ebit"] is not None and r["aktywa"] is not None and r["zob_kr"] is not None), None)
        if x and x["aktywa"] - x["zob_kr"] > 0:
            roce, op7 = x["ebit"] / (x["aktywa"] - x["zob_kr"]), f"EBIT roku {x['rok'][:4]} ÷ (aktywa − zobowiązania krótkoterminowe)"
    st7 = "brak" if roce is None else ("ok" if roce >= ROCE_MIN else "nie")
    if finansowa(karta):
        st7, op7 = "nd", "nie dotyczy spółek finansowych — kapitał zaangażowany banku i ubezpieczyciela to depozyty i rezerwy"

    # 6. skąd pieniądze na wypłaty (skup + dywidendy): z wolnej gotówki czy z długu (s. 263: FCF można przeznaczyć m.in. na skup lub dywidendę)
    st6, w6, op6 = _wyplaty_z_fcf(lata, hist)

    # ----- kolejne kontrole (nasze progi, zob. stałe wyżej); brak danych = „brak”, spółki finansowe: „nd” tam, gdzie wskaźnik nic nie mówi -----
    def _wyzej(v, prog):
        return "brak" if v is None else "ok" if v >= prog[0] else "czesc" if v >= prog[1] else "nie"

    def _nizej(v, prog):
        return "brak" if v is None else "ok" if v <= prog[0] else "czesc" if v <= prog[1] else "nie"

    fin_nd = finansowa(karta)
    nd_txt = "nie dotyczy spółek finansowych"
    # 8–9. regularność: lata z dodatnim zyskiem netto i FCF (z 5)
    zl = [r["zysk"] for r in ost if r["zysk"] is not None]
    fl = [r["fcf"] for r in ost if r["fcf"] is not None]

    def _lata_dodatnie(w):
        if len(w) < 3:
            return "brak", None
        n = sum(1 for v in w if v > 0)
        return ("ok" if n >= ZYSKOWNE_LATA[0] else "czesc" if n >= ZYSKOWNE_LATA[1] else "nie"), [n, len(w)]

    st8, v8 = _lata_dodatnie(zl)
    st9, v9 = _lata_dodatnie(fl)
    if fin_nd:
        st9, v9 = "nd", None
    # 10–11. marża netto i marża FCF (suma 5 lat ÷ suma przychodów)
    def _marza(klucz):
        w = [(r[klucz], r["przychody"]) for r in ost if r[klucz] is not None and r["przychody"]]
        return sum(a for a, _ in w) / sum(b for _, b in w) if len(w) >= 3 else None

    mn, mf = _marza("zysk"), _marza("fcf")
    st10, st11 = _wyzej(mn, MARZA_NETTO_FCF), _wyzej(mf, MARZA_NETTO_FCF)
    if fin_nd:
        st11 = "nd"
    # 12. należności rosną szybciej niż przychody? (sprzedaż „na kredyt” — s. 255–266: sprawdź należności)
    nal_pp, op12 = None, None
    z_nal = [(i, r) for i, r in enumerate(lata) if r["naleznosci"] and r["naleznosci"] > 0 and r["przychody"] and r["przychody"] > 0]
    if len(z_nal) >= 2:
        (i0, a), (i1, b) = z_nal[0 if len(z_nal) < 4 else -4], z_nal[-1]
        n = i1 - i0
        if n >= 3:
            nal_pp = (b["naleznosci"] / a["naleznosci"]) ** (1 / n) - (b["przychody"] / a["przychody"]) ** (1 / n)
            op12 = f"należności {a['rok'][:4]}→{b['rok'][:4]} vs przychody, różnica tempa w pkt proc. rocznie"
    st12 = _nizej(nal_pp, NALEZNOSCI_PP)
    if fin_nd:
        st12 = "nd"
    # 13. koszt programów akcyjnych (SBC) ÷ przychody — ukryty koszt, którego nie widać w FCF
    y_sbc = [(r[0], _rok(r, 4), r[1]) for r in hist.get("y") or [] if r and r[1]]
    sbc_o = next(((a / c) for _, a, c in reversed(y_sbc) if a is not None and c), None)
    st13 = "nd" if sbc_o is None else _nizej(sbc_o, SBC_PRZYCH)
    # 14. pokrycie odsetek zyskiem operacyjnym (m.interest_coverage, 50 = brak odsetek)
    pok = m.get("interest_coverage")
    st14 = _wyzej(pok, POKRYCIE_ODSETEK)
    if fin_nd:
        st14 = "nd"
    # 15. dług netto ÷ EBIT: ile lat zysku operacyjnego trzeba, by spłacić dług po odjęciu gotówki
    q = sorted((r for r in hist.get("q") or [] if r and r[0]), key=lambda r: r[0])
    dn, ebit_t, op15 = None, None, None
    if q and len(q[-1]) > 5 and q[-1][4] is not None and q[-1][5] is not None:
        dn = q[-1][5] - q[-1][4]
        ebit_t = _ttm(q, len(q) - 1, 6) if len(q[-1]) > 6 else None
        if ebit_t is None and lata and lata[-1]["ebit"] is not None:
            ebit_t = lata[-1]["ebit"]
    if dn is None:
        st15, v15 = "brak", None
    elif dn <= 0:
        st15, v15, op15 = "ok", 0.0, "gotówka netto — gotówka większa niż dług"
    elif ebit_t is None:
        st15, v15 = "brak", None
    elif ebit_t <= 0:
        st15, v15, op15 = "nie", None, "dług netto przy braku zysku operacyjnego"
    else:
        v15 = dn / ebit_t
        st15 = _nizej(v15, DLUG_NETTO_EBIT)
    if fin_nd:
        st15, v15 = "nd", None
    # 16. udział długu wymagalnego w ciągu roku (ryzyko refinansowania, Lynch) — brak długu = ok
    dk_kr = m.get("dlug_krotki")
    st16 = "nd" if dk_kr is None else _nizej(dk_kr, DLUG_KROTKI)
    if fin_nd:
        st16 = "nd"
    # 17. przejęcia: wzrost z przejęć na kredyt to ryzyko (s. 260 — organiczny czy z przejęć)
    pj = m.get("przejecia_3l")
    st17 = "nd" if pj is None else _nizej(pj, PRZEJECIA_PRZYCH)

    # 18. prawdopodobieństwo bankructwa (Ohlson) — INFORMACJA, nie punkt (film o skanerze USA); skalibrowane na spółkach USA, więc GPW i finansowe „nd”
    po = ohlson(lata[-1], lata[-2]) if len(lata) >= 2 and not fin_nd and rynek == "USA" else None
    st18 = "nd" if fin_nd or rynek != "USA" else _nizej(po, OHLSON)
    op18 = "informacja, bez punktu; CFO zamiast „funduszy z działalności”"
    if lata and lata[-1].get("zobowiazania") is not None and lata[-1].get("aktywa") and lata[-1]["zobowiazania"] > lata[-1]["aktywa"]:
        op18 = "zobowiązania większe od aktywów (często po skupach akcji) — model ostro to karze, sprawdź, czy spółka generuje gotówkę"

    kontrole = [
        _chk("zysk_gotowka", "Zysk netto ma potwierdzenie w gotówce z działalności (CFO)", st1, konw, zrodlo),
        _chk("cfo_rosnie", "Przepływy operacyjne (CFO) regularnie rosną", st2, [cw, cn], f"ujemne CFO w {ujemne} z {len(ost)} lat" if ujemne else None),
        _chk("fcf", "Wolne przepływy pieniężne (FCF = CFO − CapEx)", st3, fcf[-1] if fcf else None, op3),
        _chk("dlug_kapital", n4, st4, dk, "ujemny kapitał własny" if ujemny_kap else op4),
        _chk("plynnosc", n5, st5, pl, op5),
        _chk("wyplaty_fcf", "Skup akcji i dywidendy finansowane z wolnej gotówki (FCF), nie z długu", st6, w6, op6),
        _chk("roce", "ROCE co najmniej 25% (zwrot z zaangażowanego kapitału)", st7, roce, op7),
        _chk("zysk_lata", "Zysk netto dodatni w każdym z ostatnich 5 lat", st8, v8, None),
        _chk("fcf_lata", "Wolne przepływy (FCF) dodatnie w każdym z ostatnich 5 lat", st9, v9, nd_txt if st9 == "nd" else None),
        _chk("marza_netto", "Marża netto (zysk ÷ przychody, 5 lat) co najmniej 10%", st10, mn, None),
        _chk("marza_fcf", "Marża FCF (wolna gotówka ÷ przychody, 5 lat) co najmniej 10%", st11, mf, nd_txt if st11 == "nd" else None),
        _chk("naleznosci", "Należności nie rosną szybciej niż przychody", st12, nal_pp, nd_txt if st12 == "nd" else op12),
        _chk("sbc", "Koszt programów akcyjnych (SBC) do 5% przychodów", st13, sbc_o, "spółka nie raportuje kosztu programów akcyjnych" if st13 == "nd" else None),
        _chk("pokrycie_odsetek", "Zysk operacyjny pokrywa odsetki co najmniej 8×", st14, pok, nd_txt if st14 == "nd" else ("brak odsetek do zapłaty" if pok is not None and pok >= 50 else None)),
        _chk("dlug_netto_ebit", "Dług netto ÷ EBIT do 3 lat zysku operacyjnego", st15, v15, nd_txt if st15 == "nd" else op15),
        _chk("dlug_krotki", "Dług wymagalny w ciągu roku do 25% całego długu", st16, dk_kr, nd_txt if fin_nd else "brak długu" if st16 == "nd" else None),
        _chk("przejecia", "Przejęcia z 3 lat do 10% przychodów (wzrost organiczny)", st17, pj, "brak przejęć w danych" if st17 == "nd" else None),
        _chk("ohlson", "Prawdopodobieństwo bankructwa (Ohlson) poniżej 10%", st18, po,
             "tylko spółki USA spoza sektora finansowego (wskaźnik skalibrowany na ich danych)" if st18 == "nd" else op18),
    ]
    return dict(lata=lata, rzis=rzis, kontrole=kontrole, uwagi=sum(c["s"] == "nie" for c in kontrole))


def _bufor_kapitalu(lata):
    """Spółka finansowa: kapitał własny ÷ aktywa ostatniego roku z bilansem (zobowiązania banku i ubezpieczyciela to depozyty i rezerwy,
    więc zamiast zobowiązań ÷ kapitał liczymy, jaką część aktywów pokrywa własny kapitał). → (status, wartość, opis)."""
    x = next((r for r in reversed(lata) if r["kapital"] is not None and r["aktywa"]), None)
    if x is None:
        return "brak", None, None
    v = x["kapital"] / x["aktywa"]
    st = "ok" if v >= BUFOR_KAPITALU[0] else "czesc" if v >= BUFOR_KAPITALU[1] else "nie"
    return st, v, (f"spółka finansowa — kapitał własny ÷ aktywa {x['rok'][:4]}; ≥ 8 % ok, 5–8 % częściowo (nasze progi); "
                   "niski wskaźnik bywa strukturalny (środki klientów, aktywa rachunków wydzielonych w bilansie) — sprawdź w raporcie")


def _stabilny_zysk(ost):
    """Spółka finansowa: zysk netto bez strat i bez spadków > 25 % r/r w oknie 5 lat (odporność zamiast płynności bieżącej). → (status, najgorsza zmiana r/r, opis)."""
    z = [r["zysk"] for r in ost if r["zysk"] is not None]
    if len(z) < 3:
        return "brak", None, None
    zm = [b / a - 1 for a, b in zip(z, z[1:]) if a > 0]
    najg = min(zm) if zm else None
    spadki = sum(1 for v in zm if v < -SPADEK_ZYSKU)
    st = "nie" if min(z) <= 0 or spadki >= 2 else "czesc" if spadki == 1 else "ok"
    op = ("strata netto w oknie 5 lat" if min(z) <= 0 else f"spadki zysku netto o ponad 25 % r/r: {spadki} z {len(zm)}") + \
        " · spółka finansowa — zamiast płynności bieżącej (bilans bez podziału na obrotowy i trwały); nasz próg"
    return st, najg, op


def _dlug_na(hist, data, fin_lata):
    """Dług finansowy na koniec roku `data` (kwartały hist.q[5], ±100 dni); bez nich — zobowiązania ogółem z bilansu."""
    from datetime import date
    d0 = date.fromisoformat(data[:10])
    kw = [(abs((date.fromisoformat(q[0][:10]) - d0).days), q[5]) for q in hist.get("q") or [] if q and len(q) > 5 and q[5] is not None]
    kw = [x for x in kw if x[0] <= 100]
    if kw:
        return min(kw)[1], "dług finansowy"
    r = next((x for x in fin_lata if x["rok"] == data), None)
    return (r["zobowiazania"], "zobowiązania ogółem") if r and r.get("zobowiazania") is not None else (None, None)


def _wyplaty_z_fcf(lata, hist):
    """Suma wypłat (skup + dywidendy) i FCF z 5 lat oraz zmiana długu w tym czasie → (status, [wypłaty, FCF, zmiana długu], opis).
    Nasze progi: wypłaty ≤ FCF = z wolnej gotówki; większe, a dług urósł o co najmniej połowę różnicy = część na kredyt."""
    y = {r[0]: r for r in hist.get("y") or [] if r}
    okno = lata[-LATA:]
    wyp = [(_rok(y.get(r["rok"], []), 6), _rok(y.get(r["rok"], []), 7)) for r in okno]
    if len(okno) < 3 or all(s is None and d is None for s, d in wyp):
        return "brak", None, None
    W = sum((s or 0) + (d or 0) for s, d in wyp)
    fcf = [r["fcf"] for r in okno if r["fcf"] is not None]
    if W <= 0:
        return "brak", [0, sum(fcf) if fcf else None, None], "spółka nie wypłacała gotówki akcjonariuszom"
    if len(fcf) < 3:
        return "brak", [W, None, None], None
    F = sum(fcf)
    start = lata[-LATA - 1]["rok"] if len(lata) > LATA else okno[0]["rok"]
    (d0, rodzaj), (d1, _) = _dlug_na(hist, start, lata), _dlug_na(hist, okno[-1]["rok"], lata)
    dD = d1 - d0 if d0 is not None and d1 is not None else None
    jaki = rodzaj or "dług"
    if W <= F:
        return "ok", [W, F, dD], f"wypłaty z 5 lat to {W / F * 100:.0f}% wolnej gotówki" if F > 0 else None
    luka = W - F
    if dD is not None and dD >= 0.5 * luka:
        return "nie", [W, F, dD], f"wypłaty większe niż FCF, a {jaki} wzrósł — część skupu i dywidend sfinansowana kredytem"
    return "czesc", [W, F, dD], "wypłaty większe niż FCF — różnica z gotówki w kasie" + ("" if dD is not None else " lub z długu (brak danych o długu)")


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


def _ttm(q, i, kol):
    """Suma 4 kwartałów kończących się na q[i] (kolumna `kol`) — tylko gdy kwartały są kolejne (≈ 1 rok)."""
    from datetime import date
    if i < 3:
        return None
    w = [r[kol] if len(r) > kol else None for r in q[i - 3:i + 1]]
    if any(v is None for v in w):
        return None
    dni = (date.fromisoformat(q[i][0][:10]) - date.fromisoformat(q[i - 3][0][:10])).days
    return sum(w) if 240 <= dni <= 300 else None


def _na_akcje_ttm(hist, lata, kol):
    """CAGR 5 lat z ostatnich 4 kwartałów (jak skaner MyFund z książki: „Okres: ostatni kwartał”, s. 226–228):
    suma 4 ostatnich kwartałów vs suma 4 kwartałów sprzed 5 lat, na akcję, gdy znamy liczbę akcji z obu dat.
    Zwraca (CAGR, na_akcje, koniec) albo None, gdy brakuje kwartałów (wtedy skaner liczy z lat obrotowych)."""
    from datetime import date, timedelta
    q = sorted((r for r in (hist or {}).get("q") or [] if r and r[0]), key=lambda r: r[0])
    if len(q) < 24:
        return None
    i = len(q) - 1
    while i >= 23 and _ttm(q, i, kol) is None and i > len(q) - 3:   # ostatni kwartał bez danych (np. brak EBIT) — o jeden wstecz
        i -= 1
    teraz = _ttm(q, i, kol)
    if teraz is None:
        return None
    d1 = date.fromisoformat(q[i][0][:10])
    cel = d1 - timedelta(days=round(LATA * 365.25))
    j = min(range(i), key=lambda k: abs((date.fromisoformat(q[k][0][:10]) - cel).days))
    if abs((date.fromisoformat(q[j][0][:10]) - cel).days) > 45:
        return None
    przed = _ttm(q, j, kol)
    if przed is None:
        return None
    ltm = (hist or {}).get("ltm") or []
    a1 = ltm[5] if len(ltm) > 5 and ltm[5] and ltm[0] and abs((date.fromisoformat(ltm[0][:10]) - d1).days) <= 100 else (lata[-1].get("akcje") if lata else None)
    a0 = None
    if lata:
        kand = [(abs((date.fromisoformat(r["rok"][:10]) - date.fromisoformat(q[j][0][:10])).days), r.get("akcje")) for r in lata if r.get("akcje")]
        kand = [x for x in kand if x[0] <= 200]
        a0 = min(kand)[1] if kand else None
    if a0 and a1:
        return cagr(przed / a0, teraz / a1, LATA), True, q[i][0]
    return cagr(przed, teraz, LATA), False, q[i][0]


def _od_zysku(lata, klucz):
    """Strata (wartość ≤ 0) w oknie 5 lat, a teraz zysk: CAGR od pierwszego roku z zyskiem po ostatniej stracie, w krótszym okresie
    (użytkownik, grudzień 2026: „liczyć od pierwszego zysku”). Co najmniej 2 lata wzrostu. Zwraca (CAGR, na_akcje, lat) albo None."""
    okno = lata[-(LATA + 1):]
    if len(okno) < 3 or any(r.get(klucz) is None for r in okno):
        return None
    if okno[-1][klucz] <= 0 or all(r[klucz] > 0 for r in okno):
        return None
    i = max(j for j, r in enumerate(okno) if r[klucz] <= 0) + 1
    n = len(okno) - 1 - i
    if n < 2:
        return None
    a, b = okno[i], okno[-1]
    if a.get("akcje") and b.get("akcje"):
        return cagr(a[klucz] / a["akcje"], b[klucz] / b["akcje"], n), True, n
    return cagr(a[klucz], b[klucz], n), False, n


def powod_braku(lata, klucz):
    """Dlaczego CAGR do skanera się nie liczy — opis do karty (brak danych ≠ niespełniony warunek)."""
    if len(lata) < LATA + 1:
        return f"brak danych: {len(lata)} lat obrotowych w danych, potrzeba 6 (krótka historia) — możesz uzupełnić z AI"
    okno = lata[-(LATA + 1):]
    braki = [r["rok"][:4] for r in okno if r.get(klucz) is None]
    if braki:
        co = "przychodów" if klucz == "przychody" else "EBIT"
        return f"brak danych: brak {co} za {', '.join(braki)} — możesz uzupełnić z AI"
    if okno[-1][klucz] <= 0:
        return "strata teraz — wzrostu nie da się policzyć"
    return "strata w ostatnich 2 latach — za krótko, żeby liczyć wzrost od pierwszego zysku"


def skaner_cagr(hist, lata, klucz):
    """CAGR do skanera: z ostatnich 4 kwartałów (jak MyFund), a bez kwartałów sprzed 5 lat — z lat obrotowych; po stracie —
    od pierwszego roku z zyskiem (krótszy okres). Zwraca (CAGR, na_akcje, źródło); źródło "od_zysku:N" = N lat od pierwszego zysku."""
    t = _na_akcje_ttm(hist, lata, 1 if klucz == "przychody" else 6)
    if t is not None and t[0] is not None:
        return t[0], t[1], "ttm"
    c, ps = _na_akcje(lata, klucz)
    if c is not None:
        return c, ps, "lata"
    z = _od_zysku(lata, klucz)
    if z is not None and z[0] is not None:
        return z[0], z[1], f"od_zysku:{z[2]}"
    if t is not None:
        return t[0], t[1], "ttm"
    return c, ps, "lata"




def _z_biezacym_rokiem(lata, hist):
    """Lata obrotowe + bieżący rok z ostatnich 12 miesięcy (hist.ltm), gdy kończą się ≥ 9 miesięcy po ostatnim roku
    obrotowym i była w nich wypłata. Skaner MyFund z książki (s. 228–229) liczy też dywidendę wypłaconą w bieżącym roku —
    bez tego spółka, która właśnie wypłaciła 4. dywidendę z rzędu, miałaby u nas 3 lata (np. DIG, VRC)."""
    ltm = (hist or {}).get("ltm")
    if not lata or not ltm or len(ltm) < 5 or not ltm[0] or not lata[-1].get("rok"):
        return lata
    from datetime import date
    try:
        dni = (date.fromisoformat(ltm[0][:10]) - date.fromisoformat(lata[-1]["rok"][:10])).days
    except ValueError:
        return lata
    if dni < 270 or not ((ltm[4] or 0) > 0 or (ltm[3] or 0) > 0):
        return lata
    akcje = ltm[5] if len(ltm) > 5 else None
    return lata + [dict(rok=ltm[0], skup=ltm[3] or 0, dywidenda=ltm[4] or 0, akcje=akcje or lata[-1].get("akcje"))]


def _lata_wyplat(lata, rynek):
    """(liczba lat, ile lat ze skupem odrzucono przez rosnącą liczbę akcji)."""
    n, odrz = 0, 0
    teraz = lata[-1].get("akcje") if lata else None
    for i in range(len(lata) - 1, -1, -1):
        r = lata[i]
        d, s = r.get("dywidenda"), r.get("skup")
        if d is None and (rynek != "USA" or s is None):
            break
        skup = False
        if rynek == "USA" and (s or 0) > 0:
            przed = lata[i - 1].get("akcje") if i > 0 else None
            skup = not (teraz and przed) or teraz <= przed * (1 + SKUP_TOLERANCJA)
            odrz += not skup and not (d or 0) > 0
        if not ((d or 0) > 0 or skup):
            break
        n += 1
    return n, odrz


def zmiennosc(c, okno=ZM_OKNO):
    """Roczna zmienność kroczącą: odchylenie standardowe tygodniowych zmian z `okno` tygodni × √52 (None na początku)."""
    zw = [c[i] / c[i - 1] - 1 if c[i - 1] else 0.0 for i in range(1, len(c))]
    out = [None] * len(c)
    for i in range(okno, len(c)):
        out[i] = statistics.pstdev(zw[i - okno:i]) * math.sqrt(52)
    return out


def _seria(ceny):
    return [x for x in ((ceny or {}).get("c") or []) if x]


def stan_rynku(c):
    """Stan indeksu: spadek od szczytu 52 tyg., od ilu tygodni jest ≥ 10 % pod szczytem i stan: spokój / korekta / bessa."""
    if len(c) < 60:
        return None
    dd = [c[i] / max(c[max(0, i - 51):i + 1]) - 1 for i in range(len(c))]
    tyg = 0
    while tyg < len(dd) and dd[-1 - tyg] <= KOREKTA:
        tyg += 1
    teraz = dd[-1]
    stan = "bessa" if teraz <= BESSA and tyg > SPADEK_TYG else "korekta" if teraz <= KOREKTA else "spokoj"
    zm = [x for x in zmiennosc(c) if x is not None]
    return dict(od_szczytu=teraz, tyg_pod=tyg, stan=stan, zm=zm[-1] if zm else None,
                zm_med=statistics.median(zm) if zm else None)


def kurs(ceny, indeks=None, nazwa_indeksu=None):
    """Trend kursu z tygodniowych notowań (s. 222–223): zmiana 1 / 3 / 5 lat, spadek od szczytu 52 tyg. względem własnej
    zmienności spółki, zmienność teraz vs mediana z ostatnich lat, porównanie z indeksem (spadek z rynkiem = okazja)."""
    c = _seria(ceny)
    if len(c) < 60:
        return None

    def zm(k):
        return c[-1] / c[-1 - k] - 1 if len(c) > k and c[-1 - k] > 0 else None
    zs = [x for x in zmiennosc(c) if x is not None]
    zm_teraz, zm_med = (zs[-1], statistics.median(zs)) if zs else (None, None)
    i = stan_rynku(_seria(indeks)) if indeks else None
    return dict(r6=zm(26), r1=zm(52), r3=zm(156), r5=c[-1] / c[0] - 1 if len(c) >= 250 else None,
                od_szczytu=c[-1] / max(c[-52:]) - 1, spada=len(c) > SPADEK_TYG and c[-1] < c[-1 - SPADEK_TYG],
                zm=zm_teraz, zm_med=zm_med, indeks=nazwa_indeksu if i else None, rynek=i)


_GORSZY = {"ok": 0, "czesc": 1, "nie": 2, "brak": 1}


def indeks_spolki(karta, rynek):
    """USA — S&P 500; GPW — indeks, do którego należy spółka (WIG20 / mWIG40 / sWIG80)."""
    return "S&P 500" if rynek == "USA" else karta.get("ind") if karta.get("ind") in ("WIG20", "mWIG40", "sWIG80") else None


def _opis_trendu(k):
    if not k:
        return None
    rn = k.get("rynek")
    if not rn:
        return "brak notowań indeksu"
    st = {"spokoj": "rynek spokojny", "korekta": "rynek w korekcie", "bessa": "bessa"}[rn["stan"]]
    return f"{k['indeks']}: {rn['od_szczytu'] * 100:+.1f}% od szczytu 52 tyg. ({st})"


def trend_kursu(k):
    """Ocena trendu (s. 222–223), trzy części — wynik = najgorsza:
    1. długi trend: kurs wyżej niż 3 i 5 lat temu;
    2. spadek: kurs niżej niż ponad 2 miesiące temu i spadek od szczytu > 1 × mediana zmienności spółki — przy spokojnym
       rynku „nie”; w korekcie / bessie liczy się, czy spółka (w jednostkach swojej zmienności) spada mniej niż indeks —
       tak „ok”, nie „częściowo” (rynek musi odbić, żeby było wiadomo, jak spółka zareaguje);
    3. zmienność teraz > 1,5 × mediana z ostatnich lat = „częściowo”, chyba że tak samo zmienny jest cały rynek."""
    if not k or k["r3"] is None:
        return "brak", {}
    dl = "nie" if k["r3"] < 0 or (k["r5"] is not None and k["r5"] < 0) else "ok"
    rn = k.get("rynek") or {}
    sp = "ok"
    prog = -SPADEK_SIGMA * k["zm_med"] if k.get("zm_med") else None
    if prog is not None and k["spada"] and k["od_szczytu"] < prog:
        if not rn:
            sp = "czesc"
        elif rn["stan"] == "spokoj":
            sp = "nie"
        else:
            wzg_s = k["od_szczytu"] / k["zm_med"]
            wzg_i = rn["od_szczytu"] / rn["zm_med"] if rn.get("zm_med") else None
            sp = "ok" if wzg_i is not None and wzg_s >= wzg_i else "czesc"
    zmn = "ok"
    if k.get("zm") and k.get("zm_med") and k["zm"] > ZM_ODSTAJE * k["zm_med"]:
        rynek_zmienny = bool(rn.get("zm") and rn.get("zm_med") and rn["zm"] > ZM_ODSTAJE * rn["zm_med"])
        zmn = "ok" if rynek_zmienny else "czesc"
    czesci = dict(dlugi=dl, spadek=sp, zmiennosc=zmn, prog_spadku=prog)
    return max((dl, sp, zmn), key=lambda x: _GORSZY[x]), czesci


def kwartaly(hist, n=8):
    """Ostatnie kwartały z dynamiką r/r przychodów, zysku operacyjnego (EBIT, hist.q[6]) i zysku netto
    (porównanie z kwartałem sprzed roku, s. 236)."""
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
            a, b = (prev[i] if prev and len(prev) > i else None), (r[i] if len(r) > i else None)
            if a is None or b is None:
                return None
            return b / a - 1 if a > 0 else (1.0 if b > a else -1.0)  # baza ≤ 0: tylko kierunek
        out.append(dict(kw=r[0], przychody=r[1], zysk=r[2], ebit=r[6] if len(r) > 6 else None,
                        przychody_rr=dyn(1), zysk_rr=dyn(2), ebit_rr=dyn(6)))
    return out


def _opis_cagr(na_akcje, zrodlo):
    """Opis wartości w skanerze: skąd CAGR (4 ostatnie kwartały jak w MyFund albo lata obrotowe) i czy na akcję."""
    if zrodlo.startswith("od_zysku:"):
        n = zrodlo.split(":")[1]
        z = f"krótszy okres: {n} lat od pierwszego roku z zyskiem — wcześniej strata"
    else:
        z = "ostatnie 4 kwartały vs 4 kwartały sprzed 5 lat" if zrodlo == "ttm" else "lata obrotowe (brak kwartałów sprzed 5 lat)"
    return z if na_akcje in (None, True) else z + "; brak historii liczby akcji — wzrost łączny"


# Etap 2 planu satelity (PLAN.md): twarde dane ruchu kursu dla list momentum — fakty z notowań i sprawozdań, bez AI.
# Progi nasze (książka ich nie podaje), do kalibracji w dzienniku. Nigdy nie zmienia werdyktu metody.
RUCH_WCZESNA = 0.60      # wczesna faza: kurs mniej niż +60 % od dołka z 52 tygodni
RUCH_PARABOLA = 2.00     # późna: ≥ +200 % od dołka z 52 tygodni
RUCH_NAD_SMA40 = 0.60    # późna: kurs ≥ 60 % nad średnią 40-tygodniową
RUCH_EMISJA = 0.02       # liczba akcji r/r > +2 % = kapitalizacja rośnie także nowymi akcjami (użytkownik: „wygasanie trendu”)


def akcje_rr(hist):
    """Roczna zmiana liczby akcji: hist.ltm[5] (teraz) vs hist.y[8] z końca roku obrotowego najbliższego dacie sprzed roku
    (6–18 miesięcy wcześniej — rok obrotowy często kończy się w innym miesiącu niż ostatni kwartał), przeliczona na 12 miesięcy."""
    from datetime import date
    ltm = (hist or {}).get("ltm")
    if not ltm or len(ltm) < 6 or not ltm[5] or not ltm[0]:
        return None
    d0 = date.fromisoformat(ltm[0][:10])
    best = None
    for r in (hist or {}).get("y") or []:
        if not r or not r[0] or len(r) < 9 or not r[8] or r[8] <= 0:
            continue
        dni = (d0 - date.fromisoformat(r[0][:10])).days
        if 180 <= dni <= 550 and (best is None or abs(dni - 365) < abs(best[0] - 365)):
            best = (dni, r)
    return (ltm[5] / best[1][8]) ** (365 / best[0]) - 1 if best and ltm[5] > 0 else None


def ruch(karta, k, kw):
    """Twarde dane ruchu: zwroty, przyspieszenie, SMA10 / SMA40, odległość od dołka i szczytu, zmienność, liczba akcji vs
    kapitalizacja, czy fundamenty dołączają (przychody r/r przyspieszają, EBIT 12 m rośnie, marża rośnie) i faza ruchu
    (wczesna / środkowa / późna) dla spółek, których kurs wzrósł w 6 miesięcy. `pozne` = [kod, wartość] sygnałów późnej fazy."""
    c = _seria(karta.get("ceny"))
    if not k or len(c) < 60:
        return None

    def zm(n):
        return c[-1] / c[-1 - n] - 1 if len(c) > n and c[-1 - n] > 0 else None

    def sma(n, przes=0):
        return sum(c[len(c) - n - przes:len(c) - przes]) / n
    s10, s10p, s40 = sma(10), sma(10, 4), sma(40)
    r3m, r6, r1 = zm(13), k.get("r6"), k.get("r1")
    przysp = None if r3m is None or r6 is None else (1 + r3m) ** 2 > 1 + r6
    od_dolka = c[-1] / min(c[-52:]) - 1
    nad10, nach10, nad40 = c[-1] / s10 - 1, s10 / s10p - 1, c[-1] / s40 - 1
    zm_x = k["zm"] / k["zm_med"] if k.get("zm") and k.get("zm_med") else None
    ak = akcje_rr(karta.get("hist"))
    kap = (1 + r1) * (1 + ak) - 1 if r1 is not None and ak is not None else None
    # fundamenty dołączają?
    q = sorted((r for r in (karta.get("hist") or {}).get("q") or [] if r and r[0]), key=lambda r: r[0])
    i = len(q) - 1
    rev_t, rev_p, e_t, e_p = _ttm(q, i, 1), _ttm(q, i - 4, 1), _ttm(q, i, 6), _ttm(q, i - 4, 6)
    rr = [x["przychody_rr"] for x in kw[-4:]]
    rev_przysp = None if len(rr) < 2 or any(v is None for v in rr) else rr[-1] > 0 and rr[-1] > sum(rr[:-1]) / len(rr[:-1])
    ebit_lep = None if e_t is None or e_p is None else e_t > e_p
    marza_t = e_t / rev_t if e_t is not None and rev_t and rev_t > 0 else None
    marza_p = e_p / rev_p if e_p is not None and rev_p and rev_p > 0 else None
    marza_lep = None if marza_t is None or marza_p is None else marza_t > marza_p
    zn = [x for x in (rev_przysp, ebit_lep, marza_lep) if x is not None]
    fund = "brak" if len(zn) < 2 else "ok" if sum(zn) >= 2 else "czesc" if sum(zn) == 1 else "nie"
    # faza ruchu
    pozne = []
    if od_dolka >= RUCH_PARABOLA:
        pozne.append(["od_dolka", od_dolka])
    if nad40 >= RUCH_NAD_SMA40:
        pozne.append(["nad_sma40", nad40])
    if zm_x is not None and zm_x >= ZM_ODSTAJE:
        pozne.append(["zmiennosc", zm_x])
    if ak is not None and ak > RUCH_EMISJA:
        pozne.append(["emisja", ak])
    if nad10 < 0 or nach10 < 0:
        pozne.append(["slabnie", nad10])
    wczesne = od_dolka < RUCH_WCZESNA and bool(przysp) and nad10 >= 0 and nach10 >= 0
    faza = None if r6 is None or r6 <= 0 else "pozna" if len(pozne) >= 2 else "wczesna" if not pozne and wczesne else "srodkowa"
    return dict(r1m=zm(4), r3m=r3m, r6=r6, r1=r1, przyspiesza=przysp, sma10=s10, nad_sma10=nad10, sma10_nach=nach10, nad_sma40=nad40,
                od_dolka=od_dolka, od_szczytu=k.get("od_szczytu"), zm_x=zm_x, akcje_rr=ak, kap_rr=kap,
                przych_rr=rr[-1] if rr else None, przych_przysp=rev_przysp, ebit_ttm=e_t, ebit_ttm_rok=e_p,
                ebit_zysk=None if e_t is None or e_p is None else e_t > 0 and e_p <= 0, ebit_lepszy=ebit_lep,
                marza=marza_t, marza_rok=marza_p, marza_lepsza=marza_lep, fundamenty=fund, pozne=pozne, faza=faza)


def _chk(klucz, nazwa, status, wartosc=None, opis=None):
    return dict(k=klucz, n=nazwa, s=status, v=wartosc, o=opis)


PROGNOZA_RAPORTU = "prognoza zysku z raportu AI (konsensus skorygowany o zapowiedzi zarządu)"


def domyslna_prognoza(m, lata, rynek):
    """Zysk netto na rok do przodu i długoterminowy wzrost zysku (użytkownik może je zmienić na karcie)."""
    zysk, zrodlo = None, None
    # bez prognozowanego C/Z z Yahoo (użytkownik, grudzień 2026: „pozbędziemy się tego słabego sposobu … wycena z promptu AI”): USA jak GPW —
    # zysk z ostatnich 4 kwartałów, dopóki prognoza z AI albo Twoja wartość go nie zastąpi; zysk_prog = prognoza z raportu AI (karta spoza listy)
    if m.get("zysk_prog") and m["zysk_prog"] > 0:
        zysk, zrodlo = m["zysk_prog"], PROGNOZA_RAPORTU
    elif m.get("ni_ttm"):
        zysk, zrodlo = m["ni_ttm"], "zysk netto z ostatnich 4 kwartałów (brak prognoz — wpisz prognozę z rekomendacji)"
    elif lata and lata[-1].get("zysk"):
        zysk, zrodlo = lata[-1]["zysk"], "zysk netto z ostatniego roku obrotowego"
    ebit = m.get("op_ttm") if m.get("op_ttm") is not None else (lata[-1].get("ebit") if lata else None)
    if zysk is not None and ebit and ebit > 0 and zysk > ebit and zrodlo != PROGNOZA_RAPORTU:
        # zysk netto wyższy niż zysk operacyjny = jednorazowe zyski poza podstawową działalnością
        zysk, zrodlo = ebit * (1 - PODATEK[rynek]), "zysk operacyjny po podatku (zysk netto zawiera jednorazowe pozycje)"
    wz, wz_zrodlo = None, None
    # wzrost: historia jak na GPW — bez prognozy 5-letniej z Finviz (grudzień 2026: Finviz blokuje, użytkownik wpisuje prognozę sam lub z promptu AI)
    kand = [x for x in (_na_akcje(lata, "przychody")[0], _na_akcje(lata, "ebit")[0]) if x is not None]
    if kand:
        wz, wz_zrodlo = min(kand), "niższy z historycznych wzrostów przychodów i EBIT (5 lat) — wpisz prognozę lub użyj promptu AI"
    if wz is not None:
        wz = max(0.0, min(WZROST_MAX, wz))
    return zysk, zrodlo, wz, wz_zrodlo


def ocena(karta, rynek, rynek_r1=None, indeksy=None, progi_j=None):
    """Pełna ocena spółki według metody. `rynek_r1` = mediana zmiany kursu 12 m spółek z tego rynku (tylko informacyjnie),
    `indeksy` = {nazwa: {d, c}} z momentum.indeksy — trend kursu porównujemy z indeksem spółki; `progi_j` = progi percentyli oceny jakości USA."""
    rynek = "GPW" if str(rynek).upper() == "GPW" else "USA"
    p = PROGI[rynek]
    m = karta.get("m") or {}
    lata = historia(karta.get("hist"))

    # 1. Skaner
    rev_c, rev_ps, rev_zr = skaner_cagr(karta.get("hist"), lata, "przychody")
    ebit_c, ebit_ps, ebit_zr = skaner_cagr(karta.get("hist"), lata, "ebit")
    lata_w = _z_biezacym_rokiem(lata, karta.get("hist"))
    wyp, wyp_odrz = _lata_wyplat(lata_w, rynek) if lata_w else (None, 0)
    akcje_zm = None
    if wyp_odrz and lata[-1].get("akcje"):
        przed = lata[-1 - min(len(lata) - 1, wyp + 1)].get("akcje")
        akcje_zm = lata[-1]["akcje"] / przed - 1 if przed else None
    mc = m.get("mcap")
    def prog(v, minimum):
        return None if v is None else v >= minimum
    skaner = [
        _chk("przychody", "Dynamika przychodów na akcję 5Y CAGR", prog(rev_c, p["przychody"]), rev_c,
             (_opis_cagr(rev_ps, rev_zr) if rev_c is not None else powod_braku(lata, "przychody"))
             + ("; " + PRZYCH_ZR[(karta.get("m") or {}).get("przych_zr")] if (karta.get("m") or {}).get("przych_zr") in PRZYCH_ZR else "")),
        _chk("ebit", "Dynamika EBIT na akcję 5Y CAGR", prog(ebit_c, p["ebit"]), ebit_c,
             (_opis_cagr(ebit_ps, ebit_zr) if ebit_c is not None else powod_braku(lata, "ebit"))
             + ("; EBIT wyliczony: " + EBIT_ZR[(karta.get("m") or {}).get("ebit_zr")] if (karta.get("m") or {}).get("ebit_zr") in EBIT_ZR else "")),
        _chk("kapitalizacja", "Kapitalizacja", prog(mc, p["kapitalizacja"]), mc),
        _chk("wyplaty", "Liczba lat z dywidendą" + (" lub skupem akcji" if rynek == "USA" else ""), prog(wyp, p["lata_wyplat"]), wyp,
             None if not wyp_odrz else "skup akcji nie liczy się, gdy liczba akcji mimo to rośnie (emisje dla pracowników, przejęcia za akcje)"
             + (f" — akcji przybyło {akcje_zm * 100:+.0f}%" if akcje_zm is not None else "")),
    ]
    for c in skaner:
        c["s"] = "brak" if c["s"] is None else ("ok" if c["s"] else "nie")

    # 2. Historia wyników
    ost = lata[-(LATA + 1):]
    rw, rn = _lata_wzrostu([r["przychody"] for r in ost])
    ew, en = _lata_wzrostu([r["ebit"] for r in ost])
    straty = sum(1 for r in ost if r.get("ebit") is not None and r["ebit"] <= 0)
    reg_ebit_opis = f"strata operacyjna w {straty} z {len(ost)} lat" if straty else None
    if straty:
        # strata dawniej, a potem zyski: regularność liczona od pierwszego roku z zyskiem po ostatniej stracie (użytkownik, grudzień 2026:
        # „ta strata blokuje dobre spółki … od 4 lat rośnie dobrze … liczenie od ostatniego dodatniego i rosnące jest spoko”); potrzeba ≥ 4 lat zysku
        i = max(j for j, r in enumerate(ost) if r.get("ebit") is not None and r["ebit"] <= 0)
        po = [r["ebit"] for r in ost[i + 1:]]
        if len(po) >= LATA_PO_STRACIE and all(v is not None for v in po):
            ew, en = _lata_wzrostu(po)
            straty = 0
            reg_ebit_opis = (f"strata operacyjna w {ost[i]['rok'][:4]} — liczone od pierwszego zysku po niej "
                             f"({ost[i + 1]['rok'][:4]}–{ost[-1]['rok'][:4]})")
        else:
            reg_ebit_opis += f"; po ostatniej stracie {len(po)} lat z zyskiem (od {LATA_PO_STRACIE} lat liczymy od pierwszego zysku)"

    def regularnosc(w, n, cg, minimum, straty_=0):
        if n < 3:
            return "brak"
        if straty_ or w < n - 2 or (cg is not None and cg < 0):
            return "nie"
        return "ok" if w >= min(REGULARNY, n - 1) and (cg is None or cg >= minimum) else "czesc"
    m0 = next((r["marza"] for r in ost if r.get("marza") is not None), None)
    m1 = ost[-1]["marza"] if ost and ost[-1].get("marza") is not None else None
    dzw = None if m0 is None or m1 is None or len(ost) < 3 else ("ok" if m1 > m0 + 0.005 else "czesc" if m1 >= m0 - 0.005 else "nie")
    ni = indeks_spolki(karta, rynek)
    k = kurs(karta.get("ceny"), (indeksy or {}).get(ni), ni)
    trend, czesci = trend_kursu(k)
    if k:
        k.update(czesci)
    historia_chk = [
        _chk("reg_przychody", "Regularny wzrost przychodów przez 5 lat", regularnosc(rw, rn, rev_c, p["przychody"]), [rw, rn]),
        _chk("reg_ebit", "Regularny wzrost zysku operacyjnego (EBIT)", regularnosc(ew, en, ebit_c, p["ebit"], straty), [ew, en],
             reg_ebit_opis),
        _chk("dzwignia", "Efekt dźwigni operacyjnej (rosnąca marża operacyjna)", dzw or "brak", [m0, m1]),
        _chk("trend", "Długoterminowy trend wzrostowy kursu", trend, k, _opis_trendu(k)),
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
    # wyniki = przychody i zysk operacyjny (EBIT): „zysk netto spadł, to sprzedaję” mógłby być błędem — odsetki, podatki
    # i jednorazowe pozycje; EBIT lepiej śledzi rozwój podstawowego biznesu (s. 259–260). Bez kwartalnego EBIT — zysk netto.
    zk = "ebit_rr" if sum(x["ebit_rr"] is not None for x in kw[-4:]) >= 3 else "zysk_rr"
    gorsze = [x for x in kw[-4:] if (x["przychody_rr"] is not None and x["przychody_rr"] < 0) or (x[zk] is not None and x[zk] < 0)]
    ocenione = [x for x in kw[-4:] if x["przychody_rr"] is not None or x[zk] is not None]
    wyprz = w.get("wyprzedza_lat")
    sprzedaz = [
        _chk("nie_dowozi", "Od 3–4 kwartałów wyniki gorsze niż rok wcześniej",
             "brak" if len(ocenione) < 3 else ("nie" if len(gorsze) >= 3 else "ok"), [len(gorsze), len(ocenione)],
             "przychody lub zysk operacyjny (EBIT)" if zk == "ebit_rr" else "przychody lub zysk netto (brak kwartalnego EBIT)"),
        _chk("przewartosciowanie", "Wycena wyprzedza wartość o kilka lat nawet w optymistycznym scenariuszu",
             "brak" if wyprz is None else ("nie" if wyprz >= LATA_WYPRZEDZENIA else "ok"), wyprz),
    ]

    spr = sprawozdania(karta, rynek)
    # Werdykt
    sk_ok = sum(c["s"] == "ok" for c in skaner)
    reg = [historia_chk[0]["s"], historia_chk[1]["s"]]
    jk = jakosc(karta, spr, rev_c, ebit_c, rynek, progi_j, beta(karta.get("ceny"), (indeksy or {}).get("S&P 500")) if rynek == "USA" else None)
    zwrot = oczekiwany_zwrot(karta, rev_c) if jk else None
    if jk:   # USA: przewartościowanie z oczekiwanego zwrotu zamiast reguły C/Z z książki
        er = (zwrot or {}).get("er")
        sprzedaz[1] = _chk("przewartosciowanie", "Oczekiwany zwrot niższy niż obligacje skarbowe USA (4 % rocznie)",
                           "brak" if er is None else ("nie" if er < ZWROT_SPRZEDAZ else "ok"), er)
    werdykt = werdykt_usa([c["s"] for c in skaner], jk["wynik"], jk["war"]) if jk else (
        "spelnia" if sk_ok == 4 and reg == ["ok", "ok"] and trend != "nie" else
        "obserwuj" if sk_ok >= 3 and "nie" not in reg and "brak" not in reg else "odrzuc")
    return dict(rynek=rynek, progi=p, werdykt=werdykt, skaner=skaner, skaner_ok=sk_ok, historia=historia_chk,
                wycena=w, sprzedaz=sprzedaz, sygnaly=sum(c["s"] == "nie" for c in sprzedaz),
                sprawozdania=spr, jakosc=jk, zwrot=zwrot, smith=smith(spr["lata"], rynek), szeroki=szeroki(karta, spr, rynek), lata=lata, kwartaly=kw, kurs=k, rynek_r1=rynek_r1,
                ruch=ruch(karta, k, kw))




# ----- ocena jakości USA, wersja 2 (użytkownik, grudzień 2026: „super dokładna ocena spółki jakościowa … wszystko, co się da policzyć”) -----
# Każdy wskaźnik → percentyl w uniwersum USA (rangi jak w „Quality Minus Junk”, Asness, Frazzini, Pedersen 2019), średnia w filarze,
# średnia filarów (równe wagi, jak w QMJ) i jeszcze raz percentyl = Jakość 0–100 (≥ 70 ≈ górne 30 %). Progi percentyli (`progi_jakosci`) liczy
# `przelicz` z wszystkich kart USA, osobno dla spółek finansowych, i zapisuje w data/jakosc_progi.json — silnik JS używa tych samych.
# Źródła: rentowność — Novy-Marx 2013 (zysk brutto ÷ aktywa), Ball, Gerakos, Linnainmaa, Nikolaev 2016 (gotówkowa rentowność operacyjna),
# Fama-French 2015/2017, QMJ; trwałość — Fama-French 2000 (rentowność wraca do średniej), Berkshire („consistent earning power”),
# Fundsmith (stale wysoki zwrot z kapitału); wzrost — QMJ (wzrost zysku i rentowności), Chan, Karceski, Lakonishok 2003 (tempo przychodów
# się nie powtarza); jakość zysków — Sloan 1996, Beneish 1999, Thomas i Zhang 2002; bezpieczeństwo — QMJ, Ohlson 1980, Altman 1968,
# Campbell, Hilscher, Szilagyi 2008, Frazzini i Pedersen 2014 (niska beta); alokacja — Pontiff-Woodgate 2008, McLean i in. 2009 (emisja akcji, 41 krajów), Cooper, Gulen, Schill 2008.
# Punkty mają tylko wskaźniki z wieloletnich badań powtórzonych poza próbą (Hou, Xue, Zhang 2020: rentowność przetrwała replikację).
# Te same miary stosują indeksy jakości (S&P 500 Quality: ROE, memoriał, dźwignia; MSCI Quality: ROE, dług ÷ kapitał, zmienność zysku)
# i książki inwestorów z wynikami (Buffett, T. Smith „Investing for Growth”, AKO „Quality Investing”, Dorsey / Morningstar — moat).
JAKOSC_FILARY = ("rentownosc", "trwalosc", "wzrost", "zyski", "bezpieczenstwo", "alokacja")
# (klucz, filar, kierunek): 1 = więcej lepiej, -1 = mniej lepiej, "s" = status ok / częściowo / nie, 0 = informacja bez punktów
JAKOSC_WSK = {
    # punktowane tylko wskaźniki z wieloletnich badań powtórzonych poza próbą; reszta (0) = informacja na karcie
    "zw": (("gpa", "rentownosc", 1), ("cfoa", "rentownosc", 1), ("roic", "rentownosc", 1), ("marza_op", "rentownosc", 1), ("marza_fcf", "rentownosc", 1),
           ("marza_brutto", "rentownosc", 1), ("lata_roic", "trwalosc", 1), ("stab_gm", "trwalosc", -1), ("stab_mop", "trwalosc", -1), ("regularnosc", "trwalosc", 1),
           ("ebit_ps", "wzrost", 1), ("fcf_ps", "wzrost", 1), ("roic_przyr", "wzrost", 1), ("wzrost5", "wzrost", 1),
           ("wzrost10", "wzrost", 0), ("reinwestycja", "wzrost", 0), ("rd", "wzrost", 0), ("odroczone", "wzrost", 0),
           ("accruals", "zyski", -1), ("cfo_ni", "zyski", 1), ("beneish", "zyski", -1), ("naleznosci", "zyski", -1), ("zapasy", "zyski", -1), ("sbc", "zyski", 0),
           ("dlug_ebitda", "bezpieczenstwo", -1), ("pokrycie", "bezpieczenstwo", 1), ("dlug_aktywa", "bezpieczenstwo", -1), ("ohlson", "bezpieczenstwo", -1),
           ("altman", "bezpieczenstwo", 1), ("zm_roa", "bezpieczenstwo", -1), ("beta", "bezpieczenstwo", -1), ("wnip", "bezpieczenstwo", 0),
           ("akcje", "alokacja", -1), ("przejecia", "alokacja", -1), ("wyplaty", "alokacja", "s"), ("capex_da", "alokacja", 0)),
    # banki, ubezpieczyciele, firmy płatnicze: marże, ROIC, dług i przepływy nic nie mówią — ROE / ROA, bufor kapitałowy, stabilność zysku
    "fin": (("roe", "rentownosc", 1), ("roa", "rentownosc", 1), ("lata_roe", "trwalosc", 1), ("stab_roe", "trwalosc", -1), ("regularnosc", "trwalosc", 1),
            ("eps_ps", "wzrost", 1), ("wzrost5", "wzrost", 1), ("wzrost10", "wzrost", 0),
            ("bufor", "bezpieczenstwo", 1), ("zm_roa", "bezpieczenstwo", -1), ("beta", "bezpieczenstwo", -1), ("spadki", "bezpieczenstwo", -1), ("akcje", "alokacja", -1)),
}
JAKOSC_MIN_FILAROW = {"zw": 4, "fin": 3}   # bez tylu filarów z danymi nie ma oceny
JAKOSC_KOSZT_KAPITALU = 0.08   # ROIC ponad koszt kapitału (Mauboussin, Morningstar: zyski ekonomiczne)
JAKOSC_ROE_FIN = 0.10
PLIK_PROGI_JAKOSCI = "jakosc_progi.json"
JAKOSC_SPELNIA = 80      # „jakościowa”: Jakość ≥ 80 (≈ górne 20 % USA; użytkownik, grudzień 2026) + przychody na akcję ≥ progu wzrostu (10 %); w skanerze próg do zmiany
JAKOSC_OBSERWUJ = 50
# warunki „jakościowej” poza wynikiem — zgodne z badaniami i kryteriami inwestorów z udokumentowanymi wynikami:
# zwrot ponad koszt kapitału (Novy-Marx 2013, Fama-French 2015; Buffett: „good returns on equity while employing little or no debt”),
# trwale — w ≥ 80 % lat (Berkshire: „demonstrated consistent earning power”; Smith, Fundsmith: „consistently high return on capital”;
# Fama-French 2000: wysoka rentowność wraca do średniej, więc liczy się jej trwałość), oraz zysk i przychody na akcję rosną
# (QMJ: wzrost rentowności) — bez progu tempa: przeszły szybki wzrost się nie powtarza (Chan, Karceski, Lakonishok 2003; Lakonishok, Shleifer, Vishny 1994)
JAKOSC_STALE = 0.8
JAKOSC_WARUNKI = ("roic", "stale", "wzrost")
# czerwone flagi (blokują „jakościową” bez względu na wynik)
FLAGA_EMISJA = 0.05      # akcji +5 % rocznie
FLAGA_OHLSON = 0.50
FLAGA_BENEISH = -1.78    # Beneish (1999): M > −1,78 = możliwa manipulacja zyskiem
FLAGA_BENEISH_CFO = 0.8  # … ale flaga tylko gdy zysk nie ma pokrycia w gotówce: CFO ÷ zysk < 0,8 albo akruały ≥ 5 % aktywów
FLAGA_BENEISH_AKR = 0.05
FLAGA_DLUG = 4.0         # dług netto ÷ EBITDA
STATUS_PKT = {"ok": 100.0, "czesc": 50.0, "nie": 0.0}


def _suma(w):
    t = 0.0
    for v in w:
        t += v
    return t


def _srednia(w):
    return _suma(w) / len(w)


def _odch(w):
    """Odchylenie standardowe populacji, liczone jak w silniku JS (zgodność bit w bit)."""
    s = _srednia(w)
    return math.sqrt(_suma([(v - s) ** 2 for v in w]) / len(w))


def _w(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def _dni(a, b):
    from datetime import date
    return (date.fromisoformat(a[:10]) - date.fromisoformat(b[:10])).days


# ----- wycena USA: oczekiwany zwrot (użytkownik, grudzień 2026: „wybierać spółki z jakością, ale nie przepłacać”) -----
# Bogle 1991, Grinold i Kroner 2002: roczny zwrot z akcji ≈ stopa wypłat (tu FCF) + wzrost + zmiana mnożnika; T. Smith (Fundsmith): stopa FCF + wzrost.
# Mnożnik wyższy niż zwykle dla spółki z czasem spada (kompresja) — dlatego P/FCF wraca do mediany spółki.
ZWROT_MIN = 0.10           # krótka lista: ≥ 10 %/rok — długoterminowy zwrot akcji USA (Siegel, „Stocks for the Long Run”); w skanerze do zmiany
ZWROT_WZROST_MAX = 0.30    # wzrost przychodów (całkowitych, 5 l) obcięty do 0–30 % (jak WZROST_MAX)…
ZWROT_WZROST_DLUGI = 0.04  # …i wygasa liniowo przez 10 lat do wzrostu nominalnego PKB USA ~4 % — średnio (g + 4 %) ÷ 2: tempo spółek wraca do średniej
                           # (Chan, Karceski, Lakonishok 2003; Mauboussin, „The Base Rate Book” 2016). Wzrost całkowity, nie na akcję: skup akcji jest już w stopie FCF.
ZWROT_MNOZNIK_MAX = 0.05   # zmiana mnożnika najwyżej ±5 % rocznie (nasze założenie)
ZWROT_HORYZONT = 10        # P/FCF wraca do mediany spółki w 10 lat (horyzont Bogle'a)
ZWROT_OPOZNIENIE = 60      # FCF roku obrotowego jest znany rynkowi ok. 60 dni po jego końcu
ZWROT_MIN_TYG = 52         # mediana z co najmniej roku notowań
ZWROT_SPRZEDAZ = 0.04      # sygnał sprzedaży USA: oczekiwany zwrot niższy niż rentowność 10-letnich obligacji USA (~4 %) — akcje obiecują mniej niż obligacje


def skala_akcji(mc, cena, akcje):
    """Mnożnik liczby akcji z raportu do dzisiejszego kursu (split po raporcie); ±20 % = ta sama skala (= metoda.js skalaAkcji)."""
    k = mc / cena / akcje
    return 1.0 if 0.8 < k < 1.25 else k


BETA_MIN_TYG = 104   # beta z co najmniej 2 lat tygodniowych zwrotów (do 5 lat notowań)


def beta(ceny, indeks):
    """Beta = kowariancja tygodniowych zwrotów spółki i S&P 500 ÷ wariancja indeksu (te same tygodnie). Niska beta = bezpieczeństwo:
    Frazzini i Pedersen 2014 („Betting Against Beta”, 20 rynków), Quality Minus Junk (Asness i in. 2019), „Buffett's Alpha” (2018)."""
    if not ceny or not indeks:
        return None
    ix = dict(zip(indeks.get("d") or [], indeks.get("c") or []))
    para = [(c, ix[d]) for d, c in zip(ceny.get("d") or [], ceny.get("c") or []) if d in ix and c and c > 0 and ix[d] and ix[d] > 0]
    rs = [b[0] / a[0] - 1 for a, b in zip(para, para[1:])]
    rm = [b[1] / a[1] - 1 for a, b in zip(para, para[1:])]
    if len(rs) < BETA_MIN_TYG:
        return None
    ms, mm = _srednia(rs), _srednia(rm)
    var = _suma([(y - mm) ** 2 for y in rm])
    return _suma([(x - ms) * (y - mm) for x, y in zip(rs, rm)]) / var if var > 0 else None


BETA_MIES_MIN = 24   # beta miesięczna (lista Momentum): co najmniej 2 lata zmian miesięcznych


def beta_mies(ceny, indeks, mies=60):
    """Beta z miesięcznych zmian kursu do S&P 500 z ostatnich 5 lat, jak w Finviz i w teście (research, etapy 190–192). Tylko lista Momentum (`bt` w wierszu),
    nie ocena jakości. Miesiąc = ostatnie zamknięcie tygodnia (data w pliku to poniedziałek, więc piątek = data + 4 dni)."""
    if not ceny or not indeks:
        return None
    ix = dict(zip(indeks.get("d") or [], indeks.get("c") or []))
    kon = {}
    for d, c in zip(ceny.get("d") or [], ceny.get("c") or []):
        if c and c > 0 and ix.get(d) and ix[d] > 0:
            kon[(dt.date.fromisoformat(d) + dt.timedelta(days=4)).isoformat()[:7]] = (c, ix[d])
    para = [kon[k] for k in sorted(kon)][-(mies + 1):]
    rs = [b[0] / a[0] - 1 for a, b in zip(para, para[1:])]
    rm = [b[1] / a[1] - 1 for a, b in zip(para, para[1:])]
    if len(rs) < BETA_MIES_MIN:
        return None
    ms, mm = _srednia(rs), _srednia(rm)
    var = _suma([(y - mm) ** 2 for y in rm])
    return _suma([(x - ms) * (y - mm) for x, y in zip(rs, rm)]) / var if var > 0 else None


MOM_MC = 1e10     # lista Momentum USA: kapitalizacja od 10 mld USD (= PRZ.DUZE_USA.mc)
MOM_TYG = 30      # linia regresji z tylu tygodni (= KAT.TYG)
MOM_INDEKS = {"USA": "S&P 500", "GPW": "WIG20"}   # beta listy Momentum
HL_TYG = 130      # tyle ostatnich tygodni maksimów i minimów w karcie (Ichimoku: 52 tyg. na wykresie + 52 + 26)


def kat_linii(ceny, tyg=MOM_TYG):
    """Kąt linii regresji (najmniejsze kwadraty, logarytm kursu) z ostatnich `tyg` tygodni: o ile procent linia rośnie na tydzień (0,02 = 2 %).
    Tylko lista Momentum (`kt` w wierszu; użytkownik, grudzień 2026, research etapy 204–210); ten sam wzór w docs/js/kat.js."""
    c = [x for x in (ceny or {}).get("c") or [] if x and x > 0][-tyg:]
    if len(c) < tyg:
        return None
    y = [math.log(x) for x in c]
    sy, sx = _srednia(y), (tyg - 1) / 2
    return math.exp(_suma([(i - sx) * (v - sy) for i, v in enumerate(y)]) / _suma([(i - sx) ** 2 for i in range(tyg)])) - 1


def oczekiwany_zwrot(karta, rev_c):
    """Oczekiwany roczny zwrot = stopa FCF (średni FCF na akcję z 3 lat ÷ kurs; spółki finansowe: zysk netto) + wzrost (przychody 5 l wygasające do PKB) + zmiana mnożnika
    (P/FCF → mediana spółki z notowań, w 10 lat). `rev_c` tylko sprawdza, że jest historia przychodów."""
    m = karta.get("m") or {}
    mc, cena = m.get("mcap"), m.get("price")
    # spółki finansowe: zysk netto zamiast FCF — przepływy banku, pożyczkodawcy i ubezpieczyciela mieszają kredyty, depozyty i rezerwy
    # (FCF pożyczkodawców bywa 2–5× zysku, banków ujemny), dlatego ich wycenia się z zysków (P/E), nie z P/FCF
    baza = "ni" if finansowa(karta) else "fcf"
    if not mc or mc <= 0 or not cena or cena <= 0:   # rev_c (wzrost 5 l) nie jest wymagany: wydzielone i nowe spółki mają 4–5 lat raportów
        return None
    L = [r for r in lata_jakosci(karta) if r[baza] is not None and r["akcje"] and r["akcje"] > 0]
    stale_akcje = len(L) < 2   # kilka klas akcji albo spółka zagraniczna (20-F): brak liczby akcji w raportach → dzisiejsza (kapitalizacja ÷ kurs) dla wszystkich lat
    if stale_akcje:
        L = [dict(r, akcje=mc / cena) for r in lata_jakosci(karta) if r[baza] is not None]
    if len(L) < 2:
        return None
    sk = 1 if stale_akcje else skala_akcji(mc, cena, L[-1]["akcje"])
    fps = [(r["rok"], r[baza] / (r["akcje"] * sk)) for r in L]

    def sr3(i):
        return _srednia([f for _, f in fps[max(0, i - 2): i + 1]])
    teraz = sr3(len(fps) - 1)
    if teraz <= 0:
        return None
    pf = cena / teraz
    ce = karta.get("ceny") or {}
    hist = []
    for d, c in zip(ce.get("d") or [], ce.get("c") or []):
        i = max((j for j, (rok, _) in enumerate(fps) if _dni(d, rok) >= ZWROT_OPOZNIENIE), default=None)
        if i is not None and c and c > 0 and sr3(i) > 0:
            hist.append(c / sr3(i))
    med = statistics.median(hist) if len(hist) >= ZWROT_MIN_TYG else None
    rv = [r["rev"] for r in lata_jakosci(karta)][-(LATA + 1):]
    if len(rv) < 4 or rv[0] <= 0 or rv[-1] <= 0:
        return None
    # niższy z CAGR 5 l i 3 l: 5 lat od 2020–2021 (dołek pandemii) zawyżało wzrost spółek turystycznych i surowcowych (BKNG 32 % vs 16 %)
    g5 = _w(min((rv[-1] / rv[0]) ** (1 / (len(rv) - 1)), (rv[-1] / rv[-4]) ** (1 / 3)) - 1, 0.0, ZWROT_WZROST_MAX)
    g = (g5 + ZWROT_WZROST_DLUGI) / 2
    zm = _w((med / pf) ** (1 / ZWROT_HORYZONT) - 1, -ZWROT_MNOZNIK_MAX, ZWROT_MNOZNIK_MAX) if med else 0.0
    return dict(fy=1 / pf, pf=pf, g5=g5, g=g, med=med, tyg=len(hist), zm=zm, er=1 / pf + g + zm, baza=baza, stale_akcje=stale_akcje)


def lata_jakosci(karta):
    """Lata obrotowe (do 12) z hist.y, hist.fin i długiem z kwartałów (±100 dni) — dane do oceny jakości."""
    hist = karta.get("hist") or {}
    fin = {r[0]: dict(zip(FIN_POLA, r[1:])) for r in hist.get("fin") or [] if r}
    q = sorted((r for r in hist.get("q") or [] if r and r[0] and len(r) > 5 and r[5] is not None), key=lambda r: r[0])
    out = []
    for r in sorted((r for r in hist.get("y") or [] if r and r[1] is not None), key=lambda r: r[0]):
        f = fin.get(r[0]) or {}
        d = dict(rok=r[0], rev=r[1], ni=_rok(r, 2), sbc=_rok(r, 4), ebit=_rok(r, 5), akcje=_rok(r, 8), przej=_rok(r, 10), gm=_rok(r, 11),
                 rd=_rok(r, 14), sga=_rok(r, 15), da=_rok(r, 16))
        for k in FIN_POLA:
            d[k] = f.get(k)
        d["fcf"] = d["ocf"] - d["capex"] if d["ocf"] is not None and d["capex"] is not None else _rok(r, 3)
        best = None
        for x in q:
            o = abs(_dni(x[0], r[0]))
            if o <= 100 and (best is None or o < best[0]):
                best = (o, x)
        d["dlug"] = best[1][5] if best else None
        # ROIC = NOPAT ÷ kapitał zainwestowany (aktywa − gotówka − zobowiązania krótkoterminowe); ujemny kapitał przy zysku = bardzo wysoki zwrot
        d["roic"] = None
        if d["ebit"] is not None and d["assets"] is not None and d["lc"] is not None:
            ic = d["assets"] - (d["cash"] or 0) - d["lc"]
            d["ic"] = ic
            d["roic"] = _w(d["ebit"] * (1 - PODATEK["USA"]) / ic, -1.0, 1.0) if ic > 0 else (1.0 if d["ebit"] > 0 else -1.0)
        else:
            d["ic"] = None
        d["roe"] = d["ni"] / d["eq"] if d["ni"] is not None and d["eq"] is not None and d["eq"] > 0 else None
        d["roa"] = d["ni"] / d["assets"] if d["ni"] is not None and d["assets"] else None
        out.append(d)
    return out


def _cagr_na_akcje(a, b, klucz, lata):
    if a[klucz] is None or b[klucz] is None:
        return None
    if a["akcje"] and b["akcje"] and a["akcje"] > 0 and b["akcje"] > 0:
        return cagr(a[klucz] / a["akcje"], b[klucz] / b["akcje"], lata)
    return cagr(a[klucz], b[klucz], lata)


def jakosc(karta, spr, rev_c, ebit_c, rynek="USA", progi=None, beta_=None):
    """Ocena jakości (tylko USA): surowe wskaźniki w 6 filarach + czerwone flagi; z progami percentyli — punkty, filary i Jakość 0–100."""
    if rynek != "USA":
        return None
    m = karta.get("m") or {}
    grupa = "fin" if finansowa(karta) else "zw"
    L = lata_jakosci(karta)
    c = {x["k"]: x for x in (spr or {}).get("kontrole", [])}
    v = {}
    x = L[-1] if L else None
    a = L[-6] if len(L) >= 6 else None
    L5, L10 = L[-5:], L[-10:]

    def sr(w, n):
        return _srednia(w) if len(w) >= n else None

    def odch(w):
        return _odch(w) if len(w) >= 5 else None

    # wzrost (wspólny dla obu modeli)
    v["wzrost5"] = rev_c
    v["beta"] = beta_
    if len(L) >= 8:
        s0 = L[-11] if len(L) >= 11 else L[0]
        v["wzrost10"] = _cagr_na_akcje(s0, x, "rev", len(L) - 1 - L.index(s0))
    else:
        v["wzrost10"] = None
    rv = [r["rev"] for r in L[-11:]]
    pary = list(zip(rv, rv[1:]))
    v["regularnosc"] = sum(1 for p, n in pary if n > p) / len(pary) if len(pary) >= 5 else None
    akc = (x["akcje"] / a["akcje"]) ** (1 / LATA) - 1 if a and a["akcje"] and x["akcje"] and a["akcje"] > 0 else None
    v["akcje"] = akc
    roa10 = [r["roa"] for r in L10 if r["roa"] is not None]
    v["zm_roa"] = odch(roa10)
    flagi = []
    if akc is not None and akc > FLAGA_EMISJA:
        flagi.append("emisja")

    if grupa == "fin":
        v["roe"] = sr([r["roe"] for r in L[-3:] if r["roe"] is not None], 2)
        v["roa"] = sr([r["roa"] for r in L[-3:] if r["roa"] is not None], 2)
        roe10 = [r["roe"] for r in L10 if r["roe"] is not None]
        v["lata_roe"] = sum(1 for z in roe10 if z > JAKOSC_ROE_FIN) / len(roe10) if len(roe10) >= 5 else None
        v["stab_roe"] = odch(roe10)
        v["eps_ps"] = _cagr_na_akcje(a, x, "ni", LATA) if a else None
        v["bufor"] = x["eq"] / x["assets"] if x and x["eq"] is not None and x["assets"] else None
        z = [r["ni"] for r in L10 if r["ni"] is not None]
        pz = list(zip(z, z[1:]))
        v["spadki"] = sum(1 for p, n in pz if n <= 0 or (p > 0 and n < p * (1 - SPADEK_ZYSKU))) / len(pz) if len(pz) >= 4 else None
        if x and x["ni"] is not None and x["ni"] <= 0:
            flagi.append("strata")
        if v["bufor"] is not None and v["bufor"] < BUFOR_KAPITALU[1]:
            flagi.append("bufor")
    else:
        # A. rentowność
        v["gpa"] = x["rev"] * x["gm"] / x["assets"] if x and x["gm"] is not None and x["assets"] and x["assets"] > 0 else None
        v["cfoa"] = sr([r["ocf"] / r["assets"] for r in L[-3:] if r["ocf"] is not None and r["assets"] and r["assets"] > 0], 2)
        v["roic"] = sr([r["roic"] for r in L[-3:] if r["roic"] is not None], 2)
        w = [(r["ebit"], r["rev"]) for r in L5 if r["ebit"] is not None and r["rev"] > 0]
        v["marza_op"] = _suma([e for e, _ in w]) / _suma([p for _, p in w]) if len(w) >= 3 else None
        w = [(r["fcf"], r["rev"]) for r in L5 if r["fcf"] is not None and r["rev"] > 0]
        v["marza_fcf"] = _suma([e for e, _ in w]) / _suma([p for _, p in w]) if len(w) >= 3 else None
        # marża brutto (5 lat, ważona przychodami) — siła cenowa: Smith („Investing for Growth”), AKO „Quality Investing”
        w = [(r["gm"] * r["rev"], r["rev"]) for r in L5 if r["gm"] is not None and r["rev"] > 0]
        v["marza_brutto"] = _suma([e for e, _ in w]) / _suma([p for _, p in w]) if len(w) >= 3 else None
        # B. trwałość przewagi
        r10 = [r["roic"] for r in L10 if r["roic"] is not None]
        v["lata_roic"] = sum(1 for z in r10 if z > JAKOSC_KOSZT_KAPITALU) / len(r10) if len(r10) >= 5 else None
        v["stab_gm"] = odch([r["gm"] for r in L10 if r["gm"] is not None])
        v["stab_mop"] = odch([r["ebit"] / r["rev"] for r in L10 if r["ebit"] is not None and r["rev"] > 0])
        v["roic_przyr"] = None
        if a and a["ic"] is not None and x["ic"] is not None:
            dn, di = (x["ebit"] - a["ebit"]) * (1 - PODATEK["USA"]), x["ic"] - a["ic"]
            v["roic_przyr"] = _w(dn / di, -1.0, 1.0) if di > 0 else (1.0 if dn > 0 else -1.0)
        # C. wzrost
        v["ebit_ps"] = ebit_c
        v["fcf_ps"] = _cagr_na_akcje(a, x, "fcf", LATA) if a else None
        w = [(r["przej"], r["rev"]) for r in L5 if r["przej"] is not None and r["rev"] > 0]
        v["przejecia"] = _suma([p for p, _ in w]) / _suma([q for _, q in w]) if len(w) >= 3 else None
        w = [r for r in L5 if r["ebit"] is not None and r["capex"] is not None and r["da"] is not None]
        v["reinwestycja"] = None
        if len(w) >= 3 and v["roic"] is not None:
            nop = _suma([r["ebit"] for r in w]) * (1 - PODATEK["USA"])
            if nop > 0:
                ri = (_suma([r["capex"] for r in w]) - _suma([r["da"] for r in w]) + _suma([r["przej"] or 0 for r in w])) / nop
                v["reinwestycja"] = _w(ri, 0.0, 1.0) * v["roic"]
        v["rd"] = x["rd"] / x["rev"] if x and x["rd"] is not None and x["rev"] > 0 else None
        a3 = L[-4] if len(L) >= 4 else None
        v["odroczone"] = cagr(a3["odr"], x["odr"], 3) if a3 else None
        # D. jakość zysków
        v["accruals"] = sr([(r["ni"] - r["ocf"]) / r["assets"] for r in L[-3:] if r["ni"] is not None and r["ocf"] is not None and r["assets"] and r["assets"] > 0], 2)
        w = [(r["ocf"], r["ni"]) for r in L5 if r["ocf"] is not None and r["ni"] is not None]
        sn = _suma([n for _, n in w])
        v["cfo_ni"] = _w(_suma([o for o, _ in w]) / sn, -1.0, 3.0) if len(w) >= 3 and sn > 0 else None
        v["beneish"] = beneish(L[-2], x) if len(L) >= 2 else None
        v["sbc"] = x["sbc"] / x["rev"] if x and x["sbc"] is not None and x["rev"] > 0 else None
        v["naleznosci"] = (c.get("naleznosci") or {}).get("v")
        v["zapasy"] = None
        if a3 and a3["zapasy"] and x["zapasy"] and a3["zapasy"] > 0 and x["zapasy"] > 0 and a3["rev"] > 0 and x["rev"] > 0:
            v["zapasy"] = (x["zapasy"] / a3["zapasy"]) ** (1 / 3) - (x["rev"] / a3["rev"]) ** (1 / 3)
        # E. bezpieczeństwo
        v["dlug_ebitda"] = None
        q = sorted((r for r in (karta.get("hist") or {}).get("q") or [] if r and r[0]), key=lambda r: r[0])
        if q and len(q[-1]) > 5 and q[-1][4] is not None and q[-1][5] is not None:
            dn = q[-1][5] - q[-1][4]
            et = _ttm(q, len(q) - 1, 6) if len(q[-1]) > 6 else None
            if et is None and x and x["ebit"] is not None:
                et = x["ebit"]
            if et is not None:
                ebitda = et + ((x or {}).get("da") or 0)
                if dn <= 0:
                    v["dlug_ebitda"] = max(dn / ebitda, -5.0) if ebitda > 0 else 0.0
                else:
                    v["dlug_ebitda"] = min(dn / ebitda, 10.0) if ebitda > 0 else 10.0
        v["pokrycie"] = m.get("interest_coverage")
        v["dlug_aktywa"] = m.get("debt_assets")
        v["ohlson"] = (c.get("ohlson") or {}).get("v")
        v["altman"] = None
        if x and x["assets"] and x["assets"] > 0 and x["zob"] and x["zob"] > 0 and None not in (x["aobr"], x["lc"], x["re"], x["ebit"]) and m.get("mcap"):
            ta = x["assets"]
            v["altman"] = _w(1.2 * (x["aobr"] - x["lc"]) / ta + 1.4 * x["re"] / ta + 3.3 * x["ebit"] / ta + 0.6 * m["mcap"] / x["zob"] + x["rev"] / ta, -10.0, 20.0)
        v["wnip"] = ((x["goodwill"] or 0) + (x["wnip"] or 0)) / x["assets"] if x and (x["goodwill"] is not None or x["wnip"] is not None) and x["assets"] else None
        # F. alokacja kapitału
        v["wyplaty"] = (c.get("wyplaty_fcf") or {}).get("s") if (c.get("wyplaty_fcf") or {}).get("s") in STATUS_PKT else None
        w = [r for r in L5 if r["capex"] is not None and r["da"] is not None]
        sd = _suma([r["da"] for r in w])
        v["capex_da"] = _suma([r["capex"] for r in w]) / sd if len(w) >= 3 and sd > 0 else None
        # czerwone flagi
        f5 = [r["fcf"] for r in L5 if r["fcf"] is not None]
        if len(f5) >= 3 and sum(1 for z in f5 if z < 0) >= 3:
            flagi.append("fcf_ujemny")
        if x and x["ebit"] is not None and x["ebit"] <= 0:
            flagi.append("strata_op")
        # Ohlson ostro karze zobowiązania większe od aktywów — u spółek z wysoką marżą FCF to zwykle skutek skupu akcji (FICO, AZO), nie ryzyko upadłości
        if v["ohlson"] is not None and v["ohlson"] >= FLAGA_OHLSON and (v["marza_fcf"] is None or v["marza_fcf"] < MARZA_NETTO_FCF[1]):
            flagi.append("ohlson")
        # M-score mocno nagradza wzrost sprzedaży (SGI) — szybko rosnące spółki z zyskiem w gotówce (NVDA, LRCX) to nie manipulacja
        papierowy = (v["cfo_ni"] is not None and v["cfo_ni"] < FLAGA_BENEISH_CFO) or (v["accruals"] is not None and v["accruals"] >= FLAGA_BENEISH_AKR)
        if v["beneish"] is not None and v["beneish"] > FLAGA_BENEISH and papierowy:
            flagi.append("beneish")
        if v["dlug_ebitda"] is not None and v["dlug_ebitda"] > FLAGA_DLUG:
            flagi.append("dlug")
    wsk = [dict(k=k, f=f, v=v.get(k), p=None) for k, f, _ in JAKOSC_WSK[grupa]]
    return ocen_jakosc(dict(grupa=grupa, wsk=wsk, flagi=flagi), progi)


def beneish(p, x):
    """M-score Beneisha (1999, 8 zmiennych) z roku `x` i poprzedniego `p`; brak zysku brutto, SG&A lub amortyzacji = indeks 1 (neutralny)."""
    pola = ("rev", "nal", "assets", "aobr", "ppe", "zob")
    if any(p[k] is None or x[k] is None for k in pola) or x["ni"] is None or x["ocf"] is None:
        return None
    if p["rev"] <= 0 or x["rev"] <= 0 or p["nal"] <= 0 or p["assets"] <= 0 or x["assets"] <= 0:
        return None
    dsri = (x["nal"] / x["rev"]) / (p["nal"] / p["rev"])
    gmi = p["gm"] / x["gm"] if p["gm"] and x["gm"] and p["gm"] > 0 and x["gm"] > 0 else 1.0
    q0, q1 = 1 - (p["aobr"] + p["ppe"]) / p["assets"], 1 - (x["aobr"] + x["ppe"]) / x["assets"]
    aqi = q1 / q0 if q0 > 0 else 1.0
    sgi = x["rev"] / p["rev"]
    depi = 1.0
    if p["da"] and x["da"] and p["da"] > 0 and x["da"] > 0 and p["ppe"] + p["da"] > 0 and x["ppe"] + x["da"] > 0:
        depi = (p["da"] / (p["da"] + p["ppe"])) / (x["da"] / (x["da"] + x["ppe"]))
    sgai = (x["sga"] / x["rev"]) / (p["sga"] / p["rev"]) if p["sga"] and x["sga"] and p["sga"] > 0 and x["sga"] > 0 else 1.0
    lvgi = (x["zob"] / x["assets"]) / (p["zob"] / p["assets"]) if p["zob"] > 0 else 1.0
    tata = (x["ni"] - x["ocf"]) / x["assets"]
    mm = -4.84 + 0.920 * dsri + 0.528 * gmi + 0.404 * aqi + 0.892 * sgi + 0.115 * depi - 0.172 * sgai + 4.679 * tata - 0.327 * lvgi
    return _w(mm, -10.0, 10.0)


def percentyl(v, b):
    """Percentyl 0–100 wartości `v` wśród progów `b` (21 progów co 5 %): interpolacja liniowa, przy równych progach — środek przedziału."""
    lo = sum(1 for z in b if z < v)
    hi = sum(1 for z in b if z <= v)
    if hi > lo:
        return 5.0 * (lo + hi - 1) / 2
    if lo == 0:
        return 0.0
    if lo == len(b):
        return 100.0
    return 5.0 * (lo - 1) + 5.0 * (v - b[lo - 1]) / (b[lo] - b[lo - 1])


def ocen_jakosc(jk, progi):
    """Punkty wskaźników (percentyl w kierunku „lepiej”), filary (średnia, ≥ 2 wskaźniki), kompozyt (średnia filarów) i Jakość (percentyl kompozytu)."""
    g = jk["grupa"]
    pr = (progi or {}).get(g) or {}
    kier = {k: d for k, _, d in JAKOSC_WSK[g]}
    wsk = []
    for w in jk["wsk"]:
        d, p = kier[w["k"]], None
        if w["v"] is not None:
            if d == "s":
                p = STATUS_PKT.get(w["v"])
            elif d in (1, -1) and w["k"] in pr:
                p = percentyl(w["v"], pr[w["k"]])
                p = p if d == 1 else 100.0 - p
        wsk.append(dict(k=w["k"], f=w["f"], v=w["v"], p=p))
    filary = {}
    for f in JAKOSC_FILARY:
        n = sum(1 for k, f2, d in JAKOSC_WSK[g] if f2 == f and d != 0)
        pk = [w["p"] for w in wsk if w["f"] == f and w["p"] is not None]
        filary[f] = _srednia(pk) if n and len(pk) >= min(2, n) else None
    fs = [s for s in filary.values() if s is not None]
    komp = _srednia(fs) if len(fs) >= JAKOSC_MIN_FILAROW[g] else None
    wynik = percentyl(komp, pr["_kompozyt"]) if komp is not None and "_kompozyt" in pr else None
    return dict(grupa=g, wsk=wsk, filary=filary, kompozyt=komp, wynik=wynik, flagi=jk["flagi"],
                war=warunki_jakosci(g, wsk))


def warunki_jakosci(g, wsk):
    """Warunki „jakościowej” poza wynikiem: roic — zwrot ponad koszt kapitału (ROIC 3 l ≥ 8 %, finanse ROE ≥ 10 %); stale — tak w ≥ 80 % lat (do 10);
    wzrost — przychody i zysk operacyjny na akcję rosną (5 l, > 0). Brak danych nie blokuje."""
    v = {w["k"]: w["v"] for w in wsk}
    fin = g == "fin"
    zw, lata, zysk = v.get("roe" if fin else "roic"), v.get("lata_roe" if fin else "lata_roic"), v.get("eps_ps" if fin else "ebit_ps")
    tempo = [x for x in (v.get("wzrost5"), zysk) if x is not None]
    return dict(roic="brak" if zw is None else "ok" if zw >= (JAKOSC_ROE_FIN if fin else JAKOSC_KOSZT_KAPITALU) else "nie",
                stale="brak" if lata is None else "ok" if lata >= JAKOSC_STALE else "nie",
                wzrost="brak" if not tempo else "ok" if min(tempo) > 0 else "nie")


def _kwantyle(w):
    s = sorted(w)
    n = len(s)
    out = []
    for i in range(21):
        pos = i * (n - 1) / 20
        lo = int(pos)
        hi = min(lo + 1, n - 1)
        out.append(round(s[lo] + (s[hi] - s[lo]) * (pos - lo), 6))
    return out


def progi_jakosci(lista_jk):
    """Progi percentyli (co 5 %) każdego wskaźnika i kompozytu, osobno dla spółek finansowych; wskaźnik z < 20 spółkami — bez progów."""
    out = {}
    for g in JAKOSC_WSK:
        grupa = [jk for jk in lista_jk if jk and jk["grupa"] == g]
        pr = {}
        for k, _, d in JAKOSC_WSK[g]:
            if d in (1, -1):
                w = [x["v"] for jk in grupa for x in jk["wsk"] if x["k"] == k and x["v"] is not None]
                if len(w) >= 20:
                    pr[k] = _kwantyle(w)
        komp = [o["kompozyt"] for o in (ocen_jakosc(jk, {g: pr}) for jk in grupa) if o["kompozyt"] is not None]
        if len(komp) >= 20:
            pr["_kompozyt"] = _kwantyle(komp)
        out[g] = pr
    return out


def rentownosc_i_inwestycje(karta):
    """(EBIT ÷ kapitał własny, wzrost aktywów r/r) z ostatniego roku obrotowego — znacznik „rentowna, mało inwestuje” (Fama i French: OP i INV,
    etap 193 w research; nasze przybliżenie: EBIT bez odjęcia odsetek). None: spółka finansowa, kapitał ≤ 0 albo brak dwóch kolejnych lat."""
    if finansowa(karta):
        return None
    L = lata_jakosci(karta)
    if len(L) < 2:
        return None
    a, b = L[-2], L[-1]
    if b["ebit"] is None or not b["eq"] or b["eq"] <= 0 or not a["assets"] or b["assets"] is None or not 300 <= _dni(b["rok"], a["rok"]) <= 430:
        return None
    return b["ebit"] / b["eq"], b["assets"] / a["assets"] - 1


def oznacz_rentowne(karty):
    """USA: karta["ri"] = [rentowność, wzrost aktywów] dla spółek z górnej ćwiartki rentowności i dolnej ćwiartki wzrostu aktywów
    wśród wszystkich spółek z danymi. Tylko informacja — nie wchodzi do werdyktu, punktów ani kolejności."""
    w = []
    for k in karty:
        k.pop("ri", None)
        v = rentownosc_i_inwestycje(k)
        if v:
            w.append((k, v))
    if len(w) < 20:
        return 0
    prog_op = statistics.quantiles([v[0] for _, v in w], n=4)[2]
    prog_inw = statistics.quantiles([v[1] for _, v in w], n=4)[0]
    oznaczone = [(k, v) for k, v in w if v[0] >= prog_op and v[1] <= prog_inw]
    for k, v in oznaczone:
        k["ri"] = [round(v[0], 4), round(v[1], 4)]
    return len(oznaczone)


def typ_usa(sk):
    """Etykieta jakościowej (informacja): „wzrostowa” = przychody na akcję ≥ progu (10 %), inaczej „stabilna”."""
    return "wzrostowa" if sk[0] == "ok" else "stabilna"


def werdykt_usa(sk, jp, war=None, prog=JAKOSC_SPELNIA):
    """Werdykt USA: „jakościowa” (spelnia) = Jakość ≥ progu (80) + warunki jk["war"] (roic, stale, wzrost) + kapitalizacja; „obserwuj” = Jakość ≥ 50.
    Bez kursu i wypłat. sk = statusy skanera [przychody, ebit, kapitalizacja, wypłaty]; war = słownik albo lista jw z wiersza.
    Czerwone flagi nie odcinają: są pytaniem do AI — potwierdzona przez AI wyklucza z krótkiej listy w przeglądarce."""
    if jp is None or sk[2] != "ok":
        return "odrzuc"
    ws = list((war or {}).values()) if isinstance(war, dict) else list(war or [])
    if jp >= prog and "nie" not in ws:
        return "spelnia"
    return "obserwuj" if jp >= JAKOSC_OBSERWUJ else "odrzuc"


def _stawka_smith(rok, rynek):
    if rynek == "GPW":
        return PODATEK["GPW"]
    return 0.35 if int(str(rok)[:4]) <= 2017 else 0.21


SZEROKI = dict(kapitalizacja=5e9, dlug_aktywa=0.50, ocf_dlug=0.40, pokrycie=2.0, plynnosc=1.0, ohlson=0.10, przychody=0.08, eps=0.08)


def szeroki(karta, spr, rynek="USA"):
    """Skaner „rynek szeroki” USA (użytkownik, grudzień 2026: skaner wzrostowy autora z filmu zamiast skanera z książki, który był pod GPW):
    twarde, policzalne warunki — kapitalizacja ≥ 5 mld USD, dług ÷ aktywa ≤ 50 %, OCF ÷ dług ≥ 0,1 na kwartał (u nas ≥ 0,4 z 12 miesięcy), pokrycie odsetek > 2, płynność bieżąca > 1, Ohlson < 10 %,
    mediana rocznego wzrostu przychodów (5 l) ≥ 8 % i mediana wzrostu EPS (5 l) ≥ 8 %. Prognozy analityków (EPS 2 l ≥ 7 %, przychody 2 l ≥ 5 %,
    EPS 5 l ≥ 7 %) pochodzą z AI i są sprawdzane w przeglądarce. Tylko USA; spółki finansowe: „nd” przy długu, płynności i odsetkach.
    s = False przy jakimkolwiek „nie”, True gdy wszystkie ok / nd, inaczej None (brak danych)."""
    if rynek != "USA":
        return dict(s=None, kontrole=[])
    m = karta.get("m") or {}
    fin_nd = finansowa(karta)
    lata = (spr or {}).get("lata") or []
    pl = next((r["plynnosc"] for r in reversed(lata) if r.get("plynnosc") is not None), None)
    oh = next((c for c in (spr or {}).get("kontrole", []) if c["k"] == "ohlson"), None)
    rl = [x for x in (m.get("rev_lata") or []) if x is not None]
    eps_ok = (m.get("eps_growth_observations") or 0) >= 4

    def st(v, ok, nd=False):
        return "nd" if nd else "brak" if v is None else "ok" if ok(v) else "nie"
    mr = statistics.median(rl) if len(rl) >= 4 else None
    me = m.get("eps_growth_median5") if eps_ok else None
    k = [
        _chk("kapitalizacja", "Kapitalizacja ≥ 5 mld USD", st(m.get("mcap"), lambda v: v >= SZEROKI["kapitalizacja"]), m.get("mcap")),
        _chk("dlug_aktywa", "Dług ÷ aktywa ≤ 50 %", st(m.get("debt_assets"), lambda v: v <= SZEROKI["dlug_aktywa"], fin_nd), m.get("debt_assets")),
        _chk("ocf_dlug", "Przepływy operacyjne (CFO) ÷ dług ≥ 0,1 na kwartał (≥ 0,4 z 12 miesięcy)", st(m.get("ocf_dlug"), lambda v: v >= SZEROKI["ocf_dlug"], fin_nd), m.get("ocf_dlug"),
             "autor liczy kwartalny CFO ÷ dług ≥ 0,1; my: OCF z 12 miesięcy ÷ dług ≥ 0,4 (średnio 0,1 na kwartał)"),
        _chk("pokrycie", "Pokrycie odsetek (zysk operacyjny ÷ odsetki) > 2", st(m.get("interest_coverage"), lambda v: v > SZEROKI["pokrycie"], fin_nd), m.get("interest_coverage")),
        _chk("plynnosc", "Płynność bieżąca > 1", st(pl, lambda v: v > SZEROKI["plynnosc"], fin_nd), pl),
        _chk("ohlson", "Prawdopodobieństwo bankructwa (Ohlson) < 10 %",
             "nd" if oh and oh["s"] == "nd" else st(oh["v"] if oh else None, lambda v: v < SZEROKI["ohlson"]), oh["v"] if oh else None),
        _chk("przychody", "Przychody: mediana rocznego wzrostu z 5 lat ≥ 8 %", st(mr, lambda v: v >= SZEROKI["przychody"]), mr),
        _chk("eps", "EPS: mediana rocznego wzrostu z 5 lat ≥ 8 %", st(me, lambda v: v >= SZEROKI["eps"]), me),
    ]
    sts = [c["s"] for c in k]
    return dict(s=False if "nie" in sts else True if all(x in ("ok", "nd") for x in sts) else None, kontrole=k)


def smith(lata, rynek):
    """Pełna metoda Terry'ego Smitha — grupa „S123” z badań użytkownika (etapy 141c i 145), bez dodatków z książki. Trzy warunki naraz:
    (1) ROCE ≥ 25 % w każdym z 5 ostatnich lat obrotowych (EBIT ÷ (aktywa − zobowiązania krótkoterminowe) na koniec roku),
    (2) przychody wyższe r/r we wszystkich 5 porównaniach (6 lat obrotowych),
    (3) suma OCF z 5 lat ≥ suma zysku operacyjnego po podatku z 5 lat (stawka USA 35 % do FY2017, 21 % od FY2018; tylko USA — GPW bez oznaczenia).
    Brak któregokolwiek z potrzebnych lat = warunek niezdefiniowany (None), nie „fałsz”. Wynik: s = True / False / None (False, gdy któryś warunek jest fałszywy).
    Własne badanie, NIE reguła z książki; nie zmienia werdyktu."""
    if rynek == "GPW":  # wytyczne USA; GPW = czysta teoria z książki (user, Dec 2026) → bez oznaczenia
        return dict(s=None, roce=None, przychody=None, ocf=None, ocf_suma=None, ebit_po_podatku=None)
    ost5, ost6 = (lata or [])[-5:], (lata or [])[-6:]
    r = [x.get("roce") for x in ost5]
    c1 = None if len(r) < 5 or any(v is None for v in r) else all(v >= ROCE_MIN for v in r)
    rv = [x.get("przychody") for x in ost6]
    c2 = None if len(rv) < 6 or any(v is None for v in rv) else all(b > a for a, b in zip(rv, rv[1:]))
    c3, sum_ocf, sum_ebit = None, None, None
    if len(ost5) == 5 and all(x.get("cfo") is not None and x.get("ebit") is not None for x in ost5):
        sum_ocf = sum(x["cfo"] for x in ost5)
        sum_ebit = sum(x["ebit"] * (1 - _stawka_smith(x["rok"], rynek)) for x in ost5)
        c3 = sum_ocf >= sum_ebit
    c = [c1, c2, c3]
    sm = False if any(v is False for v in c) else True if all(v is True for v in c) else None
    return dict(s=sm, roce=c1, przychody=c2, ocf=c3, ocf_suma=sum_ocf, ebit_po_podatku=sum_ebit)


def krotka(wiersz):
    """Warunki krótkiej listy dla wiersza listy (wd, h, fz, sz, sp): {klucz: bool}. „brak” i „nd” nie odsiewają;
    CFO (zysk w gotówce, CFO rośnie) to flagi do sprawdzenia przez AI, wycena odsiewa tylko przewartościowanie (użytkownik, grudzień 2026)."""
    h, fz, sz = wiersz.get("h") or [], wiersz.get("fz") or [], wiersz.get("sz")
    fz = list(fz) + [None] * 6
    sygn = not wiersz.get("sp")
    if isinstance(wiersz.get("jk"), list):   # USA: dług i bezpieczeństwo są już w ocenie jakości
        oz = wiersz.get("oz")   # wycena USA: oczekiwany zwrot ≥ 10 %/rok zamiast reguły C/Z z książki; bez wyceny (ujemny FCF, < 4 lat raportów) nie wchodzi
        return dict(spelnia=wiersz.get("wd") == "spelnia", dowozi=sz[0] != "nie" if sz else sygn, zwrot=oz is not None and oz >= ZWROT_MIN)
    return dict(spelnia=wiersz.get("wd") == "spelnia", dzwignia=len(h) > 2 and h[2] == "ok",
                dlug=fz[3] != "nie", plynnosc=fz[4] != "nie",
                dowozi=sz[0] != "nie" if sz else sygn, bez_przewart=sz[1] != "nie" if sz and len(sz) > 1 else sygn)


def wiersz_listy(karta, o, rynek):
    """Wiersz tabeli skanera (lista.json / gpw.json)."""
    m = karta.get("m") or {}
    sk = {c["k"]: c["v"] for c in o["skaner"]}
    w = o["wycena"]
    lata = o["lata"][-6:]
    r = dict(t=karta.get("t"), n=karta.get("n"), s=karta.get("sector"), i=karta.get("industry"), ind=karta.get("ind"),
                mc=m.get("mcap"), cena=m.get("price"), wd=o["werdykt"],
                sk=[c["s"] for c in o["skaner"]], h=[c["s"] for c in o["historia"]],
                rev=sk.get("przychody"), ebit=sk.get("ebit"), wyp=sk.get("wyplaty"),
                cz=w.get("cz"), wz=w.get("wzrost"), et=w.get("etykieta"), sp=o["sygnaly"], sz=[c["s"] for c in o["sprzedaz"]],
                r1=(o["kurs"] or {}).get("r1"), r6=(o["kurs"] or {}).get("r6"), m3=(o.get("ruch") or {}).get("r3m"), fr=(o.get("ruch") or {}).get("faza"), fd=(o.get("ruch") or {}).get("fundamenty"), fz=[c["s"] for c in (o.get("sprawozdania") or {}).get("kontrole", [])],
                wr=[r["przychody"] for r in lata], we=[r["ebit"] for r in lata],
                sm=None if o["smith"]["s"] is None else int(o["smith"]["s"]), rc=None if o["smith"]["roce"] is None else int(o["smith"]["roce"]),
                sw=[c["s"] for c in (o.get("szeroki") or {}).get("kontrole", [])] or None,
                sws=None if (o.get("szeroki") or {}).get("s") is None else int(o["szeroki"]["s"]),
                kw=ostatni_kwartal(karta), rd=(m.get("raport") or [None, None])[0], rs=(m.get("raport") or [None, None])[1])
    if o.get("jakosc"):   # USA: filary jakości (kolejność JAKOSC_FILARY), Jakość 0–100, czerwone flagi
        j = o["jakosc"]
        r.update(jk=[j["filary"][f] for f in JAKOSC_FILARY], jp=j["wynik"], jf=j["flagi"], jw=[j["war"][k] for k in JAKOSC_WARUNKI], oz=(o.get("zwrot") or {}).get("er"))
    if karta.get("ri"):
        r["ri"] = karta["ri"]
    return r


def ostatni_kwartal(karta):
    """Koniec ostatniego kwartału w danych — po nowym raporcie kwartalnym (konferencji zarządu) analiza miękka wygasa."""
    jutro = (dt.date.today() + dt.timedelta(days=1)).isoformat()
    q = [r[0] for r in ((karta.get("hist") or {}).get("q") or []) if r and r[0] and r[0] < jutro]   # data z przyszłości = błąd źródła
    return max(q) if q else None


def oznacz_krotka(rows):
    """`kl` = 1 dla spółek z krótkiej listy; z kilku klas akcji tej samej spółki (GOOGL / GOOG) zostaje największa."""
    byly = set()
    for r in sorted(rows, key=lambda r: -(r.get("mc") or 0)):
        r["kl"] = int(all(krotka(r).values()) and r.get("n") not in byly)
        if r["kl"]:
            byly.add(r.get("n"))
    return sum(r["kl"] for r in rows)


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
    from momentum import indeksy as _ix
    idx = _ix.wczytaj(os.path.dirname(plik_listy) or ".")
    for f, k in karty:
        if ind.get(k.get("t")):
            k["ind"] = ind[k["t"]]
        k["metoda"] = ocena(k, rynek, rynek_r1, idx)
        m = k.get("m") or {}
        r = m.get("raport")
        if not r or r[1] == "termin" or r[0] < dt.date.today().isoformat():   # data z Yahoo minęła albo jej brak — ustawowy termin następnego raportu
            m["raport"] = raporty.nastepny(None, None, **raporty.okresy(k.get("hist")), rynek=rynek)
        k.pop("strategia", None)
        (k.get("m") or {}).pop("strategia", None)
    # USA, drugi przebieg: progi percentyli z całego uniwersum → punkty, Jakość 0–100 i werdykt (silnik JS dostaje te same progi z pliku)
    surowe = [k["metoda"]["jakosc"] for _, k in karty if k["metoda"].get("jakosc")]
    if surowe:
        progi_j = progi_jakosci(surowe)
        for _, k in karty:
            o = k["metoda"]
            if o.get("jakosc"):
                o["jakosc"] = ocen_jakosc(o["jakosc"], progi_j)
                o["werdykt"] = werdykt_usa([c["s"] for c in o["skaner"]], o["jakosc"]["wynik"], o["jakosc"]["war"])
        with open(os.path.join(os.path.dirname(plik_listy) or ".", PLIK_PROGI_JAKOSCI), "w") as fh:
            json.dump(progi_j, fh, ensure_ascii=False, separators=(",", ":"))
    if rynek == "USA":
        log(f"{rynek}: rentownych i mało inwestujących {oznacz_rentowne([k for _, k in karty])}.")
    rows = []
    for f, k in karty:
        o = k["metoda"]
        with open(os.path.join(katalog_kart, f), "w") as fh:
            json.dump(_czysc(k), fh, ensure_ascii=False, separators=(",", ":"))
        rows.append(wiersz_listy(k, o, rynek))
        bt = beta_mies(k.get("ceny"), (idx or {}).get(MOM_INDEKS[rynek]))
        if bt is not None:
            rows[-1]["bt"] = round(bt, 2)   # beta 5 lat, tylko do listy Momentum
            kt = kat_linii(k.get("ceny")) if rynek == "GPW" or (rows[-1].get("mc") or 0) >= MOM_MC else None
            if kt is not None:
                rows[-1]["kt"] = round(kt, 6)   # kąt linii z 30 tygodni — kolejność listy Momentum
    from momentum import cena as cena_kursu, roczna
    kart = {k.get("t"): k for _, k in karty}
    ro = roczna.oceny([k for _, k in karty], rynek, idx)   # tylko raporty roczne — strona „Co kupić”; nie zmienia werdyktu
    for r in rows:
        if r["t"] in ro:
            r["ro"] = ro[r["t"]]
            cs = cena_kursu.wskazniki(kart[r["t"]])   # P/E i P/S wobec mediany z 3 lat — też tylko „Co kupić”
            if cs:
                r["cs"] = cs
    rows.sort(key=lambda r: -(r.get("mc") or 0))
    # korelacja kursów (2 lata, tygodniowo) między spółkami spełniającymi metodę lub do obserwacji: pary ≥ 0,7 → „kr” w wierszu (tylko informacja)
    from momentum import korelacje
    licz = {r["t"] for r in rows if r.get("wd") != "odrzuc"}
    kr = korelacje.pary({k.get("t"): k.get("ceny") for _, k in karty if k.get("t") in licz})
    nazwa = {r["t"]: r.get("n") for r in rows}
    for r in rows:
        inne = [p for p in kr.get(r["t"]) or [] if nazwa.get(p[0]) != r.get("n")]   # bez drugiej klasy akcji tej samej firmy (GOOG / GOOGL)
        if inne:
            r["kr"] = inne
    kl = oznacz_krotka(rows)
    out = dict(generated_at=stara.get("generated_at") or next((k.get("generated_at") for _, k in karty if k.get("generated_at")), None),
               rynek=rynek, progi=PROGI[rynek], rynek_r1=rynek_r1, n=len(rows), rows=rows)
    for klucz in ("fv_data", "usdpln", "bez_danych"):
        if klucz in stara:
            out[klucz] = stara[klucz]
    with open(plik_listy, "w") as fh:
        json.dump(_czysc(out), fh, ensure_ascii=False, separators=(",", ":"))
    log(f"{rynek}: metoda przeliczona dla {len(rows)} spółek; spełnia {sum(r['wd'] == 'spelnia' for r in rows)}, "
        f"obserwuj {sum(r['wd'] == 'obserwuj' for r in rows)}, krótka lista {kl}.")
    return len(rows)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    dane = argv[0] if argv else os.path.join("docs", "data")
    przelicz(os.path.join(dane, "spolki"), os.path.join(dane, "lista.json"), "USA")
    przelicz(os.path.join(dane, "gpw", "spolki"), os.path.join(dane, "gpw.json"), "GPW")
    return 0


if __name__ == "__main__":
    sys.exit(main())
